"""Run and save a registered compiled HMC fit for placement or forecasting."""

from contextlib import contextmanager
import ctypes
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import resource
import subprocess
from time import monotonic
from types import SimpleNamespace

os.environ['OPENBLAS_NUM_THREADS'] = '3'

import numpy as np

from model import native, sampler, simulate
from model.benchmarks import DIVISION_COUNTRY
from model.inputs import HISTORY_MANIFEST, TARGET_MANIFEST
from model.inputs import ROOT as DATA
from model.scoring import seed_words
from model.simulate import SOLVER, finite_number, formal_software_error, json_float, league_figures, rank_chain_diagnostics, software_metadata
from model.strength import Network, PRIOR_LOCATION


HYPERPARAMETERS = ('club_spread', 'retention', 'division_drift', 'outside_spread', 'europe_spread')
ROOT = Path(__file__).resolve().parents[1]
KNOWN_ANSWERS = DATA / 'registered-hmc-20261226-network-v4'
SIMULATION_SOURCE = {'commit': '0fd725fcb98d1939112d08555a945ec0b7a9b09b',
                     'model_tree': '24b9259841d8490d8c5d4fae2999196eebe9a118', 'working_tree_clean': True}
RUN_FILES = ('run.json', 'summary.json', 'worlds.jsonl')
SOURCE_PATHS = ('model', 'requirements-nuts.txt', 'EXPERIMENTS.md')


def seed_sequence(purpose, year, stream):
    return np.random.SeedSequence(seed_words(purpose, year, stream))


def valid_step_sizes(values):
    return (isinstance(values, list) and len(values) == sampler.CHAINS and len(set(values)) == 1
            and finite_number(values[0]) and not sampler.step_cap_reachable(values[0]))


def within_limits(rhat, bulk, tail):
    return (all(map(finite_number, (rhat, bulk, tail))) and rhat < sampler.RHAT_MAX
            and bulk >= sampler.BULK_ESS_MIN and tail >= sampler.TAIL_ESS_MIN)


def valid_world(row, divisions):
    """Whether a simulated world without an error met every registered sampler limit."""
    pairs = len(divisions) * (len(divisions) - 1) // 2
    settings = {'divergences': 0, 'backend': 'cpu', 'warmup_per_chain': sampler.WARMUP,
                'draws_per_chain': sampler.DRAWS_PER_CHAIN, 'keep_every': sampler.KEEP_EVERY}
    flags = {'coverage': len(divisions), 'pair_coverage': pairs, 'elo_pair_coverage': pairs}
    try:
        ranks = row['rank_subset_ess']
        return (all(type(row[key]) is type(value) and row[key] == value for key, value in settings.items())
                and all(len(row[key]) == size and all(type(value) is bool for value in row[key]) for key, size in flags.items())
                and type(row['claims']) is type(row['false_claims']) is int
                and 0 <= row['false_claims'] <= row['claims'] <= pairs
                and valid_step_sizes(row['step_sizes'])
                and within_limits(row['max_rank_normalized_rhat'], row['min_bulk_ess'], row['min_tail_ess'])
                and len(ranks) == len(HYPERPARAMETERS) + 1
                and all(finite_number(value) and value >= sampler.RANK_SUBSET_ESS_MIN for value in ranks))
    except (KeyError, TypeError):
        return False


def known_answers(root=KNOWN_ANSWERS, divisions=tuple(sorted(DIVISION_COUNTRY))):
    """Recompute the registered S0, S2 and S3 gates and return each summary with its file hashes."""
    runs, hashes = {}, {}
    for scenario in simulate.SCENARIOS:
        if not all((Path(root) / scenario / name).is_file() for name in RUN_FILES):
            raise ValueError(f'{scenario} known-answer run is missing or incomplete in {root}')
    for scenario in simulate.SCENARIOS:
        folder = Path(root) / scenario
        run, summary = (json.loads((folder / name).read_text(encoding='utf-8')) for name in RUN_FILES[:2])
        if summary['passed'] is not True:
            raise ValueError(f'{scenario} known-answer gates did not pass')
        runs[scenario] = run, summary
        hashes[scenario] = {name: sha256((folder / name).read_bytes()).hexdigest() for name in RUN_FILES}
    first, _ = runs['S0']
    if problem := simulate.formal_s0_gate_error(Path(root) / 'S0', divisions, SIMULATION_SOURCE['model_tree']):
        raise ValueError(f'S0: {problem}')
    for scenario, (run, summary) in runs.items():
        worlds = [json.loads(line) for line in (Path(root) / scenario / 'worlds.jsonl').read_text(encoding='utf-8').splitlines()]
        expected = {'scenario': scenario, 'seed': simulate.SEED, 'solver': SOLVER, 'engine': simulate.ENGINE,
                    'history_manifest': HISTORY_MANIFEST, 'registered_target_manifest': TARGET_MANIFEST,
                    'smoke': False, 'development': False, 'divisions': list(divisions), 'world_count': simulate.WORLDS,
                    'process_start_method': simulate.POOL_START_METHOD, 'fixtures': first['fixtures'],
                    'source': SIMULATION_SOURCE, 'native': first['native'], 'software': first['software']}
        if scenario != 'S0':
            expected['s0_run'] = hashes['S0']
        if (any(run.get(key) != value for key, value in expected.items())
                or [row['world'] for row in worlds] != list(range(simulate.WORLDS))):
            raise ValueError(f'{scenario} does not match the registered known-answer run')
        if invalid := [row['world'] for row in worlds if 'error' not in row and not valid_world(row, divisions)]:
            raise ValueError(f'{scenario} worlds missed the registered sampler limits without an error: {invalid[:5]}')
        if simulate.review(worlds, list(divisions), scenario) != summary:
            raise ValueError(f'{scenario} known-answer gates differ from the saved worlds')
    return {scenario: summary for scenario, (_, summary) in runs.items()}, hashes


def blas_threads():
    """Ask each loaded OpenBLAS for its thread count, which is fixed when NumPy or SciPy loads."""
    maps = Path('/proc/self/maps').read_text(encoding='utf-8').splitlines()
    counts = []
    for path in sorted({line.split(maxsplit=5)[5] for line in maps if 'openblas' in line}):
        library = ctypes.CDLL(path)
        names = ('scipy_openblas_get_num_threads64_', 'scipy_openblas_get_num_threads')
        counts.append(next(getattr(library, name) for name in names if hasattr(library, name))())
    if counts != [sampler.THREADS] * 2:
        raise RuntimeError(f'NumPy and SciPy must each use {sampler.THREADS} OpenBLAS threads, found {counts}')
    return sampler.THREADS


def provenance(*, synthetic):
    def git(*args):
        return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()

    clean = not git('status', '--porcelain', '--', *SOURCE_PATHS)
    if not synthetic and not clean:
        raise ValueError('Real fits require a clean model, requirements-nuts.txt and EXPERIMENTS.md')
    software = software_metadata()
    if not synthetic and (reason := formal_software_error(software)):
        raise ValueError(reason)
    source = {'commit': git('rev-parse', 'HEAD'), 'working_tree_clean': clean}
    if synthetic:
        files = ('fits.py', 'inputs.py', 'kernel.c', 'native.py', 'placement.py', 'sampler.py', 'simulate.py', 'strength.py', 'summary.py')
        source['model_files'] = {name: sha256((ROOT / 'model' / name).read_bytes()).hexdigest()
                                 for name in files if (ROOT / 'model' / name).is_file()}
    solver = {key: value for key, value in SOLVER.items() if 'rank_subset' not in key and key != 'rank_draws'}
    identity = {'source': source, 'software': software, 'native': native.build_metadata(), 'solver': solver,
                'synthetic': synthetic, 'openblas_threads': blas_threads()}
    if not synthetic:
        _, identity['known_answers'] = known_answers()
    return identity


@contextmanager
def pinned_worker(worker):
    groups = native.cache_groups()
    if worker not in (0, 1) or worker >= len(groups) or len(groups[worker]) < sampler.THREADS:
        raise ValueError(f'Worker {worker} needs its own cache group with {sampler.THREADS} physical cores')
    cpus = [cpu for core in groups[worker][:sampler.THREADS] for cpu in core]
    locks = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'football-league-rankings'
    with (locks / f'fit-core-{min(cpus)}.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = os.sched_getaffinity(0)
        threads = {int(task): os.sched_getaffinity(int(task)) for task in os.listdir('/proc/self/task')}
        try:
            for task in threads:
                os.sched_setaffinity(task, cpus)
            native.require_threads(sampler.THREADS)
            yield cpus
        finally:
            for task in map(int, os.listdir('/proc/self/task')):
                try:
                    os.sched_setaffinity(task, threads.get(task, original))
                except ProcessLookupError:
                    pass


def chain_diagnostics(quantities, *, constants=()):
    """Apply the real fit gates to named, unthinned chain arrays."""
    constants = set(constants)
    if constants - quantities.keys() or any(not np.all(quantities[name] == quantities[name].flat[0]) for name in constants):
        raise sampler.SamplerFitError('A declared constant diagnostic is missing or varies across draws')
    values = np.stack(list(quantities.values()), axis=2)
    if not np.isfinite(values).all():
        raise sampler.SamplerFitError('Nonfinite diagnostic quantity')
    active = [name for name in quantities if name not in constants]
    columns = [index for index, name in enumerate(quantities) if name not in constants]
    diagnostics = {name: {'status': 'constant'} for name in quantities if name in constants}
    if not active:
        return diagnostics
    rhat, bulk, tail = rank_chain_diagnostics(values[:, :, columns])
    for name, r, b, t in zip(active, rhat, bulk, tail, strict=True):
        passed = bool(np.isfinite([r, b, t]).all() and r < sampler.RHAT_MAX
                      and b >= sampler.BULK_ESS_MIN and t >= sampler.TAIL_ESS_MIN)
        diagnostics[name] = {'status': 'pass' if passed else 'fail', 'rhat': json_float(r),
                             'bulk_ess': json_float(b), 'tail_ess': json_float(t)}
    return diagnostics


def fit_diagnostics(network, posterior, outcomes, sample, fixed):
    headline, means = map(np.asarray, zip(*(league_figures(network, chain) for chain in sample.chain_states), strict=True))
    likelihood = np.asarray([posterior.log_likelihoods(chain, outcomes) for chain in sample.chain_states])
    quantities = {name: sample.chain_coordinates[:, :, index] for index, name in enumerate(HYPERPARAMETERS)}
    quantities['log_likelihood'] = likelihood
    constants = HYPERPARAMETERS if fixed else ()
    if len(outcomes) == 0:
        constants += ('log_likelihood',)
    for prefix, values in (('headline', headline), ('roster_mean', means)):
        for i, division in enumerate(network.divisions):
            quantities[f'{prefix}:{division}'] = values[:, :, i]
            for j in range(i + 1, len(network.divisions)):
                quantities[f'{prefix}:{division}:{network.divisions[j]}'] = values[:, :, i] - values[:, :, j]
    diagnostics = chain_diagnostics(quantities, constants=constants)
    return diagnostics, headline, means


def array_hashes(arrays):
    return {name: {'dtype': values.dtype.str, 'shape': list(values.shape),
                   'sha256': sha256(np.ascontiguousarray(values)).hexdigest()} for name, values in sorted(arrays.items())}


def save_archive(path, metadata, **arrays):
    path = Path(path)
    arrays = {name: np.asarray(values) for name, values in arrays.items()}
    metadata = {**metadata, 'arrays': array_hashes(arrays)}
    temporary = path.with_suffix(path.suffix + '.partial')
    with temporary.open('wb') as stream:
        np.savez(stream, metadata=json.dumps(metadata, allow_nan=False, sort_keys=True), **arrays)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def read_metadata(path):
    with np.load(path, allow_pickle=False) as archive:
        return json.loads(archive['metadata'].item())


def load_archive(path):
    """Return metadata and arrays after checking every array against its saved hash."""
    with np.load(path, allow_pickle=False) as archive:
        metadata = json.loads(archive['metadata'].item())
        arrays = {name: archive[name] for name in archive.files if name != 'metadata'}
    if metadata.get('arrays') != array_hashes(arrays):
        raise ValueError(f'Saved arrays do not match their recorded hashes: {path}')
    return metadata, arrays


def diagnostic_names(divisions):
    pairs = [f'{a}:{b}' for a, b in combinations(divisions, 2)]
    return {*HYPERPARAMETERS, 'log_likelihood',
            *(f'{prefix}:{name}' for prefix in ('headline', 'roster_mean') for name in (*divisions, *pairs))}


def passing_diagnostics(identity, diagnostics):
    constants = set(HYPERPARAMETERS) if identity['fixed_coordinates'] is not None else set()
    if identity['fixture_count'] == 0:
        constants.add('log_likelihood')
    quantities = diagnostics.get('quantities', {})
    return (diagnostics.get('divergences') == 0 and valid_step_sizes(diagnostics.get('step_sizes'))
            and diagnostics.get('warmup_per_chain') == sampler.WARMUP
            and diagnostics.get('draws_per_chain') == sampler.DRAWS_PER_CHAIN
            and diagnostics.get('keep_every') == sampler.KEEP_EVERY and diagnostics.get('backend') == 'cpu'
            and quantities.keys() == diagnostic_names(identity['divisions'])
            and all(entry == {'status': 'constant'} if name in constants else
                    entry['status'] == 'pass' and within_limits(entry['rhat'], entry['bulk_ess'], entry['tail_ess'])
                    for name, entry in quantities.items()))


def saved_figures(identity, states):
    """Recompute the league figures of a saved fit from its raw draws."""
    network = SimpleNamespace(index={tuple(key): index for index, key in enumerate(identity['state_keys'])},
                              rosters={division: identity['rosters'][division] for division in identity['divisions']},
                              final_season=identity['final_season'])
    network.roster_draws = lambda draws: Network.roster_draws(network, draws)
    return map(np.asarray, zip(*(league_figures(network, chain) for chain in states), strict=True))


def load_fit(path):
    """Load a passing fit after checking its draws, its league figures and every registered diagnostic limit."""
    metadata, arrays = load_archive(path)
    if metadata['status'] != 'pass':
        raise sampler.SamplerFitError(f'Saved fit requires review: {path}')
    identity = metadata['identity']
    chains = (sampler.CHAINS, sampler.DRAWS_PER_CHAIN)
    divisions = len(identity['divisions'])
    shapes = {'chain_states': (*chains, len(identity['state_keys'])), 'chain_coordinates': (*chains, len(HYPERPARAMETERS)),
              'headline': (*chains, divisions), 'roster_means': (*chains, divisions), 'map_center': (len(HYPERPARAMETERS),)}
    if ({name: values.shape for name, values in arrays.items()} != shapes
            or not all(np.isfinite(values).all() for values in arrays.values())):
        raise ValueError(f'Saved fit has incomplete or invalid arrays: {path}')
    fixed = identity['fixed_coordinates']
    if fixed is not None and not np.all(arrays['chain_coordinates'] == fixed):
        raise ValueError(f'Saved fit changed its fixed hyperparameters: {path}')
    if not passing_diagnostics(identity, metadata['diagnostics']):
        raise ValueError(f'Saved fit does not meet its registered diagnostic limits: {path}')
    for name, values in zip(('headline', 'roster_means'), saved_figures(identity, arrays['chain_states']), strict=True):
        if not np.array_equal(arrays[name], values):
            raise ValueError(f'Saved league figures do not reproduce from the saved draws: {path}')
    return metadata, arrays


def run_fit(fixtures, outcomes, membership, final_season, *, output, input_manifest, purpose=1, stream='full',
            seed_year=None, synthetic=False, worker=0, shifts=None, fixed_coordinates=None, keep=None):
    """Save one fit and return metadata. Outcomes and optional row mask follow fixtures in order."""
    identity = provenance(synthetic=synthetic)
    seed_year = final_season if seed_year is None else seed_year
    fixtures = tuple(fixtures)
    membership = {key: division for key, division in membership.items() if key[0] <= final_season}
    outcomes = np.asarray(outcomes)
    if outcomes.shape != (len(fixtures),) or not np.isin(outcomes, (0, 1, 2)).all():
        raise ValueError('Each fixture must have one outcome code in {0, 1, 2}')
    if len({match.key for match in fixtures}) != len(fixtures) or any(match.season > final_season for match in fixtures):
        raise ValueError('Fit fixtures must have unique keys and end by the final season')
    outcomes = outcomes.astype(np.int32)
    network = Network(fixtures, membership, final_season)
    if keep is not None:
        network = network.with_rows(keep)
        outcomes = outcomes[keep]
    if fixed_coordinates is not None:
        fixed_coordinates = np.asarray(fixed_coordinates, dtype=float)
        if fixed_coordinates.shape != PRIOR_LOCATION.shape or not np.isfinite(fixed_coordinates).all():
            raise ValueError('Fixed hyperparameters must be five finite standardized coordinates')
    identity.update({
        'input_manifest': input_manifest, 'seed': seed_words(purpose, seed_year, stream), 'stream': stream,
        'final_season': final_season, 'fixture_count': len(network.fixtures),
        'fixtures_sha256': sha256(json.dumps([asdict(match) for match in fixtures], default=str).encode()).hexdigest(),
        'membership_sha256': sha256(json.dumps(sorted(membership.items())).encode()).hexdigest(),
        'outcomes_sha256': sha256(outcomes.astype('<i4').tobytes()).hexdigest(),
        'keep_sha256': None if keep is None else sha256(np.asarray(keep).tobytes()).hexdigest(),
        'shifts': dict(shifts or {}), 'fixed_coordinates': None if fixed_coordinates is None else fixed_coordinates.tolist(),
        'state_keys': list(network.index), 'divisions': network.divisions, 'rosters': network.rosters,
    })
    identity = json.loads(json.dumps(identity, allow_nan=False))
    output = Path(output)
    if output.exists():
        if read_metadata(output).get('identity') != identity:
            raise ValueError(f'Existing fit does not match its inputs or settings: {output}')
        return load_fit(output)[0]

    started = monotonic()
    with pinned_worker(worker) as cpus:
        import jax
        if not jax.config.read('jax_enable_x64') or jax.default_backend() != 'cpu':
            raise ValueError('Registered fits require JAX on CPU with float64 enabled')
        diagnostics = {}
        try:
            posterior = sampler.JointPosterior(network, shifts=shifts)
            sample = posterior.sample(outcomes, seed_sequence(purpose, seed_year, stream),
                                      fixed_coordinates=fixed_coordinates)
            diagnostics = sample.diagnostics.copy()
            shape = (sampler.CHAINS, sampler.DRAWS_PER_CHAIN)
            if (sample.chain_states.shape != (*shape, len(network.index))
                    or sample.chain_coordinates.shape != (*shape, len(HYPERPARAMETERS))):
                raise sampler.SamplerFitError('Incomplete chains')
            quantities, headline, means = fit_diagnostics(network, posterior, outcomes, sample, fixed_coordinates is not None)
            diagnostics['quantities'] = quantities
            if any(entry['status'] == 'fail' for entry in quantities.values()):
                raise sampler.SamplerFitError('Registered chain diagnostic gate failed')
        except (sampler.SamplerFitError, FloatingPointError, ValueError) as error:
            metadata = {'identity': identity, 'status': 'fail', 'error': str(error),
                        'diagnostics': diagnostics | getattr(error, 'diagnostics', {}),
                        'seconds': monotonic() - started, 'cpus': cpus}
            save_archive(output, metadata)
            raise sampler.SamplerFitError(f'Fit requires review: {output}', metadata['diagnostics']) from None
        metadata = {'identity': identity, 'status': 'pass', 'diagnostics': diagnostics, 'cpus': cpus,
                    'computed_on': datetime.now(timezone.utc).date().isoformat(), 'seconds': monotonic() - started,
                    'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        save_archive(output, metadata, chain_states=sample.chain_states, chain_coordinates=sample.chain_coordinates,
                     headline=headline, roster_means=means, map_center=sample.map_center)
    return metadata
