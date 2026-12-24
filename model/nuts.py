"""Exact joint-posterior NUTS sampler for the registered synthetic checks."""

import os

os.environ.setdefault('JAX_PLATFORM_NAME', 'gpu')
os.environ.setdefault('JAX_ENABLE_X64', 'true')

from dataclasses import dataclass

import numpy as np


NUTS_CHAINS = 4
NUTS_WARMUP = 1500
NUTS_DRAWS_PER_CHAIN = 3000
NUTS_KEEP_EVERY = 6
NUTS_TARGET_ACCEPT = 0.90
NUTS_MAX_TREE_DEPTH = 12
NUTS_RANK_SUBSET_ESS_MIN = 630
NUTS_RHAT_MAX = 1.01
NUTS_BULK_ESS_MIN = 400
NUTS_TAIL_ESS_MIN = 400
SMOKE_WARMUP = 50
SMOKE_DRAWS_PER_CHAIN = 64


class NUTSFitError(RuntimeError):
    def __init__(self, message, diagnostics=None):
        super().__init__(message)
        self.diagnostics = {} if diagnostics is None else diagnostics


@dataclass(frozen=True, slots=True)
class NUTSResult:
    chain_states: np.ndarray
    chain_coordinates: np.ndarray
    diagnostics: dict


class JointPosterior:
    """Build the registered prior as a differentiable non-centered target."""

    def __init__(self, network):
        try:
            import jax
            import jax.numpy as jnp
            from jax import lax
        except ImportError as error:
            raise RuntimeError('The NUTS runner requires the pinned JAX and NumPyro environment') from error

        jax.config.update('jax_enable_x64', True)
        if jax.default_backend() != 'gpu':
            raise RuntimeError('The registered NUTS runner requires the CUDA-enabled JAX GPU backend')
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

    def _sampling_diagnostics(self, fields, warmup, draws_per_chain):
        depth_hits = []
        energy_bfmi = []
        accept_probs = []
        divergences = 0
        for chain_index in range(len(fields['diverging'])):
            diverging = np.asarray(fields['diverging'][chain_index], dtype=bool)
            steps = np.asarray(fields['num_steps'][chain_index], dtype=float)
            energy = np.asarray(fields['energy'][chain_index], dtype=float)
            accept = np.asarray(fields['accept_prob'][chain_index], dtype=float)
            divergences += int(diverging.sum())
            depth_hits.append(int((steps >= (2**NUTS_MAX_TREE_DEPTH - 1)).sum()))
            if energy.size >= 2 and np.isfinite(energy).all() and np.var(energy) > 0:
                energy_bfmi.append(self._finite_float(np.mean(np.diff(energy) ** 2) / np.var(energy)))
            else:
                energy_bfmi.append(None)
            accept_probs.extend(accept[np.isfinite(accept)].tolist())
        return {
            'divergences': divergences,
            'max_tree_depth_hits': sum(depth_hits),
            'max_tree_depth_hits_by_chain': depth_hits,
            'mean_accept_prob': self._finite_float(np.mean(accept_probs)) if accept_probs else None,
            'energy_bfmi': energy_bfmi,
            'backend': self.jax.default_backend(),
            'devices': [str(device) for device in self.jax.devices()],
            'warmup_per_chain': warmup,
            'draws_per_chain': draws_per_chain,
            'keep_every': NUTS_KEEP_EVERY,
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

    def sample(self, outcomes, chain_sequences, *, smoke=False):
        """Draw four independent chains from the exact joint posterior."""
        try:
            from numpyro.infer import MCMC, NUTS
        except ImportError as error:
            raise RuntimeError('The NUTS runner requires the pinned NumPyro environment') from error

        warmup = SMOKE_WARMUP if smoke else NUTS_WARMUP
        draws_per_chain = SMOKE_DRAWS_PER_CHAIN if smoke else NUTS_DRAWS_PER_CHAIN
        if len(chain_sequences) != NUTS_CHAINS:
            raise ValueError(f'Expected {NUTS_CHAINS} independent NUTS chain seeds')
        outcome_array = self.jnp.asarray(outcomes, dtype=self.jnp.int32)
        position_count = 5 + self.state_count
        chains = []
        fields = {name: [] for name in ('diverging', 'num_steps', 'accept_prob', 'energy')}
        threshold_positions = 5 + self.threshold_indices

        for chain_sequence in chain_sequences:
            init_sequence, nuts_sequence = chain_sequence.spawn(2)
            init_rng = np.random.default_rng(init_sequence)
            initial = init_rng.normal(0.0, 0.1, size=position_count)
            initial[threshold_positions] = np.log(0.55) + init_rng.normal(0.0, 0.1, size=len(threshold_positions))
            key_seed = int(nuts_sequence.generate_state(1, dtype=np.uint32)[0])
            nuts_key = self.jax.random.PRNGKey(key_seed)
            kernel = NUTS(
                model=self._numpyro_model,
                adapt_step_size=True,
                adapt_mass_matrix=True,
                dense_mass=False,
                target_accept_prob=NUTS_TARGET_ACCEPT,
                max_tree_depth=NUTS_MAX_TREE_DEPTH,
            )
            sampler = MCMC(
                kernel,
                num_warmup=warmup,
                num_samples=draws_per_chain,
                num_chains=1,
                chain_method='sequential',
                progress_bar=False,
            )
            try:
                sampler.run(
                    nuts_key,
                    outcome_array,
                    init_params={
                        'coordinates': self.jnp.asarray(initial[:5]),
                        'innovations': self.jnp.asarray(initial[5:]),
                    },
                    extra_fields=tuple(fields),
                )
            except Exception as error:
                diagnostics = self._sampling_diagnostics(fields, warmup, draws_per_chain)
                diagnostics.update(completed_chains=len(chains), failed_chain=len(chains))
                raise NUTSFitError(
                    f'NUTS chain {len(chains)} failed: {error}',
                    diagnostics,
                ) from error
            try:
                extra = sampler.get_extra_fields()
                chain_fields = {name: np.asarray(extra[name]) for name in fields}
                for name, values in chain_fields.items():
                    fields[name].append(values)
                sample_dict = sampler.get_samples()
                coordinates = np.asarray(sample_dict['coordinates'])
                innovations = np.asarray(sample_dict['innovations'])
                samples = np.concatenate((coordinates, innovations), axis=1)
            except Exception as error:
                diagnostics = self._sampling_diagnostics(fields, warmup, draws_per_chain)
                diagnostics.update(completed_chains=len(chains), failed_chain=len(chains))
                raise NUTSFitError(
                    f'NUTS chain {len(chains)} result extraction failed: {error}', diagnostics,
                ) from error
            if samples.shape != (draws_per_chain, position_count) or not np.isfinite(samples).all():
                diagnostics = self._sampling_diagnostics(fields, warmup, draws_per_chain)
                diagnostics.update(completed_chains=len(chains), failed_chain=len(chains))
                raise NUTSFitError(
                    'NUTS returned an incomplete or nonfinite chain',
                    diagnostics,
                )
            chains.append(samples)

        diagnostics = self._sampling_diagnostics(fields, warmup, draws_per_chain)
        diagnostics.update(completed_chains=len(chains), failed_chain=None)
        try:
            positions = np.stack(chains)
            coordinates = positions[:, :, :5]
            innovations = positions[:, :, 5:]
            flat_states = np.asarray(self._decode_many(
                self.jnp.asarray(coordinates.reshape(-1, 5)),
                self.jnp.asarray(innovations.reshape(-1, self.state_count)),
            ))
            chain_states = flat_states.reshape(NUTS_CHAINS, draws_per_chain, self.state_count)
        except Exception as error:
            raise NUTSFitError(f'NUTS state reconstruction failed: {error}', diagnostics) from error
        if diagnostics['divergences']:
            raise NUTSFitError(
                f'NUTS had {diagnostics["divergences"]} post-warmup divergent transitions',
                diagnostics,
            )
        if not np.isfinite(chain_states).all():
            raise NUTSFitError('NUTS returned nonfinite decoded states', diagnostics)
        return NUTSResult(chain_states, coordinates, diagnostics)
