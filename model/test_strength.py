from datetime import date
import unittest

import numpy as np
from scipy.optimize import approx_fprime

from model.inputs import Fixture
from model.strength import Network, centered_gradient, derivatives, log_probability, posterior


class ModelTests(unittest.TestCase):
    def test_centered_gradient_uses_fixed_symmetric_offsets(self):
        point = np.array([0.4, -0.2, 0.3])
        step = 0.025
        calls = []

        def objective(candidate):
            calls.append(candidate.copy())
            return np.sin(candidate[0]) + candidate[1] ** 3 + np.exp(candidate[2])

        gradient = centered_gradient(objective, point, step)
        expected_calls = []
        for index in range(len(point)):
            offset = np.zeros_like(point)
            offset[index] = step
            expected_calls.extend((point + offset, point - offset))
        self.assertEqual(len(calls), len(expected_calls))
        for actual, expected in zip(calls, expected_calls, strict=True):
            np.testing.assert_array_equal(actual, expected)
        np.testing.assert_allclose(gradient, [np.cos(point[0]), 3 * point[1] ** 2, np.exp(point[2])], atol=1e-3)

    def test_promotion_prior_references_destination_in_both_seasons(self):
        membership = {(2020, 'ENG:a'): 'Championship', (2021, 'ENG:a'): 'Premier League'}
        network = Network((), membership, 2021)
        matrix, _, scale = network.prior(np.zeros(5))
        labels = network.index
        transition = matrix.toarray()[labels['club', 2021, 'ENG:a']]
        self.assertAlmostEqual(transition[labels['club', 2020, 'ENG:a']], -0.8)
        self.assertAlmostEqual(transition[labels['division', 2020, 'Premier League']], 0.8)
        self.assertAlmostEqual(transition[labels['division', 2020, 'Championship']], 0)
        self.assertAlmostEqual(transition[labels['division', 2021, 'Premier League']], -1)
        self.assertAlmostEqual(scale[labels['club', 2021, 'ENG:a']], 0.3)

    def test_posterior_runs_with_centered_hyperparameter_fit(self):
        fixtures = (Fixture(2020, date(2020, 8, 1), 'League', '', 'ENG:a', 'ENG:b',
                            'League', 'League', 'nominal', 'main'),)
        network = Network(fixtures, {(2020, 'ENG:a'): 'League', (2020, 'ENG:b'): 'League'}, 2020)
        states, coordinates, ess = posterior(network, np.array([0]), np.random.default_rng(42),
                                              importance_draws=4, draws=8)
        self.assertEqual(states.shape, (8, len(network.index)))
        self.assertEqual(coordinates.shape, (8, 5))
        self.assertTrue(np.isfinite(ess))

    def test_neutral_european_fixture_includes_both_clubs_and_no_home_shift(self):
        fixture = Fixture(2020, date(2020, 9, 2), 'Champions League', 'Group A', 'ENG:a', 'POR:b',
                          'Premier League', '', 'relocated neutral', 'main')
        network = Network((fixture,), {(2020, 'ENG:a'): 'Premier League'}, 2020)
        indices = network.index
        coefficients = network.design.toarray()[0]
        self.assertEqual(coefficients[indices['europe', 'ENG:a']], 1)
        self.assertEqual(coefficients[indices['europe', 'POR:b']], -1)
        self.assertEqual(coefficients[indices['home', 'UEFA']], 0)
        self.assertEqual(coefficients[indices['closed_doors',]], 0)

    def test_likelihood_derivatives_match_finite_differences(self):
        for outcome in range(3):
            for gap, threshold in ((0.15, 0.08), (-1.2, 0.9), (4.2, 1.5)):
                point = [gap, threshold]
                de, dt, ee, et, tt = derivatives(gap, threshold, outcome)
                numerical_gradient = approx_fprime(point, lambda p: log_probability(*p, outcome), epsilon=1e-8)
                numerical_hessian = approx_fprime(point, lambda p: np.asarray(derivatives(*p, outcome)[:2]), epsilon=1e-8)
                np.testing.assert_allclose(numerical_gradient, [de, dt], rtol=1e-6, atol=1e-7)
                np.testing.assert_allclose(numerical_hessian, -np.array([[ee, et], [et, tt]]), rtol=1e-5, atol=1e-7)
