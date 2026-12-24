"""Exact joint-posterior HMC sampler for the registered synthetic checks."""

import os

os.environ.setdefault('JAX_PLATFORM_NAME', 'gpu')
os.environ.setdefault('JAX_ENABLE_X64', 'true')

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from scipy.linalg import cho_solve, cholesky

from model.strength import conditional_fit, fit_hyperparameters


CHAINS = 4
WARMUP = 200
DRAWS_PER_CHAIN = 2000
KEEP_EVERY = 4
TARGET_ACCEPT = 0.85
TRAJECTORY_LENGTH = 2.4
TRAJECTORY_JITTER = 0.4
INITIAL_STEP_SIZE = 0.25
MAX_LEAPFROG_STEPS = 256
MAP_CURVATURE_STEP = 0.15
MAP_CURVATURE_FLOOR = 0.5
MAP_NODE_DISTANCE = 1.2
MAP_TAPER = 2.0
RANK_SUBSET_ESS_MIN = 500
RHAT_MAX = 1.01
BULK_ESS_MIN = 400
TAIL_ESS_MIN = 400
SMOKE_WARMUP = 50
SMOKE_DRAWS_PER_CHAIN = 64


def step_cap_reachable(step_size):
    """Whether the longest registered trajectory could be shortened by the step cap."""
    return not TRAJECTORY_LENGTH * (1 + TRAJECTORY_JITTER) < (MAX_LEAPFROG_STEPS - 1) * step_size


class SamplerFitError(RuntimeError):
    def __init__(self, message, diagnostics=None):
        super().__init__(message)
        self.diagnostics = {} if diagnostics is None else diagnostics


@dataclass(frozen=True, slots=True)
class SampleResult:
    chain_states: np.ndarray
    chain_coordinates: np.ndarray
    diagnostics: dict


class TransportMap(NamedTuple):
    """Hyperparameters h = center + axes g; innovations z = m(g) + exp(s(g)) * (factor v)."""

    center: np.ndarray
    axes: np.ndarray
    mean: np.ndarray
    mean_linear: np.ndarray
    mean_quadratic: np.ndarray
    log_scale_linear: np.ndarray
    factor: np.ndarray


class JointPosterior:
    """Build the registered prior as a differentiable non-centered target."""

    def __init__(self, network):
        try:
            import jax
            import jax.numpy as jnp
            from jax import lax
        except ImportError as error:
            raise RuntimeError('The sampler requires the pinned JAX and NumPyro environment') from error

        jax.config.update('jax_enable_x64', True)
        if jax.default_backend() != 'gpu':
            raise RuntimeError('The registered sampler requires the CUDA-enabled JAX GPU backend')
        self.jax = jax
        self.jnp = jnp
        self.network = network
        self.state_count = len(network.index)
        self.threshold_indices = np.asarray(network.thresholds, dtype=np.int32)
        threshold_mask = np.zeros(self.state_count, dtype=bool)
        threshold_mask[self.threshold_indices] = True
        nonthreshold_indices = np.flatnonzero(~threshold_mask).astype(np.int32)

        (
            means,
            fixed_scales,
            scale_kinds,
            scale_gaps,
            parent_indices,
            parent_kinds,
            parent_bases,
            parent_gaps,
        ) = self._prior_structure(network)
        dependency_levels = np.zeros(self.state_count, dtype=np.int32)
        for row in range(self.state_count):
            parents = parent_indices[row]
            parents = parents[parents >= 0]
            if len(parents):
                dependency_levels[row] = dependency_levels[parents].max() + 1
        dependency_level_count = int(dependency_levels.max()) + 1

        mean_array = jnp.asarray(means)
        fixed_scale_array = jnp.asarray(fixed_scales)
        scale_kind_array = jnp.asarray(scale_kinds, dtype=jnp.int32)
        scale_gap_array = jnp.asarray(scale_gaps, dtype=jnp.int32)
        parent_index_array = jnp.asarray(parent_indices, dtype=jnp.int32)
        parent_kind_array = jnp.asarray(parent_kinds, dtype=jnp.int32)
        parent_base_array = jnp.asarray(parent_bases)
        parent_gap_array = jnp.asarray(parent_gaps, dtype=jnp.int32)
        dependency_level_array = jnp.asarray(dependency_levels, dtype=jnp.int32)
        threshold_index_array = jnp.asarray(self.threshold_indices, dtype=jnp.int32)
        nonthreshold_index_array = jnp.asarray(nonthreshold_indices, dtype=jnp.int32)

        design = network.design.tocsr()
        design_rows = np.repeat(np.arange(design.shape[0], dtype=np.int32), np.diff(design.indptr))
        design_columns = np.asarray(design.indices, dtype=np.int32)
        design_values = np.asarray(design.data, dtype=float)
        design_rows_array = jnp.asarray(design_rows, dtype=jnp.int32)
        design_columns_array = jnp.asarray(design_columns, dtype=jnp.int32)
        design_values_array = jnp.asarray(design_values)
        threshold_by_match = jnp.asarray(network.threshold_index, dtype=jnp.int32)
        fixture_count = len(network.fixtures)

        def scale_vector(coordinates):
            values = jnp.asarray((np.log(0.5), np.log(0.8 / 0.2), np.log(0.10), np.log(0.70), np.log(0.30)))
            values = values + jnp.asarray((0.3, 0.6, 0.6, 0.4, 0.5)) * coordinates
            tau = jnp.exp(values[0])
            rho = jax.nn.sigmoid(values[1])
            sigma_division = jnp.exp(values[2])
            tau_outside = jnp.exp(values[3])
            kappa = jnp.exp(values[4])
            row_count = scale_kind_array.shape[0]
            options = jnp.stack((
                jnp.zeros((row_count,), dtype=coordinates.dtype),
                jnp.full((row_count,), tau),
                jnp.full((row_count,), sigma_division),
                jnp.full((row_count,), tau_outside),
                jnp.full((row_count,), kappa),
                jnp.full((row_count,), tau * jnp.sqrt(1 - rho**2)),
                tau_outside * jnp.sqrt(1 - rho ** (2 * scale_gap_array)),
            ))
            row_indices = jnp.arange(row_count)
            scales = jnp.where(
                scale_kind_array == 0,
                fixed_scale_array,
                options[scale_kind_array, row_indices],
            )
            return scales, rho

        def decode_one(coordinates, innovations):
            scales, rho = scale_vector(coordinates)
            rho_power = rho**parent_gap_array
            coefficient_options = jnp.stack((
                jnp.ones_like(rho_power),
                rho_power,
                1 - rho_power,
            ))
            selected_coefficients = jnp.take_along_axis(
                coefficient_options,
                parent_kind_array[None, :, :],
                axis=0,
            )[0]
            coefficients = parent_base_array * selected_coefficients
            rhs = mean_array + scales * innovations
            rhs = rhs.at[threshold_index_array].set(jnp.exp(innovations[threshold_index_array]))

            def solve_level(level, state):
                parent_values = state[parent_index_array]
                contributions = jnp.sum(
                    jnp.where(parent_index_array >= 0, coefficients * parent_values, 0.0),
                    axis=1,
                )
                candidate = rhs - contributions
                return jnp.where(dependency_level_array == level, candidate, state)

            return lax.fori_loop(0, dependency_level_count, solve_level, jnp.zeros_like(rhs))

        def log_likelihood_one(state, outcomes):
            gaps = jnp.zeros((fixture_count,), dtype=state.dtype)
            gaps = gaps.at[design_rows_array].add(design_values_array * state[design_columns_array])
            thresholds = state[threshold_by_match]
            home_log = -jax.nn.softplus(-(gaps - thresholds))
            away_log = -jax.nn.softplus(-(-gaps - thresholds))
            draw_log = (
                -jax.nn.softplus(gaps - thresholds)
                - jax.nn.softplus(-gaps - thresholds)
                + jnp.log(-jnp.expm1(-2 * thresholds))
            )
            rows = jnp.where(outcomes == 0, home_log, jnp.where(outcomes == 2, away_log, draw_log))
            return jnp.sum(rows)

        def log_joint(position, outcomes):
            coordinates = position[:5]
            innovations = position[5:]
            state = decode_one(coordinates, innovations)
            likelihood = log_likelihood_one(state, outcomes)
            z_prior = -0.5 * jnp.sum(innovations[nonthreshold_index_array] ** 2)
            thresholds = jnp.exp(innovations[threshold_index_array])
            threshold_prior = (
                -0.5 * jnp.sum(((thresholds - 0.55) / 0.15) ** 2)
                + jnp.sum(innovations[threshold_index_array])
            )
            hyperprior = -0.5 * jnp.sum(coordinates**2)
            return likelihood + z_prior + threshold_prior + hyperprior

        self._decode_one = decode_one
        self._decode_many = jax.jit(jax.vmap(decode_one, in_axes=(0, 0)))
        self._log_likelihood_one = log_likelihood_one
        self._log_likelihood_many = jax.jit(jax.vmap(log_likelihood_one, in_axes=(0, None)))
        self._potential = jax.jit(lambda position, outcomes: -log_joint(position, outcomes))
        self._runners = {}

        def untransport_one(position, transport):
            coordinates, innovations, _ = self.transport(position, transport)
            return coordinates, decode_one(coordinates, innovations)

        self._untransport_many = jax.jit(jax.vmap(untransport_one, in_axes=(0, None)))

    def _numpyro_model(self, outcomes):
        import numpyro
        import numpyro.distributions as distributions

        coordinates = numpyro.sample(
            'coordinates',
            distributions.Normal(0.0, 1.0).expand((5,)).to_event(1),
        )
        innovations = numpyro.sample(
            'innovations',
            distributions.Normal(0.0, 1.0).expand((self.state_count,)).to_event(1),
        )
        state = self._decode_one(coordinates, innovations)
        threshold_log = innovations[self.jnp.asarray(self.threshold_indices, dtype=self.jnp.int32)]
        thresholds = self.jnp.exp(threshold_log)
        threshold_correction = (
            -0.5 * self.jnp.sum(((thresholds - 0.55) / 0.15) ** 2)
            + self.jnp.sum(threshold_log)
            + 0.5 * self.jnp.sum(threshold_log**2)
        )
        log_likelihood = self._log_likelihood_one(
            state,
            self.jnp.asarray(outcomes, dtype=self.jnp.int32),
        )
        numpyro.factor('ordered_logit_likelihood_and_truncated_threshold_prior', log_likelihood + threshold_correction)

    def decode(self, coordinates, innovations):
        return np.asarray(self._decode_one(
            self.jnp.asarray(coordinates, dtype=self.jnp.float64),
            self.jnp.asarray(innovations, dtype=self.jnp.float64),
        ))

    def log_joint(self, position, outcomes):
        return float(-self._potential(
            self.jnp.asarray(position, dtype=self.jnp.float64),
            self.jnp.asarray(outcomes, dtype=self.jnp.int32),
        ))

    def model_log_density(self, coordinates, innovations, outcomes):
        from numpyro.infer.util import log_density

        return log_density(
            self._numpyro_model,
            (self.jnp.asarray(outcomes, dtype=self.jnp.int32),),
            {},
            {
                'coordinates': self.jnp.asarray(coordinates, dtype=self.jnp.float64),
                'innovations': self.jnp.asarray(innovations, dtype=self.jnp.float64),
            },
        )[0]

    def log_likelihoods(self, states, outcomes):
        result = []
        outcome_array = self.jnp.asarray(outcomes, dtype=self.jnp.int32)
        for start in range(0, len(states), 128):
            result.append(np.asarray(self._log_likelihood_many(
                self.jnp.asarray(states[start:start + 128], dtype=self.jnp.float64),
                outcome_array,
            )))
        return np.concatenate(result)

    @staticmethod
    def _finite_float(value):
        result = float(value)
        return result if np.isfinite(result) else None

    def _sampling_diagnostics(self, fields, step_sizes, warmup, draws_per_chain):
        energy_bfmi = []
        for energy in np.asarray(fields['energy'], dtype=float):
            if energy.size >= 2 and np.isfinite(energy).all() and np.var(energy) > 0:
                energy_bfmi.append(self._finite_float(np.mean(np.diff(energy) ** 2) / np.var(energy)))
            else:
                energy_bfmi.append(None)
        accept = np.asarray(fields['accept_prob'], dtype=float)
        accept = accept[np.isfinite(accept)]
        return {
            'divergences': int(np.asarray(fields['diverging'], dtype=bool).sum()),
            'mean_leapfrog_steps': self._finite_float(np.mean(fields['num_steps'])),
            'step_sizes': [self._finite_float(value) for value in step_sizes],
            'mean_accept_prob': self._finite_float(np.mean(accept)) if accept.size else None,
            'energy_bfmi': energy_bfmi,
            'backend': self.jax.default_backend(),
            'devices': [str(device) for device in self.jax.devices()],
            'warmup_per_chain': warmup,
            'draws_per_chain': draws_per_chain,
            'keep_every': KEEP_EVERY,
        }

    @staticmethod
    def _prior_structure(network):
        """Encode Network.prior's sparse lower-triangular residual equations."""
        count = len(network.index)
        means = np.zeros(count)
        fixed_scales = np.ones(count)
        scale_kinds = np.zeros(count, dtype=np.int32)
        scale_gaps = np.ones(count, dtype=np.int32)
        parent_rows = []
        parent_columns = []
        parent_kinds = []
        parent_bases = []
        parent_gaps = []

        # Scale kinds: fixed, tau, division, outside, UEFA, continuing, returning outside.
        fixed = 0
        tau = 1
        division_scale = 2
        outside_scale = 3
        uefa_scale = 4
        continuing = 5
        returning_outside = 6

        # Parent kinds: fixed coefficient, rho to a power, one minus rho to a power.
        fixed_parent = 0
        rho_parent = 1
        one_minus_rho_parent = 2

        def residual(key, scale_kind, scale=1.0, location=0.0, predictors=(), scale_gap=1):
            row = network.index[key]
            means[row] = location
            scale_kinds[row] = scale_kind
            fixed_scales[row] = scale
            scale_gaps[row] = scale_gap
            for predictor, kind, gap, weight in predictors:
                column = network.index[predictor]
                if column >= row:
                    raise ValueError(f'Prior dependency is not lower triangular: {predictor} -> {key}')
                parent_rows.append(row)
                parent_columns.append(column)
                parent_kinds.append(kind)
                parent_bases.append(-weight)
                parent_gaps.append(gap)

        residual(('outside',), fixed, 1.5)
        residual(('entrant',), fixed, 0.5)
        residual(('closed_doors',), fixed, 0.2)
        for group in (*network.countries, 'UEFA'):
            residual(('home', group), fixed, 0.25, 0.35)
            residual(('threshold', group), fixed, 0.15, 0.55)
        for club in network.european_clubs:
            residual(('europe', club), uefa_scale)

        first_season = network.first_season
        final_season = network.final_season
        for season in range(first_season, final_season + 1):
            for division in network.divisions:
                key = ('division', season, division)
                if season == first_season:
                    residual(key, fixed, 1.5)
                else:
                    residual(key, division_scale, predictors=(
                        (('division', season - 1, division), fixed_parent, 0, 1.0),
                    ))

        last_outside = {}
        for season, club in network.club_seasons:
            key = ('club', season, club)
            division = network.membership.get((season, club))
            if division:
                last_outside.pop(club, None)
                level = ('division', season, division)
                if (season - 1, club) in network.membership:
                    residual(key, continuing, predictors=(
                        (level, fixed_parent, 0, 1.0),
                        (('club', season - 1, club), rho_parent, 1, 1.0),
                        (('division', season - 1, division), rho_parent, 1, -1.0),
                    ))
                else:
                    predictors = [(level, fixed_parent, 0, 1.0)]
                    if season > first_season:
                        predictors.append((('entrant',), fixed_parent, 0, 1.0))
                    residual(key, tau, predictors=tuple(predictors))
            else:
                previous = last_outside.get(club)
                if previous is None:
                    residual(key, outside_scale, predictors=(
                        (('outside',), fixed_parent, 0, 1.0),
                    ))
                else:
                    gap = season - previous
                    residual(key, returning_outside, predictors=(
                        (('outside',), one_minus_rho_parent, gap, 1.0),
                        (('club', previous, club), rho_parent, gap, 1.0),
                    ), scale_gap=gap)
                last_outside[club] = season

        if len(parent_rows):
            order = np.lexsort((np.asarray(parent_columns), np.asarray(parent_rows)))
            rows = np.asarray(parent_rows, dtype=np.int32)[order]
            columns = np.asarray(parent_columns, dtype=np.int32)[order]
            kinds = np.asarray(parent_kinds, dtype=np.int32)[order]
            bases = np.asarray(parent_bases, dtype=float)[order]
            gaps = np.asarray(parent_gaps, dtype=np.int32)[order]
            degree = int(np.bincount(rows, minlength=count).max())
        else:
            rows = columns = kinds = gaps = np.zeros(0, dtype=np.int32)
            bases = np.zeros(0, dtype=float)
            degree = 0
        parent_indices = np.full((count, degree), -1, dtype=np.int32)
        parent_kind_matrix = np.zeros((count, degree), dtype=np.int32)
        parent_base_matrix = np.zeros((count, degree), dtype=float)
        parent_gap_matrix = np.zeros((count, degree), dtype=np.int32)
        offsets = np.zeros(count, dtype=np.int32)
        for row, column, kind, base, gap in zip(rows, columns, kinds, bases, gaps, strict=True):
            index = offsets[row]
            parent_indices[row, index] = column
            parent_kind_matrix[row, index] = kind
            parent_base_matrix[row, index] = base
            parent_gap_matrix[row, index] = gap
            offsets[row] += 1
        return (
            means,
            fixed_scales,
            scale_kinds,
            scale_gaps,
            parent_indices,
            parent_kind_matrix,
            parent_base_matrix,
            parent_gap_matrix,
        )

    def _innovation_approximation(self, outcomes, coordinates, start):
        """Conditional Laplace mean and covariance of the sampled innovations."""
        fit = conditional_fit(self.network, outcomes, coordinates, start)
        matrix, mean, scale = self.network.prior(coordinates)
        innovations = (matrix @ fit.mode - mean) / scale
        jacobian = matrix.toarray() / scale[:, None]
        thresholds = self.threshold_indices
        innovations[thresholds] = np.log(fit.mode[thresholds])
        jacobian[thresholds] = 0
        jacobian[thresholds, thresholds] = 1 / fit.mode[thresholds]
        covariance = jacobian @ cho_solve((fit.factor, True), jacobian.T, check_finite=False)
        return fit.mode, innovations, covariance

    def transport_map(self, outcomes):
        """Fit the fixed change of variables before sampling; it does not alter the target."""
        optimum, objective, _, current_warm_start = fit_hyperparameters(self.network, outcomes)
        center = optimum.x
        dimensions = len(center)
        offsets = np.eye(dimensions) * MAP_CURVATURE_STEP
        center_value = objective(center)
        plus = [objective(center + offset) for offset in offsets]
        minus = [objective(center - offset) for offset in offsets]
        curvature = np.diag((np.add(plus, minus) - 2 * center_value) / MAP_CURVATURE_STEP**2)
        for index in range(dimensions):
            for other in range(index):
                both = objective(center + offsets[index] + offsets[other])
                derivative = (both - plus[index] - plus[other] + center_value) / MAP_CURVATURE_STEP**2
                curvature[index, other] = curvature[other, index] = derivative
        eigenvalues, vectors = np.linalg.eigh(curvature)
        axes = vectors / np.sqrt(np.maximum(eigenvalues, MAP_CURVATURE_FLOOR))

        mode, mean, covariance = self._innovation_approximation(outcomes, center, current_warm_start())
        mean_linear, mean_quadratic, log_scale_linear = (np.zeros((self.state_count, dimensions)) for _ in range(3))
        distance = MAP_NODE_DISTANCE
        for index in range(dimensions):
            _, mean_plus, covariance_plus = self._innovation_approximation(
                outcomes, center + distance * axes[:, index], mode)
            _, mean_minus, covariance_minus = self._innovation_approximation(
                outcomes, center - distance * axes[:, index], mode)
            mean_linear[:, index] = (mean_plus - mean_minus) / (2 * distance)
            mean_quadratic[:, index] = (mean_plus + mean_minus - 2 * mean) / (2 * distance**2)
            log_scale_linear[:, index] = (
                np.log(np.diag(covariance_plus)) - np.log(np.diag(covariance_minus))
            ) / (4 * distance)
        return TransportMap(
            center, axes, mean, mean_linear, mean_quadratic, log_scale_linear, cholesky(covariance, lower=True),
        )

    def transport(self, position, transport):
        """Return coordinates, innovations and the log-determinant, up to a constant, of the map."""
        base, noise = position[:5], position[5:]
        # Both terms match the fitted quadratic map near zero and grow more slowly beyond the fitted nodes.
        curved = 2 * MAP_TAPER**2 * (self.jnp.sqrt(1 + (base / MAP_TAPER) ** 2) - 1)
        log_scale = transport.log_scale_linear @ (MAP_TAPER * self.jnp.tanh(base / MAP_TAPER))
        coordinates = transport.center + transport.axes @ base
        innovations = (
            transport.mean + transport.mean_linear @ base + transport.mean_quadratic @ curved
            + self.jnp.exp(log_scale) * (transport.factor @ noise)
        )
        return coordinates, innovations, self.jnp.sum(log_scale)

    def transport_potential(self, position, transport, outcomes):
        coordinates, innovations, log_determinant = self.transport(position, transport)
        return self._potential(self.jnp.concatenate((coordinates, innovations)), outcomes) - log_determinant

    def _chain_runner(self, warmup, draws_per_chain):
        if (warmup, draws_per_chain) in self._runners:
            return self._runners[warmup, draws_per_chain]
        from numpyro.infer.hmc import hmc

        def run_chain(key, initial, lengths, transport, outcomes):
            initialize, kernel = hmc(
                potential_fn_gen=lambda transport, outcomes: (
                    lambda position: self.transport_potential(position, transport, outcomes)
                ),
                algo='HMC',
            )
            arguments = (transport, outcomes)
            state = initialize(
                initial, warmup, step_size=INITIAL_STEP_SIZE, trajectory_length=TRAJECTORY_LENGTH,
                adapt_mass_matrix=False, target_accept_prob=TARGET_ACCEPT, model_args=arguments, rng_key=key,
            )

            def advance(state, length):
                # The cap bounds a badly adapted chain; sample() fails any fit whose draws could reach it.
                length = self.jnp.minimum(length, (MAX_LEAPFROG_STEPS - 1) * state.adapt_state.step_size)
                return kernel(state._replace(trajectory_length=length), model_args=arguments)

            def warm(state, length):
                return advance(state, length), None

            def draw(state, length):
                state = advance(state, length)
                return state, (state.z, {
                    'diverging': state.diverging, 'num_steps': state.num_steps,
                    'accept_prob': state.accept_prob, 'energy': state.energy,
                })

            state, _ = self.jax.lax.scan(warm, state, lengths[:warmup])
            state, (positions, fields) = self.jax.lax.scan(draw, state, lengths[warmup:])
            return positions, fields, state.adapt_state.step_size

        runner = self.jax.jit(self.jax.vmap(run_chain, in_axes=(0, 0, None, None, None)))
        self._runners[warmup, draws_per_chain] = runner
        return runner

    def sample(self, outcomes, fit_sequence, *, smoke=False):
        """Draw four chains from the exact joint posterior in transported coordinates."""
        warmup = SMOKE_WARMUP if smoke else WARMUP
        draws_per_chain = SMOKE_DRAWS_PER_CHAIN if smoke else DRAWS_PER_CHAIN
        *chain_sequences, length_sequence = fit_sequence.spawn(CHAINS + 1)
        position_count = 5 + self.state_count
        initial, keys = [], []
        for chain_sequence in chain_sequences:
            init_sequence, key_sequence = chain_sequence.spawn(2)
            initial.append(np.random.default_rng(init_sequence).standard_normal(position_count))
            keys.append(self.jax.random.PRNGKey(int(key_sequence.generate_state(1, dtype=np.uint32)[0])))
        # Lengths are drawn without looking at any chain, so sharing them keeps every kernel valid.
        lengths = TRAJECTORY_LENGTH * np.random.default_rng(length_sequence).uniform(
            1 - TRAJECTORY_JITTER, 1 + TRAJECTORY_JITTER, warmup + draws_per_chain,
        )
        try:
            transport = self.transport_map(np.asarray(outcomes))
        except (RuntimeError, ValueError, np.linalg.LinAlgError) as error:
            raise SamplerFitError(f'Transport map failed: {error}') from error
        if not all(np.isfinite(values).all() for values in transport):
            raise SamplerFitError('Transport map failed: nonfinite values')
        transport = TransportMap(*map(self.jnp.asarray, transport))
        positions, fields, step_sizes = self.jax.device_get(self._chain_runner(warmup, draws_per_chain)(
            self.jnp.stack(keys), self.jnp.asarray(np.stack(initial)), self.jnp.asarray(lengths),
            transport, self.jnp.asarray(outcomes, dtype=self.jnp.int32),
        ))

        diagnostics = self._sampling_diagnostics(fields, step_sizes, warmup, draws_per_chain)
        if positions.shape != (CHAINS, draws_per_chain, position_count) or not np.isfinite(positions).all():
            raise SamplerFitError('The sampler returned an incomplete or nonfinite chain', diagnostics)
        if any(step_cap_reachable(step_size) for step_size in step_sizes):
            raise SamplerFitError(f'An adapted step size needs more than {MAX_LEAPFROG_STEPS} leapfrog steps', diagnostics)
        if diagnostics['divergences']:
            raise SamplerFitError(
                f'The sampler had {diagnostics["divergences"]} post-warmup divergent transitions', diagnostics,
            )
        chain_coordinates, chain_states = [], []
        for chain in positions:
            coordinates, states = self._untransport_many(self.jnp.asarray(chain), transport)
            chain_coordinates.append(np.asarray(coordinates))
            chain_states.append(np.asarray(states))
        chain_coordinates, chain_states = np.stack(chain_coordinates), np.stack(chain_states)
        if not np.isfinite(chain_states).all():
            raise SamplerFitError('The sampler returned nonfinite decoded states', diagnostics)
        return SampleResult(chain_states, chain_coordinates, diagnostics)
