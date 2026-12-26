"""Build and call the compiled sampler calculations in kernel.c."""

import ctypes
import hashlib
import os
from pathlib import Path
import platform
import subprocess

import numpy as np
from scipy.linalg import lapack, blas

from model.strength import PRIOR_LOCATION, PRIOR_SCALE, ConditionalFit


SOURCE = Path(__file__).with_name('kernel.c')
COMPILER = 'gcc'
FLAGS = ('-O3', '-march=native', '-fno-math-errno', '-fopenmp', '-shared', '-fPIC', '-Wall', '-Werror')
LIBRARIES = ('-lmvec', '-lm')
LANES = 4
MAX_GAP = 32
MAX_THRESHOLDS = 64
NEWTON_TOLERANCE = 1e-9
NEWTON_ITERATIONS = 200
SLOW_NEWTON_DECREASE = 0.1
FIELDS = (
    ('n', ctypes.c_int), ('m', ctypes.c_int), ('nt', ctypes.c_int), ('threads', ctypes.c_int),
    ('thr', np.int32), ('kind', np.int32), ('gap', np.int32), ('mean0', float), ('fixed', float),
    ('pptr', np.int32), ('pidx', np.int32), ('pkind', np.int32), ('pgap', np.int32), ('pbase', float),
    ('mptr', np.int32), ('midx', np.int32), ('mthr', np.int32), ('y', np.int32), ('mval', float),
    ('center', float), ('axes', float), ('mean', float), ('ml', float), ('mq', float), ('ls', float), ('lsum', float),
    ('L', np.float32), ('taper', ctypes.c_double),
    ('w', float), ('z', float), ('s', float), ('sb', float), ('e', float), ('zb', float), ('acc', float),
)
SCALARS = {'n', 'm', 'nt', 'threads', 'taper'}


class KernelModel(ctypes.Structure):
    _fields_ = [(name, kind if name in SCALARS else ctypes.c_void_p) for name, kind in FIELDS]


def compiler_version():
    return subprocess.run([COMPILER, '--version'], check=True, capture_output=True, text=True).stdout.splitlines()[0]


def processor():
    for line in Path('/proc/cpuinfo').read_text(encoding='utf-8').splitlines():
        if line.startswith('model name'):
            return line.split(':', 1)[1].strip()
    return 'unknown'


def build_inputs():
    return {
        'compiler': compiler_version(), 'libc': ' '.join(platform.libc_ver()), 'flags': ' '.join((*FLAGS, *LIBRARIES)), 'processor': processor(),
        'kernel_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    }


def load_library():
    """Compile once for this source, compiler and processor, then reuse the cached library."""
    key = hashlib.sha256(repr(sorted(build_inputs().items())).encode()).hexdigest()[:16]
    directory = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'football-league-rankings'
    library = directory / f'kernel-{key}.so'
    if not library.exists():
        directory.mkdir(parents=True, exist_ok=True)
        temporary = library.with_suffix(f'.{os.getpid()}')
        subprocess.run([COMPILER, *FLAGS, str(SOURCE), '-o', str(temporary), *LIBRARIES], check=True)
        temporary.replace(library)
    loaded = ctypes.CDLL(str(library))
    loaded.sha256 = hashlib.sha256(library.read_bytes()).hexdigest()
    pointer, integer, real = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
    loaded.trajectory.argtypes = [pointer] * 4 + [real, integer, pointer, pointer]
    loaded.log_likelihoods.argtypes = [pointer, pointer, integer, pointer]
    loaded.league_shares.argtypes = [pointer] * 3 + [integer, integer, pointer, integer, integer, pointer]
    loaded.conditional.argtypes = [pointer] * 6
    loaded.conditional.restype = real
    loaded.team_size.argtypes, loaded.team_size.restype = [integer], integer
    for function in (loaded.trajectory, loaded.log_likelihoods, loaded.league_shares):
        function.restype = None
    return loaded


LIBRARY = load_library()


def build_metadata():
    return {**build_inputs(), 'library_sha256': LIBRARY.sha256}


def require_threads(threads):
    """Fail the process, not a world, when OpenMP cannot supply the registered threads."""
    supplied = LIBRARY.team_size(threads)
    if supplied != threads:
        raise OSError(f'OpenMP supplied {supplied} of {threads} threads; check OMP_THREAD_LIMIT and OMP_DYNAMIC')


def cache_groups():
    """CPUs that share a last-level cache, with one entry per physical core first."""
    groups = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        base = Path(f'/sys/devices/system/cpu/cpu{cpu}')
        try:
            cache = (base / 'cache/index3/shared_cpu_list').read_text().strip()
            core = (base / 'topology/thread_siblings_list').read_text().strip()
        except OSError:
            cache, core = 'all', str(cpu)
        groups.setdefault(cache, {}).setdefault(core, []).append(cpu)
    return [list(cores.values()) for cores in groups.values()]


def pin_worker(number):
    """Keep one worker on the cores behind one cache, so workers do not evict each other's data."""
    groups = cache_groups()
    cores = groups[number % len(groups)]
    for task in os.listdir('/proc/self/task'):
        os.sched_setaffinity(int(task), [cpu for core in cores for cpu in core])
    return len(cores)


def default_threads():
    return min(len(cache_groups()[0]), 16)


def aligned(*shape):
    size = int(np.prod(shape))
    raw = np.zeros(size + 8)
    start = (-raw.ctypes.data % 64) // 8
    return raw[start:start + size].reshape(shape)


def league_shares(rosters, home, threshold, threads=None):
    """Return each league's mean whole-roster points share, matching summary.whole_rosters."""
    ratings = np.ascontiguousarray(np.concatenate(list(rosters.values()), axis=1), dtype=float)
    home, threshold = (np.ascontiguousarray(values, dtype=float) for values in (home, threshold))
    draws, clubs = ratings.shape
    if home.shape != (draws,) or threshold.shape != (draws,):
        raise ValueError('Every draw needs one home advantage and one draw threshold')
    if not all(np.isfinite(values).all() for values in (ratings, home, threshold)) or np.any(threshold <= 0):
        raise ValueError('Draws must be finite and draw thresholds must be positive')
    ends = np.cumsum([values.shape[1] for values in rosters.values()]).astype(np.int32)
    shares = np.empty((draws, len(ends)))
    LIBRARY.league_shares(
        ratings.ctypes.data, home.ctypes.data, threshold.ctypes.data, draws, clubs, ends.ctypes.data, len(ends),
        threads or default_threads(), shares.ctypes.data,
    )
    if not np.isfinite(shares).all():
        raise ValueError('League shares are not finite')
    return shares


class NativePosterior:
    """One world's outcomes with the compiled target, conditional fits and transport map."""

    def __init__(self, network, structure, outcomes, threads=None):
        means, fixed, kinds, gaps, parents, parent_kinds, parent_bases, parent_gaps = structure
        self.count = len(means)
        self.threads = threads or default_threads()
        require_threads(self.threads)
        self.thresholds = np.asarray(network.thresholds)
        used = parents >= 0
        if max(gaps.max(), parent_gaps.max(initial=0)) >= MAX_GAP or len(self.thresholds) > MAX_THRESHOLDS:
            raise ValueError('The network exceeds the compiled limits')
        if np.any(np.diff(self.thresholds) <= 0):
            raise ValueError('Thresholds must be in index order')
        outcomes = np.asarray(outcomes)
        order = np.argsort(outcomes, kind='stable')
        design = network.design.tocsr()[order]
        self.rows, _ = np.nonzero(used)
        self.fixed, self.kinds, self.gaps = fixed, kinds, gaps
        self.arrays = {}
        self.raw = KernelModel(n=self.count, m=len(outcomes), nt=len(self.thresholds), threads=self.threads)
        self.handle = ctypes.addressof(self.raw)
        self.assign(
            thr=self.thresholds, kind=kinds, gap=gaps, mean0=means, fixed=fixed,
            pptr=np.append(0, np.cumsum(used.sum(axis=1))), pidx=parents[used], pkind=parent_kinds[used],
            pgap=parent_gaps[used], pbase=parent_bases[used],
            mptr=design.indptr, midx=design.indices, mval=design.data, y=outcomes[order],
            mthr=np.searchsorted(self.thresholds, network.threshold_index)[order],
        )
        for name in ('w', 'z', 's', 'sb', 'e', 'zb'):
            self.assign(**{name: aligned(self.count, LANES)})
        self.assign(acc=aligned(self.threads * self.count, LANES))
        self.factor = None
        self.fixed_coordinates = False

    def assign(self, **arrays):
        kinds = dict(FIELDS)
        for name, values in arrays.items():
            self.arrays[name] = np.ascontiguousarray(values, dtype=kinds[name])
            setattr(self.raw, name, self.arrays[name].ctypes.data)

    def prior_terms(self, coordinates):
        """Residual scales and parent coefficients of Network.prior."""
        values = PRIOR_LOCATION + PRIOR_SCALE * coordinates
        tau, division, outside, kappa = np.exp(values[[0, 2, 3, 4]])
        rho = 1 / (1 + np.exp(-values[1]))
        scale = np.choose(self.kinds, (
            self.fixed, tau, division, outside, kappa, tau * np.sqrt(1 - rho**2),
            outside * np.sqrt(1 - rho ** (2.0 * self.gaps)),
        ))
        power = rho ** self.arrays['pgap'].astype(float)
        coefficient = self.arrays['pbase'] * np.choose(self.arrays['pkind'], (np.ones_like(power), power, 1 - power))
        return np.ascontiguousarray(scale), np.ascontiguousarray(coefficient)

    def conditional_fit(self, _network, _outcomes, coordinates, start=None):
        """Mode, factor and Laplace evidence, as in strength.conditional_fit.

        Newton steps reuse the last factorization while they still converge quickly. Convergence and the evidence
        always use a fresh factorization at the mode. The factor is upper triangular: factor.T @ factor is the precision.
        """
        scale, coefficient = self.prior_terms(coordinates)
        state = self.arrays['mean0'].copy() if start is None else np.array(start, dtype=float)
        if start is None:
            state[np.setdiff1d(np.arange(self.count), self.thresholds)] = 0

        def evaluate(point, hessian=None):
            gradient = np.empty(self.count)
            value = LIBRARY.conditional(
                self.handle, scale.ctypes.data, coefficient.ctypes.data, point.ctypes.data, gradient.ctypes.data,
                None if hessian is None else hessian.ctypes.data,
            )
            return value, gradient

        def factorize(point):
            hessian = np.empty((self.count, self.count))
            evaluate(point, hessian)
            factor, info = lapack.dpotrf(hessian.T, lower=0, clean=0, overwrite_a=1)
            if info:
                raise np.linalg.LinAlgError('The conditional precision is not positive definite')
            return factor

        objective, gradient = evaluate(state)
        if self.factor is None:
            self.factor = factorize(state)
            fresh = True
        else:
            fresh = False
        previous = np.inf
        for _ in range(NEWTON_ITERATIONS):
            step = lapack.dpotrs(self.factor, gradient, lower=0)[0]
            decrease = gradient @ step
            if not np.isfinite(decrease):
                raise RuntimeError('Conditional fit became nonfinite')
            if fresh and decrease < NEWTON_TOLERANCE:
                evidence = objective - np.log(scale).sum() - np.log(self.factor.diagonal()).sum()
                return ConditionalFit(state, self.factor, float(evidence))
            if not fresh and (decrease < NEWTON_TOLERANCE or decrease > SLOW_NEWTON_DECREASE * previous):
                self.factor, fresh, previous = factorize(state), True, np.inf
                continue
            size = 1.0
            while size >= 2**-20:
                candidate = state + size * step
                next_objective, next_gradient = evaluate(candidate)
                if next_objective >= objective:
                    break
                size /= 2
            else:
                if fresh:
                    raise RuntimeError('Conditional fit could not improve its objective')
                self.factor, fresh, previous = factorize(state), True, np.inf
                continue
            state, objective, gradient = candidate, next_objective, next_gradient
            previous, fresh = decrease, False
        raise RuntimeError('Conditional fit did not converge')

    def innovation_approximation(self, coordinates, start, covariance=False):
        """Conditional Laplace mean of the sampled innovations, with their variances or whole covariance."""
        fit = self.conditional_fit(None, None, coordinates, start)
        scale, coefficient = self.prior_terms(coordinates)
        jacobian = np.zeros((self.count, self.count))
        jacobian[np.arange(self.count), np.arange(self.count)] = 1 / scale
        jacobian[self.rows, self.arrays['pidx']] = coefficient / scale[self.rows]
        innovations = jacobian @ fit.mode - self.arrays['mean0'] / scale
        innovations[self.thresholds] = np.log(fit.mode[self.thresholds])
        jacobian[self.thresholds] = 0
        jacobian[self.thresholds, self.thresholds] = 1 / fit.mode[self.thresholds]
        root = blas.dtrsm(1.0, fit.factor, jacobian.T, lower=0, trans_a=1, overwrite_b=1)
        spread = blas.dsyrk(1.0, root, trans=1, lower=1) if covariance else np.einsum('ij,ij->j', root, root)
        return fit.mode, innovations, spread

    def set_map(self, transport, taper, *, fixed_coordinates=False):
        if fixed_coordinates and any(np.any(values) for values in (
                transport.axes, transport.mean_linear, transport.mean_quadratic, transport.log_scale_linear)):
            raise ValueError('A fixed map must be affine in the active coordinates only')
        self.fixed_coordinates = fixed_coordinates
        rows, columns = np.tril_indices(self.count)
        self.assign(
            center=transport.center, axes=transport.axes, mean=transport.mean, ml=transport.mean_linear,
            mq=transport.mean_quadratic, ls=transport.log_scale_linear, lsum=transport.log_scale_linear.sum(axis=0),
            L=transport.factor[rows, columns],
        )
        self.raw.taper = taper

    def trajectory(self, position, momentum, gradient, step, steps):
        """Advance all four chains in place. Return potentials, hyperparameters and decoded states by chain."""
        if self.fixed_coordinates and (np.any(position[:5]) or np.any(momentum[:5])):
            raise ValueError('Fixed base positions and momenta must be zero')
        value, coordinates = np.empty(LANES), aligned(5, LANES)
        LIBRARY.trajectory(
            self.handle, position.ctypes.data, momentum.ctypes.data, gradient.ctypes.data, step, steps,
            value.ctypes.data, coordinates.ctypes.data,
        )
        if self.fixed_coordinates and (np.any(position[:5]) or np.any(momentum[:5]) or np.any(gradient[:5])):
            raise FloatingPointError('A fixed coordinate, momentum or gradient changed in the compiled trajectory')
        return value, coordinates, self.arrays['s']

    def log_likelihoods(self, states):
        states = np.ascontiguousarray(states, dtype=float)
        result = np.empty(len(states))
        LIBRARY.log_likelihoods(self.handle, states.ctypes.data, len(states), result.ctypes.data)
        return result
