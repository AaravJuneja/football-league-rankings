"""Results-only European club and division model with a separate UEFA term."""

from copy import copy
from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy.linalg import cholesky, cho_solve, solve_triangular
from scipy.optimize import minimize
from scipy.special import expit, log_expit, logit, softmax

from model.inputs import CONTINENTAL, CROSS_TIER


PRIOR_LOCATION = np.array([np.log(0.5), logit(0.8), np.log(0.10), np.log(0.70), np.log(0.30)])
PRIOR_SCALE = np.array([0.3, 0.6, 0.6, 0.4, 0.5])
NEUTRAL = {'neutral', 'relocated neutral'}
ELO_UNIT = 400 / np.log(10)
HYPERPARAMETER_GRADIENT_STEP = 0.025
HYPERPARAMETER_GTOL = 0.15
HYPERPARAMETER_MAXITER = 18
HYPERPARAMETER_GRADIENT_LIMIT = 0.5


def log_probability(gap, threshold, outcome):
    home = gap - threshold
    away = -gap - threshold
    draw = log_expit(-home) + log_expit(-away) + np.log(-np.expm1(-2 * threshold))
    return np.where(outcome == 0, log_expit(home), np.where(outcome == 2, log_expit(away), draw))


def sample_results(gap, threshold, rng):
    uniform = rng.random(len(gap))
    return np.where(uniform < expit(gap - threshold), 0, np.where(uniform < expit(gap + threshold), 1, 2))


def centered_gradient(function, point, step=HYPERPARAMETER_GRADIENT_STEP):
    point = np.asarray(point, dtype=float)
    gradient = np.empty_like(point)
    for index in range(point.size):
        offset = np.zeros_like(point)
        offset[index] = step
        gradient[index] = (function(point + offset) - function(point - offset)) / (2 * step)
    return gradient


def derivatives(gap, threshold, outcome):
    """Score vector and negative Hessian entries for gap and draw threshold."""
    home = expit(gap - threshold)
    away = expit(-gap - threshold)
    home_weight = home * (1 - home)
    away_weight = away * (1 - away)
    draw_scale = -np.expm1(-2 * threshold)
    draw_score = 2 * np.exp(-2 * threshold) / draw_scale
    draw_weight = 2 * draw_score / draw_scale
    return (
        np.choose(outcome, (1 - home, away - home, away - 1)),
        np.choose(outcome, (home - 1, home + away + draw_score, away - 1)),
        np.choose(outcome, (home_weight, home_weight + away_weight, away_weight)),
        np.choose(outcome, (-home_weight, away_weight - home_weight, away_weight)),
        np.choose(outcome, (home_weight, home_weight + away_weight + draw_weight, away_weight)),
    )


class Network:
    def __init__(self, fixtures, membership, final_season):
        self.fixtures = tuple(fixtures)
        self.final_season = final_season
        self.first_season = min(season for season, _ in membership)
        self.membership = {key: division for key, division in membership.items() if key[0] <= final_season}
        self.divisions = tuple(sorted(set(self.membership.values())))
        self.countries = tuple(sorted({club.split(':')[0] for _, club in self.membership}))
        observed = {(match.season, club) for match in self.fixtures for club in (match.home, match.away)}
        self.club_seasons = tuple(sorted(observed | self.membership.keys()))
        self.european_clubs = tuple(sorted({club for match in self.fixtures if match.competition in CONTINENTAL
                                            for club in (match.home, match.away)}))
        groups = (*self.countries, 'UEFA')
        keys = [('outside',), ('entrant',), ('closed_doors',)]
        keys.extend((parameter, group) for parameter in ('home', 'threshold') for group in groups)
        keys.extend(('europe', club) for club in self.european_clubs)
        keys.extend(('division', season, division) for season in range(self.first_season, final_season + 1)
                    for division in self.divisions)
        keys.extend(('club', *key) for key in self.club_seasons)
        self.index = {key: index for index, key in enumerate(keys)}
        self.thresholds = np.array([self.index['threshold', group] for group in groups])
        self.rosters = {}
        for division in self.divisions:
            self.rosters[division] = tuple(club for season, club in self.club_seasons if season == final_season
                                           and self.membership.get((season, club)) == division)
        self.design, self.threshold_index = self.match_design(self.fixtures)
        self.threshold_design = sparse.csr_matrix(
            (np.ones(len(self.fixtures)), (np.arange(len(self.fixtures)), self.threshold_index)), shape=self.design.shape,
        )

    def match_design(self, fixtures):
        rows, columns, coefficients, thresholds = [], [], [], []
        for row, match in enumerate(fixtures):
            country = match.home.split(':')[0]
            international = match.competition in CONTINENTAL
            cup = match.competition in CROSS_TIER
            effects = {('club', match.season, match.home): 1, ('club', match.season, match.away): -1}
            if international:
                for club, sign in ((match.home, 1), (match.away, -1)):
                    if ('europe', club) in self.index:
                        effects['europe', club] = sign
            if match.venue not in NEUTRAL:
                effects['home', 'UEFA' if international else country] = 1
                if match.season == 2020:
                    effects['closed_doors',] = 1
            rows.extend([row] * len(effects))
            columns.extend(self.index[key] for key in effects)
            coefficients.extend(effects.values())
            thresholds.append(self.index['threshold', 'UEFA' if international or cup else country])
        design = sparse.csr_matrix((coefficients, (rows, columns)), shape=(len(fixtures), len(self.index)))
        return design, np.asarray(thresholds, dtype=int)

    def with_rows(self, keep):
        """Mask likelihood rows without changing the latent state or roster support."""
        keep = np.asarray(keep)
        if keep.dtype != bool or keep.shape != (len(self.fixtures),):
            raise ValueError('The fixture mask must have one boolean per row')
        network = copy(self)
        network.fixtures = tuple(fixture for fixture, kept in zip(self.fixtures, keep, strict=True) if kept)
        network.design = self.design[keep]
        network.threshold_index = self.threshold_index[keep]
        network.threshold_design = self.threshold_design[keep]
        return network

    def prior(self, coordinates, shifts=None):
        """Return independent Gaussian residuals as A @ state - mean."""
        values = PRIOR_LOCATION + PRIOR_SCALE * coordinates
        tau, sigma_division, tau_outside, kappa = np.exp(values[[0, 2, 3, 4]])
        rho = expit(values[1])
        transitions = tau * np.sqrt(1 - rho**2)
        rows, columns, coefficients = [], [], []
        mean = np.zeros(len(self.index))
        scale = np.empty(len(self.index))

        def residual(key, sd, location=0, predictors=()):
            row = self.index[key]
            mean[row], scale[row] = location, sd
            for predictor, weight in predictors:
                rows.append(row)
                columns.append(self.index[predictor])
                coefficients.append(-weight)

        residual(('outside',), 1.5)
        residual(('entrant',), 0.5)
        residual(('closed_doors',), 0.2)
        for group in (*self.countries, 'UEFA'):
            residual(('home', group), 0.25, 0.35)
            residual(('threshold', group), 0.15, 0.55)
        for club in self.european_clubs:
            residual(('europe', club), kappa)

        shifts = shifts or {}
        for season in range(self.first_season, self.final_season + 1):
            for division in self.divisions:
                key = ('division', season, division)
                if season == self.first_season:
                    residual(key, 1.5, shifts.get(division, 0))
                else:
                    residual(key, sigma_division, predictors=((('division', season - 1, division), 1),))

        last_outside = {}
        for season, club in self.club_seasons:
            key = ('club', season, club)
            division = self.membership.get((season, club))
            if division:
                last_outside.pop(club, None)
                level = ('division', season, division)
                if (season - 1, club) in self.membership:
                    # A mover carries strength relative to the destination's previous level.
                    predictors = ((level, 1), (('club', season - 1, club), rho),
                                  (('division', season - 1, division), -rho))
                    residual(key, transitions, predictors=predictors)
                else:
                    predictors = [(level, 1)]
                    if season > self.first_season:
                        predictors.append((('entrant',), 1))
                    residual(key, tau, predictors=predictors)
            else:
                previous = last_outside.get(club)
                if previous is None:
                    residual(key, tau_outside, predictors=((('outside',), 1),))
                else:
                    retention = rho ** (season - previous)
                    predictors = ((('outside',), 1 - retention), (('club', previous, club), retention))
                    residual(key, tau_outside * np.sqrt(1 - retention**2), predictors=predictors)
                last_outside[club] = season

        matrix = sparse.eye(len(self.index), format='csr') + sparse.csr_matrix(
            (coefficients, (rows, columns)), shape=(len(self.index), len(self.index)),
        )
        return matrix, mean, scale

    def roster_draws(self, states):
        return {division: states[:, [self.index['club', self.final_season, club] for club in roster]]
                for division, roster in self.rosters.items()}


@dataclass(frozen=True, slots=True)
class ConditionalFit:
    mode: np.ndarray
    factor: np.ndarray
    log_evidence: float


def conditional_fit(network, outcomes, coordinates, start=None, shifts=None):
    matrix, mean, scale = network.prior(coordinates, shifts)
    weighted = matrix.multiply((1 / scale)[:, None]).tocsr()
    precision = (weighted.T @ weighted).toarray()
    prior_center = weighted.T @ (mean / scale)
    design, threshold_design, threshold_index = network.design, network.threshold_design, network.threshold_index
    design_t, threshold_t = design.T.tocsr(), threshold_design.T.tocsr()
    state = np.zeros(len(mean)) if start is None else start.copy()
    if start is None:
        state[network.thresholds] = mean[network.thresholds]

    def log_joint(candidate):
        thresholds = candidate[threshold_index]
        if np.min(candidate[network.thresholds]) <= 0:
            return -np.inf
        residuals = weighted @ candidate - mean / scale
        return log_probability(design @ candidate, thresholds, outcomes).sum() - 0.5 * (residuals @ residuals)

    objective = log_joint(state)
    for _ in range(45):
        de, dt, ee, et, tt = derivatives(design @ state, state[threshold_index], outcomes)
        gradient = design_t @ de + threshold_t @ dt - precision @ state + prior_center
        mixed = design_t @ threshold_design.multiply(et[:, None])
        likelihood_precision = (design_t @ design.multiply(ee[:, None]) + mixed + mixed.T
                                + threshold_t @ threshold_design.multiply(tt[:, None]))
        factor = cholesky(precision + likelihood_precision.toarray(), lower=True, check_finite=False)
        step = cho_solve((factor, True), gradient, check_finite=False)
        if gradient @ step < 1e-8:
            evidence = objective - np.log(scale).sum() - np.log(factor.diagonal()).sum()
            return ConditionalFit(state, factor, float(evidence))
        step_size = 1.
        while step_size >= 2**-20:
            candidate = state + step_size * step
            next_objective = log_joint(candidate)
            if next_objective >= objective:
                state, objective = candidate, next_objective
                break
            step_size /= 2
        else:
            raise RuntimeError('Conditional fit could not improve its objective')
    raise RuntimeError('Conditional fit did not converge')


def fit_hyperparameters(network, outcomes, conditional_fit=conditional_fit):
    dimensions = len(PRIOR_LOCATION)
    cached = {}
    warm_start = None

    def log_target(coordinates):
        nonlocal warm_start
        key = tuple(coordinates)
        if key not in cached:
            fit = conditional_fit(network, outcomes, coordinates, warm_start)
            warm_start = fit.mode
            cached[key] = fit.log_evidence - (coordinates @ coordinates) / 2
        return cached[key]

    def objective(coordinates):
        return -log_target(coordinates)

    initial_gradient = None

    def gradient(coordinates):
        nonlocal initial_gradient
        result = centered_gradient(objective, coordinates)
        if initial_gradient is None:
            initial_gradient = result.copy()
        return result

    def current_warm_start():
        return warm_start

    optimum = minimize(objective, np.zeros(dimensions), method='BFGS', jac=gradient,
                       options={'gtol': HYPERPARAMETER_GTOL, 'maxiter': HYPERPARAMETER_MAXITER})
    finite = (np.all(np.isfinite(optimum.x)) and np.isfinite(optimum.fun)
              and np.all(np.isfinite(optimum.jac)))
    gradient_norm = float(np.linalg.norm(optimum.jac, ord=np.inf)) if finite else float('inf')
    if not finite or gradient_norm > HYPERPARAMETER_GRADIENT_LIMIT:
        raise RuntimeError(f'Hyperparameter fit did not converge: {optimum.message}')
    return optimum, objective, initial_gradient, current_warm_start


def posterior(network, outcomes, rng, *, importance_draws=100, draws=2000):
    optimum, objective, _, current_warm_start = fit_hyperparameters(network, outcomes)
    dimensions = len(PRIOR_LOCATION)
    center = optimum.x
    offsets = np.eye(dimensions) * 0.1
    center_value = objective(center)
    plus = [objective(center + offset) for offset in offsets]
    minus = [objective(center - offset) for offset in offsets]
    curvature = np.diag((np.add(plus, minus) - 2 * center_value) / 0.1**2)
    for index in range(dimensions):
        for other in range(index):
            both = objective(center + offsets[index] + offsets[other])
            derivative = (both - plus[index] - plus[other] + center_value) / 0.1**2
            curvature[index, other] = curvature[other, index] = derivative
    eigenvalues, vectors = np.linalg.eigh(curvature)
    proposal = vectors / np.sqrt(np.maximum(eigenvalues, 0.3))
    df = 6
    noise = rng.standard_normal((importance_draws, dimensions))
    noise /= np.sqrt(rng.chisquare(df, importance_draws) / df)[:, None]
    locations = center + noise @ proposal.T
    log_weights = np.array([-objective(coordinates) for coordinates in locations])
    log_weights += (df + dimensions) / 2 * np.log1p((noise**2).sum(axis=1) / df)
    weights = softmax(log_weights)
    # Stratified resampling limits duplicate hyperparameter draws without changing their weights.
    order = np.argsort(locations[:, 0])
    points = (np.arange(draws) + rng.random(draws)) / draws
    cumulative = np.cumsum(weights[order])
    cumulative[-1] = 1
    assignment = order[np.searchsorted(cumulative, points, side='right')]
    samples = np.empty((draws, len(network.index)))
    for index, count in zip(*np.unique(assignment, return_counts=True), strict=True):
        fit = conditional_fit(network, outcomes, locations[index], current_warm_start())
        accepted = []
        remaining = count
        for _ in range(15):
            noise = rng.standard_normal((len(fit.mode), remaining))
            draws_at_node = fit.mode + solve_triangular(fit.factor.T, noise, lower=False, check_finite=False).T
            positive = draws_at_node[(draws_at_node[:, network.thresholds] > 0).all(axis=1)]
            accepted.append(positive)
            remaining -= len(positive)
            if not remaining:
                break
        if remaining:
            raise RuntimeError('The conditional approximation put too much mass on nonpositive thresholds')
        samples[assignment == index] = np.concatenate(accepted)
    permute = rng.permutation(draws)
    return samples[permute], locations[assignment[permute]], float(1 / (weights @ weights))
