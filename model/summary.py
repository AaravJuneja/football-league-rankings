"""Convert season-level club draws into whole-roster comparisons."""

from dataclasses import dataclass

import numpy as np
from scipy.special import expit


@dataclass(frozen=True, slots=True)
class LeagueSummary:
    clubs: np.ndarray
    whole: np.ndarray
    top: np.ndarray
    middle: np.ndarray
    bottom: np.ndarray
    median: np.ndarray


def whole_rosters(rosters, home_advantage, draw_threshold):
    """Summarize league -> (draws, clubs) arrays under one fixed opponent pool.

    Each input column is the same club across draws. Opponents are equally
    weighted within each league and all leagues have the same total weight.
    Each club's own-league share is distributed across its other clubs.
    """
    if not rosters:
        raise ValueError('The opponent pool is empty')
    ratings = [np.asarray(values, dtype=float) for values in rosters.values()]
    if any(values.ndim != 2 or values.shape[1] < 3 for values in ratings):
        raise ValueError('Each roster must provide a two-dimensional array with at least three clubs')
    draws = ratings[0].shape[0]
    if not draws or any(values.shape[0] != draws for values in ratings):
        raise ValueError('Every roster must contain the same nonempty set of draws')

    strength = np.concatenate(ratings, axis=1)
    home = np.broadcast_to(home_advantage, (draws,))
    threshold = np.broadcast_to(draw_threshold, (draws,))
    if not all(np.isfinite(values).all() for values in (strength, home, threshold)) or np.any(threshold <= 0):
        raise ValueError('Draws must be finite and draw thresholds must be positive')

    sizes = np.array([values.shape[1] for values in ratings])
    league_count = len(sizes)
    ends = np.cumsum(sizes)
    groups = [slice(end - size, end) for size, end in zip(sizes, ends, strict=True)]
    weights = np.tile(np.repeat(1 / (league_count * sizes), sizes), (strength.shape[1], 1))
    for group, size in zip(groups, sizes, strict=True):
        weights[group, group] = 1 / (league_count * (size - 1))
    np.fill_diagonal(weights, 0)

    figures = np.empty_like(strength)
    for start in range(0, draws, 32):
        batch = slice(start, start + 32)
        gap = strength[batch, :, None] - strength[batch, None, :]
        advantage = home[batch, None, None]
        cutoff = threshold[batch, None, None]
        home_gap = gap + advantage
        away_gap = gap - advantage
        # Points share is P(win) + P(draw) / 2. Average over both venues.
        home_share = 0.5 * (1 + expit(home_gap - cutoff) - expit(-home_gap - cutoff))
        away_share = 0.5 * (1 + expit(away_gap - cutoff) - expit(-away_gap - cutoff))
        figures[batch] = np.einsum('dij,ij->di', 0.5 * (home_share + away_share), weights)

    result = {}
    for name, group, size in zip(rosters, groups, sizes, strict=True):
        clubs = figures[:, group].copy()
        ordered = np.sort(clubs, axis=1)
        third = size // 3
        result[name] = LeagueSummary(
            clubs=clubs,
            whole=clubs.mean(axis=1),
            top=ordered[:, -third:].mean(axis=1),
            middle=ordered[:, third:-third].mean(axis=1),
            bottom=ordered[:, :third].mean(axis=1),
            median=np.median(ordered, axis=1),
        )
    return result
