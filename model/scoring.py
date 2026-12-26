"""Paired forecast losses and the joint points-share predictive reference."""

from collections import defaultdict
from hashlib import sha256
from math import ceil, sqrt

import numpy as np
from scipy.sparse import csr_matrix
from scipy.special import logsumexp
from scipy.stats import binom

from model.benchmarks import DIVISION_COUNTRY, SECOND_TIERS, SHARES, TOP_FLIGHTS, target_class


SEED = 2026122602
BOOTSTRAPS = 10000
REFERENCES = 20000
THIRDS = ('top', 'middle', 'bottom')
FAMILIES = {'U': TOP_FLIGHTS, 'D': THIRDS, 'C': SECOND_TIERS}
GROUPS = tuple((family, row) for family, rows in FAMILIES.items() for row in rows) + tuple(
    ('D', f'{division}:{third}') for division in DIVISION_COUNTRY for third in THIRDS)
MANDATORY = sum(map(len, FAMILIES.values()))


def seed_words(purpose, year, name):
    words = sha256(name.encode('utf-8')).digest()[:16]
    return [SEED, purpose, year, *(int.from_bytes(words[i:i + 4], 'little') for i in range(0, 16, 4))]


def rng(purpose, year, name):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed_words(purpose, year, name))))


def mixture_logs(draw_logs):
    logs = logsumexp(draw_logs, axis=0) - np.log(len(draw_logs))
    if not np.isfinite(logs).all():
        raise ValueError('Nonfinite predictive mixture')
    return logs - logsumexp(logs, axis=-1, keepdims=True)


def group_endpoints(fixtures, thirds):
    indices = {key: index for index, key in enumerate(GROUPS)}
    home = np.zeros((len(fixtures), len(GROUPS)), dtype=bool)
    away = np.zeros_like(home)
    for index, match in enumerate(fixtures):
        family = target_class(match)
        for club, division, endpoints in ((match.home, match.home_division, home),
                                          (match.away, match.away_division, away)):
            if family == 'D':
                third = thirds[club]
                endpoints[index, indices['D', third]] = True
                endpoints[index, indices['D', f'{division}:{third}']] = True
            elif family == 'U' or (family == 'C' and division in SECOND_TIERS):
                endpoints[index, indices[family, division]] = True
    return home, away


def group_moments(probabilities, home, away):
    """Return moments of the unnormalized sum of endpoint shares."""
    weights = csr_matrix(home.astype(float) - away)
    expected_home = probabilities[..., 0] + 0.5 * probabilities[..., 1]
    conditional_var = sum(probabilities[..., code] * (share - expected_home)**2
                          for code, share in enumerate(SHARES))
    means = expected_home @ weights + away.sum(axis=0)
    variance = (conditional_var @ weights.power(2)).mean(axis=0) + means.var(axis=0)
    return means, variance


def simulate_shares(probabilities, home, away, selection_rng, outcome_rng, replicates, batch=256):
    weights = csr_matrix(home.astype(float) - away)
    away_count = away.sum(axis=0)
    cumulative = np.cumsum(probabilities[..., :2], axis=-1)
    selected = selection_rng.integers(len(probabilities), size=replicates)
    sums = np.empty((replicates, len(away_count)))
    for start in range(0, replicates, batch):
        rows = slice(start, start + batch)
        draws = cumulative[selected[rows]]
        uniforms = outcome_rng.random(draws.shape[:2])
        shares = 0.5 * ((uniforms < draws[..., 0]).astype(float) + (uniforms < draws[..., 1]))
        sums[rows] = shares @ weights + away_count
    return sums


def standardized(sums, mean, variance):
    valid = np.isfinite(variance) & (variance > 0)
    scale = np.sqrt(variance, out=np.ones_like(variance, dtype=float), where=valid)
    return np.divide(sums - mean, scale, out=np.full_like(sums, np.nan, dtype=float), where=valid)


def reference_maxima(sums, mean, variance, counts):
    z = standardized(sums, mean, variance)
    maxima = {}
    for family, rows in FAMILIES.items():
        indices = [GROUPS.index((family, row)) for row in rows]
        if family == 'C':
            indices = [index for index in indices if counts[index] > 0]
        maxima[family] = np.max(np.abs(z[:, indices]), axis=1) if indices else np.full(len(z), np.nan)
    return maxima


def reference_limit(maxima):
    if not np.isfinite(maxima).all():
        return {'limit': None, 'limitMcBand': None}
    ordered = np.sort(maxima)
    n = len(ordered)
    low, high = binom.ppf((0.025, 0.975), n, 0.95).astype(int)
    return {'limit': float(ordered[ceil(0.95 * n) - 1]),
            'limitMcBand': interval((ordered[max(1, low) - 1], ordered[min(n, high + 1) - 1]))}


def family_gate(rows, maxima):
    report = reference_limit(maxima)
    available = [row for row in rows if row['standardized'] is not None]
    worst = max(available, key=lambda row: abs(row['standardized']), default=None)
    maximum = abs(worst['standardized']) if worst else None
    limit = report['limit']
    report.update(observedMax=maximum, worstRow=worst['group'] if worst else None, tail=None, status='review')
    if limit is not None and worst is not None and len(available) == len(rows):
        report['tail'] = float((1 + np.count_nonzero(maxima >= maximum)) / (1 + len(maxima)))
        report['status'] = 'fail' if maximum > limit else 'pass'
    return report


def calibration_rows(fixtures, outcomes, home, away, mean, variance):
    counts = home.sum(axis=0) + away.sum(axis=0)
    sums = SHARES[outcomes] @ (home.astype(float) - away) + away.sum(axis=0)
    z = standardized(sums, mean, variance)
    rows = []
    for index, (family, name) in enumerate(GROUPS):
        n = int(counts[index])
        matches = np.flatnonzero(home[:, index] | away[:, index])
        clubs = {fixtures[i].home for i in matches if home[i, index]}
        clubs.update(fixtures[i].away for i in matches if away[i, index])
        ties = {tie_key(fixtures[i]) for i in matches}
        residual = float(z[index]) if np.isfinite(z[index]) else None
        rows.append({'group': name, 'kind': {'U': 'uefa', 'C': 'cup', 'D': 'third'}[family],
                     'results': n, 'matches': len(matches), 'clubs': len(clubs), 'ties': len(ties),
                     'observed': float(sums[index] / n) if n else None,
                     'expected': float(mean[index] / n) if n and np.isfinite(mean[index]) else None,
                     'predictiveVariance': float(variance[index] / n**2) if n and np.isfinite(variance[index]) else None,
                     'standardized': residual, 'sparse': 0 < n < 20,
                     'investigate': residual is not None and abs(residual) > 2,
                     'reason': None if residual is not None else (
                         'no endpoints' if not n else 'no positive finite predictive variance')})
    return rows


def tie_key(match):
    if target_class(match) == 'D':
        return match.key
    return match.season, match.competition, round_label(match), tuple(sorted((match.home, match.away)))


def round_label(match):
    stage = match.stage.casefold().removeprefix('finals, ').replace('-', '')
    if stage.startswith(('group', 'gruppe')):
        return 'group'
    if stage.startswith('league'):
        return 'league'
    if stage.startswith(('playoff', 'knockout playoff')):
        return 'playoff'
    return {'1/8 finals': 'round of 16', 'sechzehntelfinale': 'round of 32', 'quarterfinal': 'quarterfinals',
            'semifinal': 'semifinals'}.get(stage, stage)


def block_totals(fixtures, differences):
    groups = defaultdict(list)
    for match, difference in zip(fixtures, differences, strict=True):
        pair = tuple(sorted((match.home_division, match.away_division)))
        groups[pair].append(difference)
    blocks = [groups[key] for key in sorted(groups)]
    return np.array([np.sum(block, axis=0) for block in blocks]), np.array([len(block) for block in blocks])


def bootstrap_cell(totals, counts, generator, replicates, batch=256):
    means = np.empty((replicates, totals.shape[1]))
    for start in range(0, replicates, batch):
        rows = slice(start, min(start + batch, replicates))
        chosen = generator.integers(len(counts), size=(rows.stop - start, len(counts)))
        means[rows] = totals[chosen].sum(axis=1) / counts[chosen].sum(axis=1)[:, None]
    return means


def interval(bounds):
    low, high = bounds
    return {'low': float(low), 'high': float(high)}


def bootstrap(cells, replicates=BOOTSTRAPS):
    """Keep each observed origin-by-class count fixed when pooling cell means."""
    summaries = []
    for purpose, label in ((3, 'byMatch'), (4, 'byPairSeason')):
        sampled = {}
        for (year, kind), (fixtures, differences) in sorted(cells.items()):
            if len(fixtures):
                totals, counts = ((differences, np.ones(len(fixtures), dtype=int)) if purpose == 3
                                  else block_totals(fixtures, differences))
                sampled[year, kind] = len(fixtures) * bootstrap_cell(
                    totals, counts, rng(purpose, year, kind), replicates)
        counts = {cell: len(fixtures) for cell, (fixtures, _) in cells.items()}
        for subset, keys in [('cross', list(cells)), *[(kind, [key for key in cells if key[1] == kind])
                                                       for kind in ('U', 'C')]]:
            n = sum(counts[key] for key in keys)
            if n:
                pooled = sum(sampled[key] for key in keys if key in sampled) / n
                bounds = np.quantile(pooled, (0.05, 0.95), axis=0, method='linear')
                summaries.append((subset, label, [interval(bound) for bound in bounds.T]))
    return summaries


def loss_gate(elo, base_rates, mcse):
    if not np.isfinite([elo, base_rates, mcse]).all():
        return {'status': 'review', 'observedStatus': 'review'}
    observed = 'pass' if elo <= 0 and base_rates < 0 else 'fail'
    uncertain = mcse > 0 and min(abs(elo), abs(base_rates)) <= 2 * mcse
    return {'status': 'review' if uncertain and observed == 'pass' else observed,
            'observedStatus': observed, 'mcse': float(mcse), 'nearZero': bool(uncertain)}


def loss_mcse(draw_logs, mixture, outcome, cross, total):
    index = np.flatnonzero(cross)
    ratios = draw_logs[:, index, outcome[index]] - mixture[index, outcome[index]]
    influence = -np.expm1(ratios).sum(axis=1) / total
    batches = influence.reshape(4, 20, 25).mean(axis=-1)
    return float(batches.std(ddof=1) / sqrt(batches.size))
