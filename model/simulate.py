"""Run the registered synthetic calibration checks without reading match outcomes."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import PackageNotFoundError, version
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import re
import subprocess
from time import monotonic

import numpy as np
from scipy.sparse.linalg import spsolve_triangular
from scipy.stats import kstest, norm, rankdata

from model.inputs import CONTINENTAL, HISTORY_MANIFEST, TARGET_MANIFEST, load_history
from model.nuts import (
    NUTS_BULK_ESS_MIN,
    NUTS_CHAINS,
    NUTS_DRAWS_PER_CHAIN,
    NUTS_KEEP_EVERY,
    NUTS_MAX_TREE_DEPTH,
    NUTS_RANK_SUBSET_ESS_MIN,
    NUTS_RHAT_MAX,
    NUTS_TAIL_ESS_MIN,
    NUTS_TARGET_ACCEPT,
    NUTS_WARMUP,
    SMOKE_DRAWS_PER_CHAIN,
    SMOKE_WARMUP,
    JointPosterior,
    NUTSFitError,
)
from model.strength import ELO_UNIT, PRIOR_LOCATION, Network, log_probability, sample_results
from model.summary import whole_rosters


SCENARIOS = {'S0': 0, 'S2': 2, 'S3': 3}
SEED = 2026122233
DEVELOPMENT_SEED = 2026122234
WORLDS = 300
DEVELOPMENT_WORLDS = 8
POSTERIOR_DRAWS = 2000
CALIBRATION_DRAWS = 999
ENGINE = 'numpyro-nuts-exact-joint-noncentered'
POOL_START_METHOD = 'spawn'
SOLVER = {
    'sampler': 'NumPyro NUTS',
    'target': 'exact joint posterior of five standardized hyperparameters and all latent states',
    'backend': 'JAX CUDA 12 GPU, float64',
    'chains': NUTS_CHAINS,
    'chain_execution': 'four independent sequential chains',
    'initialization': 'per-chain N(0, 0.1^2) jitter; log thresholds centered at log(0.55)',
    'warmup_per_chain': NUTS_WARMUP,
    'draws_per_chain': NUTS_DRAWS_PER_CHAIN,
    'warmup_adaptation': 'dual-averaged step size and diagonal mass matrix',
    'target_accept_prob': NUTS_TARGET_ACCEPT,
    'max_tree_depth': NUTS_MAX_TREE_DEPTH,
    'kept_posterior_draws': POSTERIOR_DRAWS,
    'posterior_thinning': NUTS_KEEP_EVERY,
    'rank_draws': CALIBRATION_DRAWS,
    'rank_subset': 'every second kept draw within each chain; drop final candidate from chain four',
    'minimum_rank_subset_ess': NUTS_RANK_SUBSET_ESS_MIN,
    'maximum_rank_normalized_split_rhat': NUTS_RHAT_MAX,
    'minimum_bulk_ess': NUTS_BULK_ESS_MIN,
    'minimum_tail_ess': NUTS_TAIL_ESS_MIN,
    'diagnostic_quantities': 'five hyperparameters, joint match log likelihood, nine league figures, 36 figure contrasts, nine roster means, 36 roster-mean contrasts',
    'fit_failure': 'incomplete/nonfinite chain, any divergence, or any registered Rhat/ESS bound missed',
}
PINNED_SOFTWARE = {
    'numpy': '2.5.5',
    'scipy': '1.18.1',
    'jax': '0.12.2',
    'jaxlib': '0.12.2',
    'jax-cuda12-plugin': '0.12.2',
    'jax-cuda12-pjrt': '0.12.2',
    'numpyro': '0.23.0',
}
NETWORK = None
JOINT_POSTERIOR = None


def build_network():
    history, membership = load_history()
    fixtures = tuple(fixture for fixture in history if fixture.phase == 'main')
    if len(fixtures) != 19370:
        raise ValueError('The primary simulation requires 19,370 fixtures')
    return Network(fixtures, membership, 2024)


def simulate_truth(network, scenario, rng):
    coordinates = rng.standard_normal(len(PRIOR_LOCATION)) if scenario == 'S0' else np.zeros(len(PRIOR_LOCATION))
    matrix, mean, scale = network.prior(coordinates)
    residual = mean + scale * rng.standard_normal(len(mean))
    for index in network.thresholds:
        while residual[index] <= 0:
            residual[index] = mean[index] + scale[index] * rng.standard_normal()
    if scenario != 'S0':
        # Keep qualification fixed and align first-season club deviations with UEFA appearances.
        appearances = Counter(club for match in network.fixtures if match.competition in CONTINENTAL
                              for club in (match.home, match.away))
        spread = np.exp(0.25 * rng.standard_normal(len(network.divisions))) if scenario == 'S2' else np.ones(len(network.divisions))
        for division, multiplier in zip(network.divisions, spread, strict=True):
            starting = [club for (season, club), label in network.membership.items()
                        if season == network.first_season and label == division]
            starting.sort(key=lambda club: (-appearances[club], rng.random()))
            indices = [network.index['club', network.first_season, club] for club in starting]
            residual[indices] = np.sort(residual[indices])[::-1]
            division_index = network.index['division', network.first_season, division]
            residual[division_index] = 0.5 * rng.standard_normal()
            division_clubs = [network.index['club', season, club] for (season, club), label in network.membership.items()
                              if label == division]
            residual[division_clubs] *= multiplier
        if scenario == 'S2':
            residual[[network.index['europe', club] for club in network.european_clubs]] = 0
    truth = spsolve_triangular(matrix, residual, lower=True, unit_diagonal=True)
    outcomes = sample_results(network.design @ truth, truth[network.threshold_index], rng)
    return coordinates, truth, outcomes


def league_figures(network, states):
    home = states[:, network.index['home', 'UEFA']]
    threshold = states[:, network.index['threshold', 'UEFA']]
    rosters = network.roster_draws(states)
    figures = whole_rosters(rosters, home, threshold)
    return np.column_stack([summary.whole for summary in figures.values()]), np.column_stack(
        [ratings.mean(axis=1) * ELO_UNIT for ratings in rosters.values()],
    )


def calibration_ranks(network, truth_coordinates, truth, outcomes, coordinates, states, rng):
    selected = states[:CALIBRATION_DRAWS]
    selected_coordinates = coordinates[:CALIBRATION_DRAWS]
    actual = log_probability(network.design @ truth, truth[network.threshold_index], outcomes).sum()
    comparison = []
    for start in range(0, len(selected), 32):
        batch = selected[start:start + 32].T
        comparison.extend(log_probability(network.design @ batch, batch[network.threshold_index], outcomes[:, None]).sum(axis=0))
    less = np.append((selected_coordinates < truth_coordinates).sum(axis=0), np.sum(comparison < actual))
    equal = np.append((selected_coordinates == truth_coordinates).sum(axis=0), np.sum(comparison == actual))
    jitter = np.array([rng.integers(count + 1) for count in equal]) + rng.random(len(less))
    return ((less + jitter) / (len(selected) + 1)).tolist()


def rank_chain_diagnostics(values):
    """Rank-normalized split R-hat, bulk ESS, and indicator-based tail ESS."""
    from numpyro.diagnostics import effective_sample_size, gelman_rubin

    values = np.asarray(values, dtype=float)
    if values.ndim != 3 or not np.isfinite(values).all():
        raise ValueError('Rank diagnostics require finite chain-by-draw-by-quantity values')
    chain_count, draw_count, quantity_count = values.shape
    if chain_count < 2 or draw_count < 4:
        raise ValueError('Rank diagnostics require at least two chains and four draws per chain')

    half = draw_count // 2

    def split_chains(chains):
        even = 2 * half
        trimmed = chains[:, :even]
        return np.concatenate((trimmed[:, :half], trimmed[:, half:]), axis=0)

    flattened = values.reshape((-1, quantity_count))
    ranks = rankdata(flattened, axis=0, method='average')
    transformed = norm.ppf((ranks - 0.375) / (len(flattened) + 0.25)).reshape(values.shape)
    medians = np.median(flattened, axis=0)
    folded = np.abs(flattened - medians)
    folded_ranks = rankdata(folded, axis=0, method='average')
    folded_transformed = norm.ppf((folded_ranks - 0.375) / (len(flattened) + 0.25)).reshape(values.shape)
    split_transformed = split_chains(transformed)
    split_folded = split_chains(folded_transformed)
    rhat = np.maximum(gelman_rubin(split_transformed), gelman_rubin(split_folded))
    bulk_ess = effective_sample_size(split_transformed)
    tail_ess = np.empty(quantity_count)
    for quantity in range(quantity_count):
        low, high = np.quantile(flattened[:, quantity], (0.05, 0.95))
        low_indicator = (values[:, :, quantity] <= low).astype(float)
        high_indicator = (values[:, :, quantity] <= high).astype(float)
        tail_ess[quantity] = np.minimum(
            float(effective_sample_size(split_chains(low_indicator[:, :, None]))[0]),
            float(effective_sample_size(split_chains(high_indicator[:, :, None]))[0]),
        )
    return rhat, bulk_ess, tail_ess


def json_float(value):
    value = float(value)
    return value if np.isfinite(value) else None


def smoke_solver_metadata():
    kept_per_chain = len(range(0, SMOKE_DRAWS_PER_CHAIN, NUTS_KEEP_EVERY))
    rank_candidates_per_chain = len(range(0, SMOKE_DRAWS_PER_CHAIN, NUTS_KEEP_EVERY * 2))
    return {
        'warmup_per_chain': SMOKE_WARMUP,
        'draws_per_chain': SMOKE_DRAWS_PER_CHAIN,
        'kept_posterior_draws': NUTS_CHAINS * kept_per_chain,
        'rank_draws': NUTS_CHAINS * rank_candidates_per_chain - 1,
    }


def simulate_world(request):
    scenario, index, smoke, seed = request
    world_sequence, fit_sequence, rank_sequence = np.random.SeedSequence(
        [seed, SCENARIOS[scenario], index, int(smoke)],
    ).spawn(3)
    world_rng = np.random.default_rng(world_sequence)
    rank_rng = np.random.default_rng(rank_sequence)
    started = monotonic()
    sample_diagnostics = {}
    diagnostic_summary = {}
    try:
        coordinates, truth, outcomes = simulate_truth(NETWORK, scenario, world_rng)
        chain_seeds = fit_sequence.spawn(NUTS_CHAINS)
        sample = JOINT_POSTERIOR.sample(outcomes, chain_seeds, smoke=smoke)
        sample_diagnostics = sample.diagnostics
        chain_states = sample.chain_states
        chain_coordinates = sample.chain_coordinates
        kept_states = chain_states[:, ::NUTS_KEEP_EVERY]
        kept_coordinates = chain_coordinates[:, ::NUTS_KEEP_EVERY]
        states = kept_states.reshape((-1, len(NETWORK.index)))
        hyperparameters = kept_coordinates.reshape((-1, 5))

        headline, means = league_figures(NETWORK, states)
        true_headline, true_means = league_figures(NETWORK, truth[None, :])
        pairs = np.triu_indices(len(NETWORK.divisions), k=1)
        differences = headline[:, pairs[0]] - headline[:, pairs[1]]
        true_difference = (true_headline[:, pairs[0]] - true_headline[:, pairs[1]])[0]
        linear_gap = means[:, pairs[0]] - means[:, pairs[1]]
        true_linear_gap = (true_means[:, pairs[0]] - true_means[:, pairs[1]])[0]
        lower, upper = np.quantile(headline, (0.05, 0.95), axis=0)
        pair_lower, pair_upper = np.quantile(differences, (0.05, 0.95), axis=0)
        linear_lower, linear_upper = np.quantile(linear_gap, (0.05, 0.95), axis=0)
        positive = (differences > 0).mean(axis=0) >= 0.955
        negative = (differences < 0).mean(axis=0) >= 0.955

        chain_headline = []
        chain_means = []
        chain_log_likelihood = []
        for chain in range(NUTS_CHAINS):
            current_headline, current_means = league_figures(NETWORK, chain_states[chain])
            chain_headline.append(current_headline)
            chain_means.append(current_means)
            chain_log_likelihood.append(JOINT_POSTERIOR.log_likelihoods(chain_states[chain], outcomes))
        chain_headline = np.asarray(chain_headline)
        chain_means = np.asarray(chain_means)
        chain_log_likelihood = np.asarray(chain_log_likelihood)
        chain_differences = chain_headline[:, :, pairs[0]] - chain_headline[:, :, pairs[1]]
        chain_linear_gaps = chain_means[:, :, pairs[0]] - chain_means[:, :, pairs[1]]
        diagnostic_values = np.concatenate((
            chain_coordinates,
            chain_log_likelihood[:, :, None],
            chain_headline,
            chain_differences,
            chain_means,
            chain_linear_gaps,
        ), axis=2)
        if not np.isfinite(diagnostic_values).all():
            raise NUTSFitError('NUTS produced nonfinite diagnostic quantities', sample.diagnostics)
        try:
            rhat, bulk_ess, tail_ess = rank_chain_diagnostics(diagnostic_values)
        except ValueError as error:
            raise NUTSFitError(str(error), sample.diagnostics) from error
        diagnostic_summary = {
            'max_rank_normalized_rhat': json_float(np.max(rhat)),
            'min_bulk_ess': json_float(np.min(bulk_ess)),
            'min_tail_ess': json_float(np.min(tail_ess)),
        }
        rank_candidates = diagnostic_values[:, ::NUTS_KEEP_EVERY * 2, :6]
        from numpyro.diagnostics import effective_sample_size
        rank_subset_ess = np.asarray(effective_sample_size(rank_candidates), dtype=float)
        diagnostic_summary['rank_subset_ess'] = [json_float(value) for value in rank_subset_ess]
        if not smoke:
            if (not np.isfinite(rhat).all() or not np.isfinite(bulk_ess).all() or not np.isfinite(tail_ess).all()
                    or np.max(rhat) >= NUTS_RHAT_MAX or np.min(bulk_ess) < NUTS_BULK_ESS_MIN
                    or np.min(tail_ess) < NUTS_TAIL_ESS_MIN
                    or not np.isfinite(rank_subset_ess).all()
                    or np.min(rank_subset_ess) < NUTS_RANK_SUBSET_ESS_MIN):
                raise NUTSFitError(
                    'NUTS chain diagnostic gate failed: '
                    f'max_rhat={np.max(rhat):.6g}, min_bulk_ess={np.min(bulk_ess):.6g}, '
                    f'min_tail_ess={np.min(tail_ess):.6g}, min_rank_subset_ess={np.min(rank_subset_ess):.6g}',
                    {**sample.diagnostics, **diagnostic_summary},
                )

        result = {
            'coverage': ((lower <= true_headline[0]) & (true_headline[0] <= upper)).tolist(),
            'pair_coverage': ((pair_lower <= true_difference) & (true_difference <= pair_upper)).tolist(),
            'elo_pair_coverage': ((linear_lower <= true_linear_gap) & (true_linear_gap <= linear_upper)).tolist(),
            'elo_pair_median_half_width': float(np.median((linear_upper - linear_lower) / 2)),
            'claims': int(np.sum(positive | negative)),
            'false_claims': int(np.sum((positive & (true_difference <= 0)) | (negative & (true_difference >= 0)))),
            **sample.diagnostics,
            **diagnostic_summary,
        }
        if scenario == 'S0':
            rank_states = chain_states[:, ::NUTS_KEEP_EVERY * 2].reshape((-1, len(NETWORK.index)))[:-1]
            rank_coordinates = chain_coordinates[:, ::NUTS_KEEP_EVERY * 2].reshape((-1, 5))[:-1]
            result['ranks'] = calibration_ranks(
                NETWORK, coordinates, truth, outcomes, rank_coordinates, rank_states, rank_rng,
            )
    except NUTSFitError as error:
        result = {**sample_diagnostics, **diagnostic_summary, **error.diagnostics, 'error': str(error)}
    except (RuntimeError, ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        result = {**sample_diagnostics, **diagnostic_summary, 'error': str(error)}
    return {'world': index, 'seconds': round(monotonic() - started, 2), **result}


def initialize():
    global NETWORK, JOINT_POSTERIOR
    NETWORK = build_network()
    JOINT_POSTERIOR = JointPosterior(NETWORK)


def create_worker_pool(workers, initializer=initialize):
    return ProcessPoolExecutor(
        max_workers=workers,
        mp_context=get_context(POOL_START_METHOD),
        initializer=initializer,
    )


def review(results, divisions, scenario):
    failures = sum('error' in result for result in results)
    covered = np.asarray([
        result.get('coverage', [False] * len(divisions)) if 'error' not in result else [False] * len(divisions)
        for result in results
    ], dtype=float)
    coverage = covered.mean(axis=0)
    complete = [result for result in results if 'error' not in result]
    claims = sum(result['claims'] for result in complete)
    false_claim_rate = sum(result['false_claims'] for result in complete) / max(claims, 1)
    summary = {
        'worlds': len(results), 'failures': failures,
        'coverage': dict(zip(divisions, coverage.tolist(), strict=True)),
        'mean_coverage': float(covered.mean()),
        'world_clustered_se': float(covered.mean(axis=1).std(ddof=1) / np.sqrt(len(results))) if len(results) > 1 else None,
        'claims': claims, 'false_claim_rate': false_claim_rate,
    }
    for field in ('pair_coverage', 'elo_pair_coverage'):
        covered_pairs = [sum(result[field]) / len(result[field]) for result in complete]
        summary[field] = sum(covered_pairs) / len(results)
    if complete:
        bfmi_values = [
            value
            for result in complete
            for value in result['energy_bfmi']
            if value is not None and np.isfinite(value)
        ]
        summary['median_elo_pair_half_width'] = float(np.median([result['elo_pair_median_half_width'] for result in complete]))
        summary['nuts_diagnostics'] = {
            'scope': 'successful_worlds_only',
            'worlds': len(complete),
            'max_rank_normalized_rhat': float(max(result['max_rank_normalized_rhat'] for result in complete)),
            'min_bulk_ess': float(min(result['min_bulk_ess'] for result in complete)),
            'min_tail_ess': float(min(result['min_tail_ess'] for result in complete)),
            'min_rank_subset_ess': float(min(min(result['rank_subset_ess']) for result in complete)),
            'divergences': int(sum(result['divergences'] for result in complete)),
            'max_tree_depth_hits': int(sum(result['max_tree_depth_hits'] for result in complete)),
            'minimum_energy_bfmi': float(min(bfmi_values)) if bfmi_values else None,
            'backends': sorted({result['backend'] for result in complete}),
            'devices': sorted({device for result in complete for device in result['devices']}),
        }
    else:
        summary['nuts_diagnostics'] = {'scope': 'successful_worlds_only', 'worlds': 0}
    failed = [
        {
            'world': result['world'],
            'error': result['error'],
            'nuts_diagnostics': {
                key: result[key]
                for key in (
                    'divergences',
                    'completed_chains',
                    'failed_chain',
                    'max_tree_depth_hits_by_chain',
                    'energy_bfmi',
                    'mean_accept_prob',
                    'max_rank_normalized_rhat',
                    'min_bulk_ess',
                    'min_tail_ess',
                    'rank_subset_ess',
                )
                if key in result
            },
        }
        for result in results if 'error' in result
    ]
    if failed:
        summary['failed_worlds'] = failed
    passed = failures <= 0.01 * len(results) and np.all(coverage >= 0.85) and false_claim_rate <= 0.05
    if scenario == 'S0':
        names = ('club_spread', 'retention', 'division_drift', 'outside_spread', 'europe_spread', 'log_likelihood')
        ranks = np.asarray([result['ranks'] for result in complete]).reshape((-1, len(names)))
        p_values = [float(kstest(column, 'uniform').pvalue) if len(column) else 0 for column in ranks.T]
        summary['rank_p_values'] = dict(zip(names, p_values, strict=True))
        passed = passed and np.all(coverage <= 0.95) and min(p_values) > 0.05 / len(names)
    summary['passed'] = bool(passed) if len(results) == WORLDS else None
    return summary


def finite_number(value):
    return (
        isinstance(value, (int, float, np.integer, np.floating))
        and not isinstance(value, (bool, np.bool_))
        and bool(np.isfinite(value))
    )


def valid_commit(commit):
    return isinstance(commit, str) and re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', commit) is not None


def same_json_value(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same_json_value(actual[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            same_json_value(value, registered) for value, registered in zip(actual, expected, strict=True)
        )
    return actual == expected


def formal_s0_gate_error(run_directory, divisions):
    """Return why a proposed S2/S3 run lacks a completed passing formal S0."""
    run_directory = Path(run_directory)
    try:
        run = json.loads((run_directory / 'run.json').read_text(encoding='utf-8'))
        summary = json.loads((run_directory / 'summary.json').read_text(encoding='utf-8'))
        rows = [
            json.loads(line)
            for line in (run_directory / 'worlds.jsonl').read_text(encoding='utf-8').splitlines()
            if line
        ]
    except (OSError, ValueError, TypeError) as error:
        return f'cannot read a complete S0 run at {run_directory}: {error}'

    if not isinstance(run, dict) or not isinstance(summary, dict) or any(not isinstance(row, dict) for row in rows):
        return 'S0 run records must contain JSON objects'
    failures = summary.get('failures')
    source = run.get('source')
    software = run.get('software')
    registered = (
        run.get('scenario') == 'S0'
        and run.get('engine') == ENGINE
        and same_json_value(run.get('solver'), SOLVER)
        and type(run.get('seed')) is int and run['seed'] == SEED
        and run.get('development') is False
        and run.get('smoke') is False
        and type(run.get('world_count')) is int and run['world_count'] == WORLDS
        and type(run.get('workers')) is int and run['workers'] == 1
        and run.get('process_start_method') == POOL_START_METHOD
        and run.get('divisions') == list(divisions)
        and type(run.get('fixtures')) is int and run['fixtures'] == 19370
        and run.get('history_manifest') == HISTORY_MANIFEST
        and run.get('registered_target_manifest') == TARGET_MANIFEST
        and isinstance(source, dict)
        and valid_commit(source.get('commit'))
        and source.get('working_tree_clean') is True
        and formal_software_error(software) is None
    )
    if not registered:
        return 'run metadata does not match the registered formal S0 configuration'
    if (len(rows) != WORLDS or any(type(row.get('world')) is not int for row in rows)
            or [row.get('world') for row in rows] != list(range(WORLDS))):
        return 'S0 must have exactly 300 ordered world rows'
    world_failures = sum('error' in row for row in rows)
    if (type(failures) is not int or failures != world_failures or failures > 0.01 * WORLDS
            or type(summary.get('worlds')) is not int or summary['worlds'] != WORLDS):
        return 'S0 failure count must match the rows and stay within the registered 1% allowance'
    for row in rows:
        if 'error' in row:
            if not isinstance(row['error'], str):
                return f'world {row["world"]} has a malformed fit failure'
            continue
        try:
            rank_ess = row['rank_subset_ess']
            ranks = row['ranks']
            tree_hits = row['max_tree_depth_hits_by_chain']
            energy_bfmi = row['energy_bfmi']
            coverage = row['coverage']
            pair_coverage = row['pair_coverage']
            elo_pair_coverage = row['elo_pair_coverage']
            claims = row['claims']
            false_claims = row['false_claims']
            rhat = row['max_rank_normalized_rhat']
            bulk_ess = row['min_bulk_ess']
            tail_ess = row['min_tail_ess']
            depth_hits = row['max_tree_depth_hits']
            half_width = row['elo_pair_median_half_width']
            mean_accept_prob = row['mean_accept_prob']
            valid = (
                row.get('backend') == 'gpu'
                and type(row.get('warmup_per_chain')) is int and row['warmup_per_chain'] == NUTS_WARMUP
                and type(row.get('draws_per_chain')) is int and row['draws_per_chain'] == NUTS_DRAWS_PER_CHAIN
                and type(row.get('keep_every')) is int and row['keep_every'] == NUTS_KEEP_EVERY
                and type(row.get('completed_chains')) is int and row['completed_chains'] == NUTS_CHAINS
                and row.get('failed_chain') is None
                and type(row.get('divergences')) is int and row['divergences'] == 0
                and type(depth_hits) is int and depth_hits >= 0
                and isinstance(tree_hits, list) and len(tree_hits) == NUTS_CHAINS
                and all(type(value) is int and 0 <= value <= NUTS_DRAWS_PER_CHAIN for value in tree_hits)
                and depth_hits == sum(tree_hits)
                and depth_hits <= NUTS_CHAINS * NUTS_DRAWS_PER_CHAIN
                and isinstance(energy_bfmi, list) and len(energy_bfmi) == NUTS_CHAINS
                and all(value is None or (finite_number(value) and value >= 0) for value in energy_bfmi)
                and finite_number(mean_accept_prob) and 0 <= mean_accept_prob <= 1
                and isinstance(row.get('devices'), list) and bool(row['devices'])
                and all(isinstance(device, str) for device in row['devices'])
                and isinstance(coverage, list) and len(coverage) == len(divisions)
                and all(type(value) is bool for value in coverage)
                and isinstance(pair_coverage, list) and len(pair_coverage) == 36
                and all(type(value) is bool for value in pair_coverage)
                and isinstance(elo_pair_coverage, list) and len(elo_pair_coverage) == 36
                and all(type(value) is bool for value in elo_pair_coverage)
                and type(claims) is int and 0 <= claims <= 36
                and type(false_claims) is int and 0 <= false_claims <= claims
                and finite_number(half_width) and half_width >= 0
                and finite_number(rhat) and rhat < NUTS_RHAT_MAX
                and finite_number(bulk_ess) and bulk_ess >= NUTS_BULK_ESS_MIN
                and finite_number(tail_ess) and tail_ess >= NUTS_TAIL_ESS_MIN
                and isinstance(rank_ess, list) and len(rank_ess) == 6
                and all(finite_number(value) for value in rank_ess)
                and min(rank_ess) >= NUTS_RANK_SUBSET_ESS_MIN
                and isinstance(ranks, list) and len(ranks) == 6
                and all(finite_number(value) and 0 <= value <= 1 for value in ranks)
            )
        except (KeyError, TypeError, ValueError, OverflowError):
            valid = False
        if not valid:
            return f'world {row["world"]} does not meet the registered NUTS row requirements'
    try:
        recomputed = review(rows, divisions, 'S0')
    except (KeyError, TypeError, ValueError, IndexError, ArithmeticError) as error:
        return f'S0 rows cannot reproduce the registered gate inputs: {error}'
    if recomputed['passed'] is not True or summary.get('passed') is not True:
        return 'S0 world rows and summary must both pass every registered gate'
    if any(not same_json_value(summary.get(key), recomputed.get(key))
           for key in ('failures', 'coverage', 'false_claim_rate', 'rank_p_values')):
        return 'summary.json gate inputs do not match a recomputation from worlds.jsonl'
    return None


def source_metadata():
    """Identify the source tree that produced a run, when Git is available."""
    checkout = Path(__file__).resolve().parents[1]
    try:
        commit = subprocess.run(
            ['git', 'rev-parse', 'HEAD'], cwd=checkout, check=True, capture_output=True, text=True,
        ).stdout.strip()
        status = subprocess.run(
            ['git', 'status', '--porcelain', '--untracked-files=normal'],
            cwd=checkout, check=True, capture_output=True, text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {'commit': None, 'working_tree_clean': None}
    return {'commit': commit, 'working_tree_clean': not status}


def formal_source_error(source):
    if not isinstance(source, dict) or not valid_commit(source.get('commit')):
        return 'formal runs require an identifiable Git commit'
    if source.get('working_tree_clean') is not True:
        return 'formal runs require a clean source tree'
    return None


def software_metadata():
    software = {'python': platform.python_version()}
    for package in PINNED_SOFTWARE:
        try:
            software[package] = version(package)
        except PackageNotFoundError:
            software[package] = None
    return software


def formal_software_error(software):
    if not isinstance(software, dict) or not isinstance(software.get('python'), str):
        return 'formal runs require Python 3.13 and the pinned NUTS environment'
    if re.fullmatch(r'3\.13\.\d+(?:[a-zA-Z0-9.+-]*)?', software['python']) is None:
        return f'formal runs require Python 3.13, found {software["python"]}'
    mismatches = [
        f'{package}={software.get(package)} (expected {expected})'
        for package, expected in PINNED_SOFTWARE.items()
        if software.get(package) != expected
    ]
    if mismatches:
        return f'formal runs require the pinned NUTS environment: {", ".join(mismatches)}'
    return None


def formal_runtime_error():
    try:
        import jax
        backend = jax.default_backend()
        x64_enabled = bool(jax.config.read('jax_enable_x64'))
    except Exception as error:
        return f'formal runs require an initialized CUDA 12 JAX GPU with float64 enabled: {error}'
    if backend != 'gpu':
        return f'formal runs require the CUDA 12 JAX GPU backend, found {backend}'
    if not x64_enabled:
        return 'formal runs require JAX float64 to be enabled'
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=SCENARIOS)
    parser.add_argument('output', type=Path, help='New directory for the run and its report')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--smoke', action='store_true', help='One short run with a separate seed; cannot pass a gate')
    parser.add_argument('--development', action='store_true', help='Run the registered eight-world synthetic NUTS screen')
    parser.add_argument('--s0-run', type=Path, help='Completed passing formal S0 run directory required for formal S2/S3')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    if args.smoke and args.development:
        parser.error('--smoke and --development cannot be combined')
    if args.development and args.scenario != 'S0':
        parser.error('--development is reserved for the registered S0 synthetic screen')
    if args.scenario in ('S2', 'S3') and not args.smoke and args.s0_run is None:
        parser.error('formal S2/S3 requires --s0-run pointing to a completed passing formal S0 run')
    formal = not args.smoke and not args.development
    if formal and args.scenario == 'S0' and args.workers != 1:
        parser.error('formal S0 requires --workers 1')
    source = source_metadata()
    software = software_metadata()
    if formal and (reason := formal_source_error(source)):
        parser.error(reason)
    if formal and (reason := formal_software_error(software)):
        parser.error(reason)
    if formal and (reason := formal_runtime_error()):
        parser.error(reason)
    network = build_network()
    if args.scenario in ('S2', 'S3') and not args.smoke:
        if reason := formal_s0_gate_error(args.s0_run, network.divisions):
            parser.error(reason)
    args.output.mkdir(parents=True)
    seed = DEVELOPMENT_SEED if args.development else SEED
    world_count = DEVELOPMENT_WORLDS if args.development else WORLDS
    if args.smoke:
        world_count = 1
    (args.output / 'run.json').write_text(json.dumps({
        'scenario': args.scenario, 'engine': ENGINE,
        'solver': {
            **SOLVER,
            **(smoke_solver_metadata() if args.smoke else {}),
        },
        'seed': seed,
        'development': args.development, 'smoke': args.smoke, 'world_count': world_count,
        'software': software,
        'source': source, 'workers': args.workers, 'process_start_method': POOL_START_METHOD,
        'divisions': network.divisions, 'fixtures': len(network.fixtures),
        'history_manifest': HISTORY_MANIFEST, 'registered_target_manifest': TARGET_MANIFEST,
    }, indent=2, allow_nan=False) + '\n', encoding='utf-8')

    requests = [(args.scenario, index, args.smoke, seed) for index in range(world_count)]
    results = []
    with create_worker_pool(args.workers) as pool:
        with (args.output / 'worlds.jsonl').open('x', encoding='utf-8') as stream:
            for result in pool.map(simulate_world, requests):
                results.append(result)
                stream.write(json.dumps(result, allow_nan=False) + '\n')
                stream.flush()
    summary = review(results, network.divisions, args.scenario)
    if args.development:
        summary['passed'] = None
        summary['development_screen_passed'] = all('error' not in result for result in results)
        summary['development_worlds'] = len(results)
    report = json.dumps(summary, indent=2, allow_nan=False) + '\n'
    (args.output / 'summary.json').write_text(report, encoding='utf-8')
    print(report, end='')
    if (summary['passed'] is False and not args.development) or (
            any('error' in result for result in results) and (args.smoke or args.development)):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
