"""Run the registered synthetic calibration checks without reading match outcomes."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from time import monotonic

import numpy as np
from scipy.sparse.linalg import spsolve_triangular
from scipy.stats import kstest

from model.inputs import CONTINENTAL, HISTORY_MANIFEST, TARGET_MANIFEST, load_history
from model.strength import (
    ELO_UNIT,
    HYPERPARAMETER_GRADIENT_LIMIT,
    HYPERPARAMETER_GRADIENT_STEP,
    HYPERPARAMETER_GTOL,
    HYPERPARAMETER_MAXITER,
    PRIOR_LOCATION,
    PRIOR_SCALE,
    Network,
    log_probability,
    posterior,
    sample_results,
)
from model.summary import whole_rosters


SCENARIOS = {'S0': 0, 'S2': 2, 'S3': 3}
SEED = 2026122232
WORLDS = 300
POSTERIOR_DRAWS = 2000
CALIBRATION_DRAWS = 999
ENGINE = 'importance-laplace-centered-bfgs'
SOLVER = {
    'method': 'BFGS',
    'gradient': 'centered finite difference',
    'step': HYPERPARAMETER_GRADIENT_STEP,
    'gtol': HYPERPARAMETER_GTOL,
    'maxiter': HYPERPARAMETER_MAXITER,
    'accepted_gradient_inf_norm': HYPERPARAMETER_GRADIENT_LIMIT,
}
NETWORK = None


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


def simulate_world(request):
    scenario, index, smoke = request
    world_rng, fit_rng, rank_rng = [np.random.default_rng(sequence) for sequence in
                                    np.random.SeedSequence([SEED, SCENARIOS[scenario], index, int(smoke)]).spawn(3)]
    started = monotonic()
    try:
        coordinates, truth, outcomes = simulate_truth(NETWORK, scenario, world_rng)
        states, hyperparameters, ess = posterior(NETWORK, outcomes, fit_rng,
                                                  importance_draws=16 if smoke else 100,
                                                  draws=128 if smoke else POSTERIOR_DRAWS)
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
        result = {
            'coverage': ((lower <= true_headline[0]) & (true_headline[0] <= upper)).tolist(),
            'pair_coverage': ((pair_lower <= true_difference) & (true_difference <= pair_upper)).tolist(),
            'elo_pair_coverage': ((linear_lower <= true_linear_gap) & (true_linear_gap <= linear_upper)).tolist(),
            'elo_pair_median_half_width': float(np.median((linear_upper - linear_lower) / 2)),
            'claims': int(np.sum(positive | negative)),
            'false_claims': int(np.sum((positive & (true_difference <= 0)) | (negative & (true_difference >= 0)))),
            'importance_ess': ess,
        }
        if scenario == 'S0':
            result['ranks'] = calibration_ranks(NETWORK, coordinates, truth, outcomes, hyperparameters, states, rank_rng)
    except (RuntimeError, ValueError, np.linalg.LinAlgError) as error:
        result = {'error': str(error)}
    return {'world': index, 'seconds': round(monotonic() - started, 2), **result}


def initialize():
    global NETWORK
    NETWORK = build_network()


def review(results, divisions, scenario):
    failures = sum('error' in result for result in results)
    covered = np.asarray([result.get('coverage', [False] * len(divisions)) for result in results], dtype=float)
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
        summary['median_elo_pair_half_width'] = float(np.median([result['elo_pair_median_half_width'] for result in complete]))
        summary['median_importance_ess'] = float(np.median([result['importance_ess'] for result in complete]))
    passed = failures <= 0.01 * len(results) and np.all(coverage >= 0.85) and false_claim_rate <= 0.05
    if scenario == 'S0':
        names = ('club_spread', 'retention', 'division_drift', 'outside_spread', 'europe_spread', 'log_likelihood')
        ranks = np.asarray([result['ranks'] for result in complete]).reshape((-1, len(names)))
        p_values = [float(kstest(column, 'uniform').pvalue) if len(column) else 0 for column in ranks.T]
        summary['rank_p_values'] = dict(zip(names, p_values, strict=True))
        passed = passed and np.all(coverage <= 0.95) and min(p_values) > 0.05 / len(names)
    summary['passed'] = bool(passed) if len(results) == WORLDS else None
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=SCENARIOS)
    parser.add_argument('output', type=Path, help='New directory for the run and its report')
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--smoke', action='store_true', help='One short run with a separate seed; cannot pass a gate')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    args.output.mkdir(parents=True)
    network = build_network()
    (args.output / 'run.json').write_text(json.dumps({
        'scenario': args.scenario, 'engine': ENGINE, 'solver': SOLVER, 'seed': SEED, 'smoke': args.smoke,
        'divisions': network.divisions, 'fixtures': len(network.fixtures),
        'history_manifest': HISTORY_MANIFEST, 'registered_target_manifest': TARGET_MANIFEST,
    }, indent=2) + '\n', encoding='utf-8')

    requests = [(args.scenario, index, args.smoke) for index in range(1 if args.smoke else WORLDS)]
    results = []
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        with (args.output / 'worlds.jsonl').open('x', encoding='utf-8') as stream:
            for result in pool.map(simulate_world, requests):
                results.append(result)
                stream.write(json.dumps(result) + '\n')
                stream.flush()
    summary = review(results, network.divisions, args.scenario)
    report = json.dumps(summary, indent=2) + '\n'
    (args.output / 'summary.json').write_text(report, encoding='utf-8')
    print(report, end='')
    if summary['passed'] is False or any('error' in result for result in results) and args.smoke:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
