from datetime import date
from contextlib import redirect_stderr
from io import StringIO
import sys
import unittest
from unittest.mock import patch

import numpy as np
from scipy.optimize import approx_fprime
from scipy.sparse.linalg import spsolve_triangular

from model.inputs import Fixture
from model.nuts import JointPosterior
from model.rank_ess_reference import binomial_upper_bound
from model.simulate import main as simulate_main, rank_chain_diagnostics, review, smoke_solver_metadata
from model.strength import Network, log_probability


def small_network():
    fixtures = (
        Fixture(2020, date(2020, 8, 1), 'League', '', 'ENG:a', 'ENG:b', 'Division A', 'Division A', 'nominal', 'main'),
        Fixture(2020, date(2020, 8, 2), 'Champions League', '', 'ENG:a', 'FRA:x', 'Division A', '', 'nominal', 'main'),
        Fixture(2021, date(2021, 8, 1), 'Champions League', '', 'ENG:a', 'FRA:x', 'Division B', '', 'nominal', 'main'),
        Fixture(2022, date(2022, 8, 1), 'League', '', 'ENG:b', 'FRA:x', 'Division B', '', 'nominal', 'main'),
    )
    membership = {
        (2020, 'ENG:a'): 'Division A',
        (2020, 'ENG:b'): 'Division A',
        (2021, 'ENG:a'): 'Division B',
        (2021, 'ENG:b'): 'Division B',
        (2022, 'ENG:a'): 'Division B',
        (2022, 'ENG:b'): 'Division B',
    }
    return Network(fixtures, membership, 2022)


class JointPosteriorTests(unittest.TestCase):
    def test_noncentered_state_matches_registered_sparse_prior(self):
        network = small_network()
        posterior = JointPosterior(network)
        coordinates = np.array([0.2, -0.3, 0.5, -0.1, 0.4])
        rng = np.random.default_rng(81)
        innovations = rng.normal(size=len(network.index))
        innovations[network.thresholds] = np.log([0.62, 0.71])
        state = posterior.decode(coordinates, innovations)
        matrix, mean, scale = network.prior(coordinates)
        prior_residual = mean + scale * innovations
        prior_residual[network.thresholds] = np.exp(innovations[network.thresholds])
        reference = spsolve_triangular(matrix, prior_residual, lower=True, unit_diagonal=True)
        np.testing.assert_allclose(state, reference, atol=1e-11)
        residual = matrix @ state - mean
        nonthreshold = np.ones(len(network.index), dtype=bool)
        nonthreshold[network.thresholds] = False
        np.testing.assert_allclose(residual[nonthreshold], scale[nonthreshold] * innovations[nonthreshold], atol=1e-11)
        np.testing.assert_allclose(state[network.thresholds], np.exp(innovations[network.thresholds]), atol=1e-12)

    def test_joint_log_density_matches_model_likelihood_and_registered_priors(self):
        network = small_network()
        posterior = JointPosterior(network)
        coordinates = np.array([-0.2, 0.1, 0.3, -0.4, 0.15])
        rng = np.random.default_rng(82)
        innovations = rng.normal(0, 0.15, size=len(network.index))
        innovations[network.thresholds] = np.log([0.58, 0.66])
        state = posterior.decode(coordinates, innovations)
        outcomes = np.array([0, 2, 1, 0])
        gaps = network.design @ state
        thresholds = state[network.threshold_index]
        likelihood = log_probability(gaps, thresholds, outcomes).sum()
        np.testing.assert_allclose(
            posterior.log_likelihoods(state[None, :], outcomes),
            np.array([likelihood]),
            rtol=1e-12,
            atol=1e-12,
        )
        nonthreshold = np.ones(len(network.index), dtype=bool)
        nonthreshold[network.thresholds] = False
        threshold_values = np.exp(innovations[network.thresholds])
        expected = (
            likelihood
            - 0.5 * coordinates @ coordinates
            - 0.5 * innovations[nonthreshold] @ innovations[nonthreshold]
            - 0.5 * np.sum(((threshold_values - 0.55) / 0.15) ** 2)
            + innovations[network.thresholds].sum()
        )
        position = np.concatenate((coordinates, innovations))
        model_density = float(posterior.model_log_density(coordinates, innovations, outcomes))
        normalizing_constant = -0.5 * (5 + len(network.index)) * np.log(2 * np.pi)
        self.assertAlmostEqual(model_density, expected + normalizing_constant, places=9)

    def test_exact_joint_gradient_matches_centered_difference(self):
        network = small_network()
        posterior = JointPosterior(network)
        outcomes = np.array([1, 0, 2, 1], dtype=np.int32)
        rng = np.random.default_rng(83)
        positions = []
        for scale in (0.0, 0.2):
            coordinates = rng.normal(0, scale, size=5)
            innovations = rng.normal(0, scale, size=len(network.index))
            innovations[network.thresholds] = np.log(0.55) + rng.normal(0, scale, size=len(network.thresholds))
            positions.append(np.concatenate((coordinates, innovations)))

        def actual_model_density(value):
            return posterior.model_log_density(value[:5], value[5:], outcomes)

        for point in positions:
            automatic_gradient = np.asarray(posterior.jax.grad(actual_model_density)(posterior.jnp.asarray(point)))
            step = 1e-5
            numeric_gradient = np.empty_like(point)
            for index in range(len(point)):
                offset = np.zeros_like(point)
                offset[index] = step
                numeric_gradient[index] = (
                    float(actual_model_density(point + offset)) - float(actual_model_density(point - offset))
                ) / (2 * step)
            np.testing.assert_allclose(automatic_gradient, numeric_gradient, atol=2e-5, rtol=2e-5)

    def test_rank_diagnostics_handle_ties_and_flag_chain_drift(self):
        rng = np.random.default_rng(84)
        tied_values = np.concatenate((np.zeros(922), np.ones(51), np.full(51, 2.0)))
        rng.shuffle(tied_values)
        tied = tied_values.reshape(4, 256, 1)
        tied = np.column_stack((tied.reshape(-1, 1), rng.normal(size=(1024, 1)))).reshape(4, 256, 2)
        rhat, bulk_ess, tail_ess = rank_chain_diagnostics(tied)
        self.assertTrue(np.isfinite(rhat).all())
        self.assertTrue(np.isfinite(bulk_ess).all())
        self.assertTrue(np.isfinite(tail_ess).all())
        from numpyro.diagnostics import effective_sample_size
        values = tied[:, :, 0]
        low, high = np.quantile(values, (0.05, 0.95))
        split_low = np.concatenate((values[:, :128], values[:, 128:]), axis=0) <= low
        split_high = np.concatenate((values[:, :128], values[:, 128:]), axis=0) <= high
        expected_tail_ess = min(
            float(effective_sample_size(split_low[:, :, None])[0]),
            float(effective_sample_size(split_high[:, :, None])[0]),
        )
        self.assertAlmostEqual(float(tail_ess[0]), expected_tail_ess)

        drifted = rng.normal(size=(4, 256, 1))
        drifted[3] += 2.0
        drift_rhat, _, _ = rank_chain_diagnostics(drifted)
        self.assertGreater(float(drift_rhat[0]), 1.01)

    def test_rank_diagnostics_reject_nonfinite_samples(self):
        values = np.ones((4, 32, 2))
        values[0, 0, 1] = np.inf
        with self.assertRaises(ValueError):
            rank_chain_diagnostics(values)

    def test_rank_diagnostics_reject_undefined_upper_tail_ess(self):
        values = np.tile(np.arange(4, dtype=float), 256).reshape(4, 256, 1)
        _, _, tail_ess = rank_chain_diagnostics(values)
        self.assertTrue(np.isnan(tail_ess[0]))

    def test_development_screen_rejects_non_s0_scenarios(self):
        stderr = StringIO()
        with patch.object(sys, 'argv', ['simulate', 'S2', 'unused-output', '--development']):
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                simulate_main()
        self.assertEqual(error.exception.code, 2)
        self.assertIn('--development is reserved for the registered S0 synthetic screen', stderr.getvalue())

    def test_review_preserves_failed_world_sampler_diagnostics(self):
        report = review([{
            'world': 7,
            'error': 'NUTS chain diagnostic gate failed',
            'divergences': 0,
            'max_tree_depth_hits_by_chain': [1, 0, 2, 0],
            'energy_bfmi': [0.8, 0.9, None, 0.7],
            'rank_subset_ess': [850.0, 920.0],
        }], ('Division',), 'S2')
        failed = report['failed_worlds'][0]
        self.assertEqual(failed['world'], 7)
        self.assertEqual(failed['nuts_diagnostics']['max_tree_depth_hits_by_chain'], [1, 0, 2, 0])
        self.assertEqual(failed['nuts_diagnostics']['energy_bfmi'], [0.8, 0.9, None, 0.7])

    def test_smoke_metadata_matches_zero_based_draw_slices(self):
        metadata = smoke_solver_metadata()
        self.assertEqual(metadata['kept_posterior_draws'], 44)
        self.assertEqual(metadata['rank_draws'], 23)

    def test_reference_failure_bound_is_one_sided_exact_binomial(self):
        expected_zero_failure_bound = 1 - 0.05 ** (1 / 1000)
        self.assertAlmostEqual(binomial_upper_bound(0, 1000), expected_zero_failure_bound, places=12)
        self.assertEqual(binomial_upper_bound(1000, 1000), 1.0)

    def test_nuts_smoke_runs_four_independent_chains(self):
        network = small_network()
        posterior = JointPosterior(network)
        result = posterior.sample(
            np.array([0, 1, 2, 0], dtype=np.int32),
            np.random.SeedSequence(2026122234).spawn(4),
            smoke=True,
        )
        self.assertEqual(result.chain_states.shape, (4, 64, len(network.index)))
        self.assertEqual(result.chain_coordinates.shape, (4, 64, 5))
        self.assertEqual(result.diagnostics['divergences'], 0)
        self.assertTrue(np.isfinite(result.chain_states).all())


if __name__ == '__main__':
    unittest.main()
