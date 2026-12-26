"""Frozen Elo and base-rate forecasts for the July replay."""

from collections import defaultdict
from datetime import date
from itertools import groupby

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logsumexp

from model.inputs import CONTINENTAL, CROSS_TIER
from model.strength import NEUTRAL, derivatives, log_probability


DIVISION_COUNTRY = {
    'Bundesliga': 'GER', 'Championship': 'ENG', 'Eredivisie': 'NED', 'La Liga': 'ESP',
    'Ligue 1': 'FRA', 'Premier League': 'ENG', 'Primeira Liga': 'POR', 'Segunda': 'ESP', 'Serie A': 'ITA',
}
SECOND_TIERS = ('Championship', 'Segunda')
TOP_FLIGHTS = tuple(division for division in DIVISION_COUNTRY if division not in SECOND_TIERS)
CUP_PAIRS = {
    'FA Cup': {'Premier League', 'Championship'}, 'EFL Cup': {'Premier League', 'Championship'},
    'Copa del Rey': {'La Liga', 'Segunda'},
}
SHARES = np.array([1.0, 0.5, 0.0])
ELO_HOME = 60
INITIAL_RATING = 1500.0
CALIBRATION_CENTER = np.array([np.log(10), 0.55])
CALIBRATION_SCALE = np.array([2.0, 0.5])
CALIBRATION_BOUND = 1e-6
CALIBRATION_TOLERANCE = 1e-6
NEWTON_STEPS = 8
NEWTON_BACKTRACKS = 24


def target_class(match):
    if match.phase != 'main':
        return None
    home, away = match.home_division, match.away_division
    if match.competition in CONTINENTAL:
        return 'U' if home != away and home in TOP_FLIGHTS and away in TOP_FLIGHTS else None
    if match.competition in CROSS_TIER:
        return 'C' if {home, away} == CUP_PAIRS[match.competition] else None
    return 'D' if home == away == match.competition and home in DIVISION_COUNTRY else None


def country(match):
    return DIVISION_COUNTRY[match.home_division]


def benchmark_stratum(match, *, elo):
    kind = target_class(match)
    if kind == 'U' or (kind == 'C' and elo):
        return 'U+C' if elo else 'U'
    return f'{kind}:{country(match)}'


def ordered_logs(gap, threshold):
    gap, threshold = np.asarray(gap, dtype=float), np.asarray(threshold, dtype=float)
    if not np.isfinite(gap).all() or not np.isfinite(threshold).all() or np.any(threshold <= 0):
        raise ValueError('Forecast gaps must be finite and thresholds must be finite and positive')
    logs = log_probability(gap[..., None], threshold[..., None], np.arange(3))
    if not np.isfinite(logs).all():
        raise ValueError('Nonfinite ordered log probabilities')
    return logs - logsumexp(logs, axis=-1, keepdims=True)


def home_offset(match):
    return 0 if match.venue in NEUTRAL else ELO_HOME


def elo_gap(match, ratings):
    return (ratings.get(match.home, INITIAL_RATING) - ratings.get(match.away, INITIAL_RATING)
            + home_offset(match)) / 400


def elo_day(ratings, fixtures, outcomes):
    changes = defaultdict(float)
    for match, outcome in zip(fixtures, outcomes, strict=True):
        delta = 20 * (SHARES[outcome] - expit(np.log(10) * elo_gap(match, ratings)))
        changes[match.home] += delta
        changes[match.away] -= delta
    for club, delta in changes.items():
        ratings[club] = ratings.get(club, INITIAL_RATING) + delta


def elo_boundary(ratings, previous, current):
    roster = defaultdict(list)
    leavers = defaultdict(list)
    for club in sorted(previous):
        division = previous[club]
        rating = ratings.get(club, INITIAL_RATING)
        roster[division].append(rating)
        if club not in current:
            leavers[division].append(rating)
    entrant_ratings = {club: np.mean(leavers[division] or roster[division] or [INITIAL_RATING])
                       for club, division in current.items() if club not in previous}
    ratings.update(entrant_ratings)


def elo_snapshots(fixtures, outcomes, membership, july, origin):
    records = sorted(zip(fixtures, outcomes, strict=True), key=lambda record: record[0].key)
    years = {year: list(rows) for year, rows in groupby(records, key=lambda record: record[0].season)}
    ratings, previous, snapshots = {}, {}, {}
    for year in range(2020, origin + 1):
        current = (july[year] if year > 2020 else
                   {club: division for (season, club), division in membership.items() if season == 2020})
        if year > 2020:
            elo_boundary(ratings, previous, current)
        snapshots[year] = ratings.copy()
        for _, rows in groupby(years.get(year, []), key=lambda record: record[0].day):
            daily = list(rows)
            elo_day(ratings, *zip(*daily, strict=True))
        previous = current
    return snapshots


def calibrate_elo(gaps, outcomes):
    if not len(gaps):
        return CALIBRATION_CENTER.copy()
    gaps, outcomes = np.asarray(gaps, dtype=float), np.asarray(outcomes, dtype=int)

    def objective(parameters, *, curvature=False):
        beta, threshold = parameters
        gap = beta * gaps
        gap_score, threshold_score, gap_weight, cross_weight, threshold_weight = derivatives(gap, threshold, outcomes)
        prior = (parameters - CALIBRATION_CENTER) / CALIBRATION_SCALE
        value = -log_probability(gap, threshold, outcomes).sum() + 0.5 * (prior @ prior)
        gradient = prior / CALIBRATION_SCALE - [gap_score @ gaps, threshold_score.sum()]
        if not curvature:
            return value, gradient
        cross = cross_weight @ gaps
        hessian = np.array([[gap_weight @ (gaps**2), cross], [cross, threshold_weight.sum()]])
        hessian += np.diag(1 / CALIBRATION_SCALE**2)
        return value, gradient, hessian

    result = minimize(objective, CALIBRATION_CENTER, method='L-BFGS-B', jac=True,
                      bounds=[(CALIBRATION_BOUND, None)] * 2,
                      options={'ftol': 1e-14, 'gtol': 1e-8, 'maxiter': 1000})
    if not np.isfinite(result.x).all() or not np.isfinite(result.fun) or not np.isfinite(result.jac).all():
        raise ValueError('Elo calibration returned a nonfinite result')
    parameters, gradient = finish_elo(objective, result.x)
    if not np.isfinite(gradient).all() or np.max(np.abs(gradient)) > CALIBRATION_TOLERANCE:
        raise ValueError(f'Elo calibration did not converge: projected gradient {gradient.tolist()}')
    return parameters


def projected_gradient(parameters, gradient):
    return np.where((parameters <= CALIBRATION_BOUND) & (gradient > 0), 0, gradient)


def newton_direction(parameters, gradient, hessian):
    at_bound = parameters <= CALIBRATION_BOUND
    free = ~(at_bound & (gradient >= 0))
    direction = np.zeros_like(parameters)
    while free.any():
        direction[free] = -np.linalg.solve(hessian[np.ix_(free, free)], gradient[free])
        blocked = at_bound & (direction < 0)
        if not blocked.any():
            break
        direction[blocked] = 0
        free[blocked] = False
    return direction


def finish_elo(objective, parameters):
    for _ in range(NEWTON_STEPS):
        value, gradient, hessian = objective(parameters, curvature=True)
        if np.max(np.abs(projected_gradient(parameters, gradient))) <= CALIBRATION_TOLERANCE:
            break
        direction = newton_direction(parameters, gradient, hessian)
        decreasing = direction < 0
        step = min(1.0, np.min((CALIBRATION_BOUND - parameters[decreasing]) / direction[decreasing], initial=np.inf))
        for _ in range(NEWTON_BACKTRACKS + 1):
            candidate = np.maximum(CALIBRATION_BOUND, parameters + step * direction)
            if np.array_equal(candidate, parameters):
                return parameters, projected_gradient(parameters, gradient)
            candidate_value, _ = objective(candidate)
            if candidate_value <= value + 4 * np.spacing(max(1.0, abs(value))):
                parameters = candidate
                break
            step *= 0.5
        else:
            break
    _, gradient = objective(parameters)
    return parameters, projected_gradient(parameters, gradient)


def elo_forecast(fixtures, outcomes, membership, july, origin, targets):
    snapshots = elo_snapshots(fixtures, outcomes, membership, july, origin)
    gaps, labels = defaultdict(list), defaultdict(list)
    for match, outcome in zip(fixtures, outcomes, strict=True):
        if 2021 <= match.season < origin and target_class(match):
            stratum = benchmark_stratum(match, elo=True)
            gaps[stratum].append(elo_gap(match, snapshots[match.season]))
            labels[stratum].append(outcome)
    strata = sorted({benchmark_stratum(match, elo=True) for match in targets})
    parameters = {stratum: calibrate_elo(gaps[stratum], labels[stratum]) for stratum in strata}
    logs = []
    for match in targets:
        beta, threshold = parameters[benchmark_stratum(match, elo=True)]
        logs.append(ordered_logs(beta * elo_gap(match, snapshots[origin]), threshold))
    details = {name: {'rows': len(gaps[name]), 'beta': float(beta), 'threshold': float(threshold)}
               for name, (beta, threshold) in parameters.items()}
    return np.asarray(logs), details


def base_rate_forecast(fixtures, outcomes, targets):
    counts = defaultdict(lambda: np.zeros(3, dtype=int))
    for match, outcome in zip(fixtures, outcomes, strict=True):
        if target_class(match) and match.venue not in NEUTRAL:
            counts[benchmark_stratum(match, elo=False)][outcome] += 1
    probabilities = []
    for match in targets:
        observed = counts[benchmark_stratum(match, elo=False)]
        rates = (observed + 0.5) / (observed.sum() + 1.5)
        if match.venue in NEUTRAL:
            rates[[0, 2]] = (rates[0] + rates[2]) / 2
        probabilities.append(rates)
    return np.log(probabilities), {name: values.tolist() for name, values in sorted(counts.items())}
