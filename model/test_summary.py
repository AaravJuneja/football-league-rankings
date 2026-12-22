import unittest

import numpy as np
from scipy.special import expit

from model.summary import whole_rosters


class WholeRosterTests(unittest.TestCase):
    def test_unequal_rosters_keep_equal_league_weights(self):
        rosters = {'large': [[0.8] * 24], 'medium': [[0] * 20], 'small': [[-0.5] * 18]}
        home, threshold = 0.35, 0.55
        result = whole_rosters(rosters, home, threshold)

        def expected_share(gap):
            shares = []
            for advantage in (home, -home):
                win = expit(gap + advantage - threshold)
                loss = expit(-gap - advantage - threshold)
                shares.append(win + (1 - win - loss) / 2)
            return sum(shares) / 2

        for league, rating in zip(rosters, (0.8, 0, -0.5), strict=True):
            expected = sum(expected_share(rating - opponent) for opponent in (0.8, 0, -0.5)) / 3
            np.testing.assert_allclose(result[league].clubs, expected)
            np.testing.assert_allclose(result[league].whole, expected)

    def test_thirds_reorder_each_draw_and_put_remainder_in_middle(self):
        rosters = {'one': [[5, 1, 3, 2, 4], [3, 4, 2, 5, 1]]}
        summary = whole_rosters(rosters, [0.1, 0.5], [0.5, 0.8])['one']
        ordered = np.sort(summary.clubs, axis=1)
        np.testing.assert_allclose(summary.bottom, ordered[:, 0])
        np.testing.assert_allclose(summary.middle, ordered[:, 1:4].mean(axis=1))
        np.testing.assert_allclose(summary.top, ordered[:, -1])
        np.testing.assert_allclose(summary.median, ordered[:, 2])
        np.testing.assert_allclose(summary.whole, 0.5)

    def test_equal_strengths_share_points_equally_at_both_venues(self):
        result = whole_rosters({'A': np.zeros((35, 3)), 'B': np.zeros((35, 4))}, 0.6, 0.4)
        for summary in result.values():
            np.testing.assert_allclose(summary.clubs, 0.5)
