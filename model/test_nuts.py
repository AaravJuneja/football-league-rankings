from datetime import date
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.optimize import approx_fprime
from scipy.sparse.linalg import spsolve_triangular

from model.inputs import HISTORY_MANIFEST, Fixture
from model.nuts import JointPosterior, NUTSFitError
from model.rank_ess_reference import binomial_upper_bound
from model.simulate import (
    ENGINE, PINNED_SOFTWARE, POOL_START_METHOD, SEED, SOLVER, TARGET_MANIFEST, WORLDS,
    formal_s0_gate_error, create_worker_pool, formal_software_error, initialize, main as simulate_main,
    rank_chain_diagnostics, review, simulate_world, smoke_solver_metadata, source_metadata,
)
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

    def test_formal_s2_requires_a_passing_s0_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 's2-output'
            stderr = StringIO()
            with patch.object(sys, 'argv', ['simulate', 'S2', str(output)]):
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    simulate_main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn('formal S2/S3 requires --s0-run', stderr.getvalue())
            self.assertFalse(output.exists())

    def test_s2_gate_requires_complete_registered_formal_s0_records(self):
        with tempfile.TemporaryDirectory() as directory:
            run_directory = Path(directory)
            divisions = tuple(f'Division {index}' for index in range(9))
            run = {
                'scenario': 'S0', 'engine': ENGINE, 'seed': SEED,
                'solver': json.loads(json.dumps(SOLVER)),
                'development': False, 'smoke': False, 'world_count': WORLDS,
                'history_manifest': HISTORY_MANIFEST,
                'registered_target_manifest': TARGET_MANIFEST,
                'source': {'commit': 'a1b2c3d4' * 5, 'working_tree_clean': True},
                'software': {'python': '3.13.11', **PINNED_SOFTWARE},
                'workers': 1, 'process_start_method': POOL_START_METHOD,
                'divisions': list(divisions), 'fixtures': 19370,
            }
            rows = []
            completed_world = 0
            for world in range(WORLDS):
                if world >= WORLDS - 3:
                    rows.append({'world': world, 'error': 'registered fit failure'})
                    continue
                coverage = world >= 27
                rank = (completed_world + 0.5) / (WORLDS - 3)
                completed_world += 1
                rows.append({
                    'world': world, 'coverage': [coverage] * len(divisions),
                    'pair_coverage': [True] * 36, 'elo_pair_coverage': [True] * 36,
                    'elo_pair_median_half_width': 3.0, 'claims': 0, 'false_claims': 0,
                    'divergences': 0, 'max_tree_depth_hits': 0,
                    'max_rank_normalized_rhat': 1.0, 'min_bulk_ess': 700.0,
                    'min_tail_ess': 700.0, 'rank_subset_ess': [800.0] * 6,
                    'energy_bfmi': [0.8] * 4, 'backend': 'gpu', 'devices': ['cuda:0'],
                    'warmup_per_chain': 1500, 'draws_per_chain': 3000, 'keep_every': 6,
                    'completed_chains': 4, 'failed_chain': None, 'max_tree_depth_hits_by_chain': [0] * 4,
                    'mean_accept_prob': 0.9,
                    'ranks': [rank] * 6,
                })
            run_path = run_directory / 'run.json'
            rows_path = run_directory / 'worlds.jsonl'
            summary_path = run_directory / 'summary.json'
            run_path.write_text(json.dumps(run), encoding='utf-8')
            rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
            summary = review(rows, divisions, 'S0')
            self.assertTrue(summary['passed'])
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIsNone(formal_s0_gate_error(run_directory, divisions))

            coverage_with_failures = review(rows, divisions, 'S0')['coverage']
            rows[-1]['coverage'] = [True] * len(divisions)
            self.assertEqual(review(rows, divisions, 'S0')['coverage'], coverage_with_failures)
            rows[-1].pop('coverage')

            invalid_values = (
                ('coverage', [1] * len(divisions)),
                ('false_claims', -1),
                ('ranks', [1.1] * 6),
                ('max_rank_normalized_rhat', float('-inf')),
                ('min_bulk_ess', float('inf')),
                ('min_tail_ess', float('inf')),
                ('rank_subset_ess', [float('inf')] * 6),
                ('energy_bfmi', []),
                ('max_tree_depth_hits_by_chain', [0] * 3),
                ('max_tree_depth_hits_by_chain', [3001, 0, 0, 0]),
            )
            for key, invalid in invalid_values:
                original = rows[0][key]
                rows[0][key] = invalid
                rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
                self.assertIn('registered NUTS row requirements', formal_s0_gate_error(run_directory, divisions), key)
                rows[0][key] = original
            rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

            summary['false_claim_rate'] = False
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('gate inputs', formal_s0_gate_error(run_directory, divisions))
            summary = review(rows, divisions, 'S0')
            summary['worlds'] = float(WORLDS)
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('failure count', formal_s0_gate_error(run_directory, divisions))
            summary = review(rows, divisions, 'S0')
            summary_path.write_text(json.dumps(summary), encoding='utf-8')

            run['solver']['chains'] = 4.0
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions))
            run['solver'] = SOLVER

            run.pop('process_start_method')
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions))
            run['process_start_method'] = POOL_START_METHOD

            run.pop('solver')
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions))

            run['solver'] = SOLVER
            run_path.write_text(json.dumps(run), encoding='utf-8')
            rows_path.write_text(
                ''.join(json.dumps({'world': world}) + '\n' for world in range(WORLDS)), encoding='utf-8',
            )
            summary['failures'] = 0
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('registered NUTS row requirements', formal_s0_gate_error(run_directory, divisions))

            rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
            summary['failures'] = 2
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('failure count', formal_s0_gate_error(run_directory, divisions))

            summary['failures'] = 3
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            run = json.loads(run_path.read_text(encoding='utf-8'))
            run['source']['working_tree_clean'] = False
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions))

    def test_source_metadata_records_revision_and_clean_state(self):
        commit = 'a1b2c3d4' * 5
        with patch('model.simulate.subprocess.run', side_effect=(
                SimpleNamespace(stdout=f'{commit}\n'), SimpleNamespace(stdout=''))) as git:
            self.assertEqual(source_metadata(), {'commit': commit, 'working_tree_clean': True})
        self.assertTrue(all(call.kwargs['cwd'] == Path(__file__).resolve().parents[1]
                            for call in git.call_args_list))

    def test_formal_run_rejects_dirty_source_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'formal-s0-output'
            stderr = StringIO()
            with patch.object(sys, 'argv', ['simulate', 'S0', str(output)]), \
                    patch('model.simulate.source_metadata', return_value={
                        'commit': 'a1b2c3d4' * 5, 'working_tree_clean': False,
                    }), patch('model.simulate.build_network') as build_network:
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    simulate_main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn('clean source tree', stderr.getvalue())
            self.assertFalse(output.exists())
            build_network.assert_not_called()

    def test_formal_run_rejects_unpinned_software_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'formal-s0-output'
            software = {'python': '3.13.18', **PINNED_SOFTWARE, 'jax': '0.12.1'}
            stderr = StringIO()
            with patch.object(sys, 'argv', ['simulate', 'S0', str(output)]), \
                    patch('model.simulate.source_metadata', return_value={
                        'commit': 'a1b2c3d4' * 5, 'working_tree_clean': True,
                    }), patch('model.simulate.software_metadata', return_value=software), \
                    patch('model.simulate.build_network') as build_network:
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    simulate_main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn('pinned NUTS environment', stderr.getvalue())
            self.assertFalse(output.exists())
            build_network.assert_not_called()

    def test_formal_s0_rejects_nonregistered_worker_count_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'formal-s0-output'
            stderr = StringIO()
            with patch.object(sys, 'argv', ['simulate', 'S0', str(output), '--workers', '2']), \
                    patch('model.simulate.source_metadata') as source, \
                    patch('model.simulate.build_network') as build_network:
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    simulate_main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn('formal S0 requires --workers 1', stderr.getvalue())
            self.assertFalse(output.exists())
            source.assert_not_called()
            build_network.assert_not_called()

    def test_worker_pool_uses_spawn_context(self):
        context = object()
        with patch('model.simulate.get_context', return_value=context) as get_context, \
                patch('model.simulate.ProcessPoolExecutor') as process_pool:
            create_worker_pool(1)
        get_context.assert_called_once_with(POOL_START_METHOD)
        process_pool.assert_called_once_with(
            max_workers=1, mp_context=context, initializer=initialize,
        )

    def test_spawn_worker_runs_after_parent_jax_backend_initialization(self):
        import jax

        self.assertEqual(jax.default_backend(), 'gpu')
        with create_worker_pool(1, initializer=int) as pool:
            self.assertEqual(list(pool.map(abs, (-3, 4))), [3, 4])

    def test_formal_software_metadata_requires_every_registered_pin(self):
        self.assertIsNone(formal_software_error({'python': '3.13.18', **PINNED_SOFTWARE}))
        self.assertIn(
            'jax-cuda12-plugin',
            formal_software_error({'python': '3.13.18', **(PINNED_SOFTWARE | {'jax-cuda12-plugin': '0.12.1'})}),
        )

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
        self.assertEqual(report['nuts_diagnostics'], {'scope': 'successful_worlds_only', 'worlds': 0})
        self.assertEqual(failed['world'], 7)
        self.assertEqual(failed['nuts_diagnostics']['max_tree_depth_hits_by_chain'], [1, 0, 2, 0])
        self.assertEqual(failed['nuts_diagnostics']['energy_bfmi'], [0.8, 0.9, None, 0.7])

    def test_post_sampling_failures_keep_sampler_diagnostics(self):
        sample = SimpleNamespace(
            chain_states=np.zeros((4, 1, 1)),
            chain_coordinates=np.zeros((4, 1, 5)),
            diagnostics={'divergences': 0, 'completed_chains': 4, 'failed_chain': None},
        )
        posterior = SimpleNamespace(sample=lambda *args, **kwargs: sample)
        network = SimpleNamespace(index=[None])
        with patch('model.simulate.simulate_truth', return_value=(None, None, None)), \
                patch('model.simulate.JOINT_POSTERIOR', posterior), \
                patch('model.simulate.NETWORK', network), \
                patch('model.simulate.league_figures', side_effect=RuntimeError('decode failed')):
            result = simulate_world(('S2', 0, True, 2026122233))
        self.assertEqual(result['error'], 'decode failed')
        self.assertEqual(result['divergences'], 0)
        self.assertEqual(result['completed_chains'], 4)

    def test_rank_failure_keeps_already_computed_mcmc_diagnostics(self):
        sample = SimpleNamespace(
            chain_states=np.zeros((4, 64, 1)),
            chain_coordinates=np.zeros((4, 64, 5)),
            diagnostics={
                'divergences': 0, 'completed_chains': 4, 'failed_chain': None,
                'max_tree_depth_hits': 0, 'max_tree_depth_hits_by_chain': [0] * 4,
                'energy_bfmi': [0.8] * 4, 'mean_accept_prob': 0.9,
                'backend': 'gpu', 'devices': ['cuda:0'],
            },
        )
        posterior = SimpleNamespace(
            sample=lambda *args, **kwargs: sample,
            log_likelihoods=lambda states, outcomes: np.zeros(len(states)),
        )
        network = SimpleNamespace(index=[None], divisions=['A', 'B'])

        def figures(_network, states):
            count = len(states)
            return np.tile([0.2, 0.8], (count, 1)), np.tile([0.0, 1.0], (count, 1))

        with patch('model.simulate.simulate_truth', return_value=(np.zeros(5), np.zeros(1), np.zeros(1))), \
                patch('model.simulate.JOINT_POSTERIOR', posterior), \
                patch('model.simulate.NETWORK', network), \
                patch('model.simulate.league_figures', side_effect=figures), \
                patch('model.simulate.rank_chain_diagnostics', return_value=(
                    np.ones(12), np.full(12, 500.0), np.full(12, 500.0),
                )), \
                patch('numpyro.diagnostics.effective_sample_size', return_value=np.full(6, 700.0)), \
                patch('model.simulate.calibration_ranks', side_effect=ValueError('rank calculation failed')):
            result = simulate_world(('S0', 0, True, 2026122233))
        self.assertEqual(result['error'], 'rank calculation failed')
        self.assertEqual(result['divergences'], 0)
        self.assertEqual(result['max_rank_normalized_rhat'], 1.0)
        self.assertEqual(result['min_bulk_ess'], 500.0)
        self.assertEqual(result['min_tail_ess'], 500.0)
        self.assertEqual(result['rank_subset_ess'], [700.0] * 6)

    def test_rank_subset_ess_failure_keeps_rhat_and_ess(self):
        sample = SimpleNamespace(
            chain_states=np.zeros((4, 64, 1)),
            chain_coordinates=np.zeros((4, 64, 5)),
            diagnostics={
                'divergences': 0, 'completed_chains': 4, 'failed_chain': None,
                'max_tree_depth_hits': 0, 'max_tree_depth_hits_by_chain': [0] * 4,
                'energy_bfmi': [0.8] * 4, 'mean_accept_prob': 0.9,
                'backend': 'gpu', 'devices': ['cuda:0'],
            },
        )
        posterior = SimpleNamespace(
            sample=lambda *args, **kwargs: sample,
            log_likelihoods=lambda states, outcomes: np.zeros(len(states)),
        )
        network = SimpleNamespace(index=[None], divisions=['A', 'B'])

        def figures(_network, states):
            count = len(states)
            return np.tile([0.2, 0.8], (count, 1)), np.tile([0.0, 1.0], (count, 1))

        with patch('model.simulate.simulate_truth', return_value=(np.zeros(5), np.zeros(1), np.zeros(1))), \
                patch('model.simulate.JOINT_POSTERIOR', posterior), \
                patch('model.simulate.NETWORK', network), \
                patch('model.simulate.league_figures', side_effect=figures), \
                patch('model.simulate.rank_chain_diagnostics', return_value=(
                    np.ones(12), np.full(12, 500.0), np.full(12, 500.0),
                )), \
                patch('numpyro.diagnostics.effective_sample_size', side_effect=ValueError('rank ESS failed')):
            result = simulate_world(('S0', 0, True, 2026122233))
        self.assertEqual(result['error'], 'rank ESS failed')
        self.assertEqual(result['divergences'], 0)
        self.assertEqual(result['max_rank_normalized_rhat'], 1.0)
        self.assertEqual(result['min_bulk_ess'], 500.0)
        self.assertEqual(result['min_tail_ess'], 500.0)
        self.assertNotIn('rank_subset_ess', result)

    def test_failed_nuts_chain_records_completed_count_and_index(self):
        posterior = object.__new__(JointPosterior)
        posterior.jax = SimpleNamespace(
            default_backend=lambda: 'cpu', devices=lambda: [],
            random=SimpleNamespace(PRNGKey=lambda seed: seed),
        )
        posterior.jnp = SimpleNamespace(asarray=np.asarray, int32=np.int32)
        posterior.state_count = 1
        posterior.threshold_indices = np.array([], dtype=int)

        class FailingMCMC:
            def __init__(self, *args, **kwargs):
                pass

            def run(self, *args, **kwargs):
                raise RuntimeError('chain failed')

        with patch('numpyro.infer.MCMC', FailingMCMC), patch('numpyro.infer.NUTS', return_value=object()):
            with self.assertRaises(NUTSFitError) as error:
                posterior.sample(np.array([0]), np.random.SeedSequence(12).spawn(4), smoke=True)
        self.assertEqual(error.exception.diagnostics['completed_chains'], 0)
        self.assertEqual(error.exception.diagnostics['failed_chain'], 0)

    def test_sample_extraction_failure_keeps_completed_nuts_fields(self):
        posterior = object.__new__(JointPosterior)
        posterior.jax = SimpleNamespace(
            default_backend=lambda: 'cpu', devices=lambda: [],
            random=SimpleNamespace(PRNGKey=lambda seed: seed),
        )
        posterior.jnp = SimpleNamespace(asarray=np.asarray, int32=np.int32)
        posterior.state_count = 1
        posterior.threshold_indices = np.array([], dtype=int)

        class BrokenExtractionMCMC:
            def __init__(self, *args, **kwargs):
                pass

            def run(self, *args, **kwargs):
                return None

            def get_extra_fields(self):
                return {
                    'diverging': np.zeros(64, dtype=bool),
                    'num_steps': np.full(64, 4095),
                    'accept_prob': np.ones(64),
                    'energy': np.arange(64, dtype=float),
                }

            def get_samples(self):
                raise RuntimeError('sample extraction failed')

        with patch('numpyro.infer.MCMC', BrokenExtractionMCMC), \
                patch('numpyro.infer.NUTS', return_value=object()):
            with self.assertRaises(NUTSFitError) as error:
                posterior.sample(np.array([0]), np.random.SeedSequence(13).spawn(4), smoke=True)
        diagnostics = error.exception.diagnostics
        self.assertEqual(diagnostics['completed_chains'], 0)
        self.assertEqual(diagnostics['failed_chain'], 0)
        self.assertEqual(diagnostics['max_tree_depth_hits'], 64)
        self.assertEqual(diagnostics['divergences'], 0)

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
