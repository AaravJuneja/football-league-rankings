from datetime import date
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.optimize import approx_fprime
from scipy.sparse.linalg import spsolve_triangular

from model.inputs import HISTORY_MANIFEST, Fixture
from model import native
from model.sampler import DRAWS_PER_CHAIN, KEEP_EVERY, MAP_TAPER, WARMUP, JointPosterior, SamplerFitError
from model.rank_ess_reference import binomial_upper_bound
from model.simulate import (
    ENGINE, FORMAL_WORKERS, InfrastructureError, PINNED_SOFTWARE, POOL_START_METHOD, SEED, SOLVER, TARGET_MANIFEST, WORLDS,
    calibration_ranks, formal_s0_gate_error, create_worker_pool, formal_software_error, initialize, main as simulate_main,
    rank_chain_diagnostics, read_completed_rows, resume_error, review, simulate_world, smoke_solver_metadata, source_metadata,
)
from model.strength import Network, conditional_fit, log_probability
from model.summary import whole_rosters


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
                'source': {'commit': 'a1b2c3d4' * 5, 'model_tree': 'b1b2c3d4' * 5, 'working_tree_clean': True},
                'software': {'python': '3.13.11', **PINNED_SOFTWARE},
                'native': native.build_metadata(),
                'workers': FORMAL_WORKERS, 'process_start_method': POOL_START_METHOD,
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
                    'divergences': 0, 'mean_leapfrog_steps': 12.0, 'step_sizes': [0.3] * 4,
                    'max_rank_normalized_rhat': 1.0, 'min_bulk_ess': 700.0,
                    'min_tail_ess': 700.0, 'rank_subset_ess': [800.0] * 6,
                    'energy_bfmi': [0.8] * 4, 'backend': 'cpu', 'devices': ['CPU'],
                    'warmup_per_chain': WARMUP, 'draws_per_chain': DRAWS_PER_CHAIN, 'keep_every': KEEP_EVERY,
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
            self.assertIsNone(formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))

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
                ('step_sizes', [0.3] * 3),
                ('step_sizes', [0.0] * 4),
                ('step_sizes', [0.01317] * 4),
                ('step_sizes', [0.3, 0.3, 0.3, 0.29]),
                ('mean_leapfrog_steps', None),
                ('mean_leapfrog_steps', 1000.0),
            )
            for key, invalid in invalid_values:
                original = rows[0][key]
                rows[0][key] = invalid
                rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
                self.assertIn('registered sampler row requirements', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5), key)
                rows[0][key] = original
            rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

            summary['false_claim_rate'] = False
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('gate inputs', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))
            summary = review(rows, divisions, 'S0')
            summary['worlds'] = float(WORLDS)
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('failure count', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))
            summary = review(rows, divisions, 'S0')
            summary_path.write_text(json.dumps(summary), encoding='utf-8')

            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions, 'c' * 40))
            run['solver']['chains'] = 4.0
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))
            run['solver'] = SOLVER

            run.pop('process_start_method')
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))
            run['process_start_method'] = POOL_START_METHOD

            run.pop('solver')
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))

            run['solver'] = SOLVER
            run_path.write_text(json.dumps(run), encoding='utf-8')
            rows_path.write_text(
                ''.join(json.dumps({'world': world}) + '\n' for world in range(WORLDS)), encoding='utf-8',
            )
            summary['failures'] = 0
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('registered sampler row requirements', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))

            rows_path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
            summary['failures'] = 2
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            self.assertIn('failure count', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))

            summary['failures'] = 3
            summary_path.write_text(json.dumps(summary), encoding='utf-8')
            run = json.loads(run_path.read_text(encoding='utf-8'))
            run['source']['working_tree_clean'] = False
            run_path.write_text(json.dumps(run), encoding='utf-8')
            self.assertIn('registered formal S0 configuration', formal_s0_gate_error(run_directory, divisions, 'b1b2c3d4' * 5))

    def test_source_metadata_records_revision_and_clean_state(self):
        commit = 'a1b2c3d4' * 5
        with patch('model.simulate.subprocess.run', side_effect=(
                SimpleNamespace(stdout=f'{commit}\n'), SimpleNamespace(stdout=f'{commit[::-1]}\n'),
                SimpleNamespace(stdout=''))) as git:
            self.assertEqual(source_metadata(), {
                'commit': commit, 'model_tree': commit[::-1], 'working_tree_clean': True,
            })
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
            self.assertIn('pinned sampler environment', stderr.getvalue())
            self.assertFalse(output.exists())
            build_network.assert_not_called()

    def test_formal_s0_rejects_nonregistered_worker_count_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'formal-s0-output'
            stderr = StringIO()
            with patch.object(sys, 'argv', ['simulate', 'S0', str(output), '--workers', '3']), \
                    patch('model.simulate.source_metadata') as source, \
                    patch('model.simulate.build_network') as build_network:
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    simulate_main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn(f'formal runs allow at most {FORMAL_WORKERS} workers', stderr.getvalue())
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

        self.assertEqual(jax.default_backend(), 'cpu')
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
            'error': 'Chain diagnostic gate failed',
            'divergences': 0,
            'step_sizes': [0.1, 0.2, 0.3, 0.4],
            'energy_bfmi': [0.8, 0.9, None, 0.7],
            'rank_subset_ess': [850.0, 920.0],
        }], ('Division',), 'S2')
        failed = report['failed_worlds'][0]
        self.assertEqual(report['sampler_diagnostics'], {'scope': 'successful_worlds_only', 'worlds': 0})
        self.assertEqual(failed['world'], 7)
        self.assertEqual(failed['sampler_diagnostics']['step_sizes'], [0.1, 0.2, 0.3, 0.4])
        self.assertEqual(failed['sampler_diagnostics']['energy_bfmi'], [0.8, 0.9, None, 0.7])

    def test_post_sampling_failures_keep_sampler_diagnostics(self):
        sample = SimpleNamespace(
            chain_states=np.zeros((4, 1, 1)),
            chain_coordinates=np.zeros((4, 1, 5)),
            diagnostics={'divergences': 0},
        )
        posterior = SimpleNamespace(sample=lambda *args, **kwargs: sample)
        network = SimpleNamespace(index=[None])
        with patch('model.simulate.simulate_truth', return_value=(None, None, None)), \
                patch('model.simulate.JOINT_POSTERIOR', posterior), \
                patch('model.simulate.NETWORK', network), \
                patch('model.simulate.league_figures', side_effect=RuntimeError('decode failed')):
            result = simulate_world(('S2', 0, True, SEED))
        self.assertEqual(result['error'], 'decode failed')
        self.assertEqual(result['divergences'], 0)

    def test_rank_failure_keeps_already_computed_mcmc_diagnostics(self):
        sample = SimpleNamespace(
            chain_states=np.zeros((4, 64, 1)),
            chain_coordinates=np.zeros((4, 64, 5)),
            diagnostics={
                'divergences': 0,
                'energy_bfmi': [0.8] * 4, 'mean_accept_prob': 0.9,
                'backend': 'cpu', 'devices': ['CPU'],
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
            result = simulate_world(('S0', 0, True, SEED))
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
                'divergences': 0,
                'energy_bfmi': [0.8] * 4, 'mean_accept_prob': 0.9,
                'backend': 'cpu', 'devices': ['CPU'],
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
            result = simulate_world(('S0', 0, True, SEED))
        self.assertEqual(result['error'], 'rank ESS failed')
        self.assertEqual(result['divergences'], 0)
        self.assertEqual(result['max_rank_normalized_rhat'], 1.0)
        self.assertEqual(result['min_bulk_ess'], 500.0)
        self.assertEqual(result['min_tail_ess'], 500.0)
        self.assertNotIn('rank_subset_ess', result)

    def test_device_fault_stops_the_run_instead_of_recording_a_world(self):
        from jax.errors import JaxRuntimeError

        def lost_device(*args, **kwargs):
            raise JaxRuntimeError('CUDA_ERROR_UNKNOWN')

        with patch('model.simulate.simulate_truth', return_value=(None, None, None)), \
                patch('model.simulate.JOINT_POSTERIOR', SimpleNamespace(sample=lost_device)), \
                self.assertRaises(InfrastructureError):
            simulate_world(('S0', 0, True, SEED))

    def test_transport_potential_is_the_exact_target_plus_the_map_jacobian(self):
        network = small_network()
        posterior = JointPosterior(network)
        outcomes = np.array([1, 0, 2, 1], dtype=np.int32)
        transport = posterior.transport_map(posterior.world(outcomes))
        rng = np.random.default_rng(85)

        def mapped(position):
            coordinates, innovations, _ = posterior.transport(position, transport)
            return posterior.jnp.concatenate((coordinates, innovations))

        differences = []
        for _ in range(4):
            point = posterior.jnp.asarray(rng.normal(size=5 + len(network.index)))
            _, log_determinant = np.linalg.slogdet(np.asarray(posterior.jax.jacfwd(mapped)(point)))
            expected = posterior.log_joint(mapped(point), outcomes) + log_determinant
            differences.append(expected + float(posterior.transport_potential(point, transport, outcomes)))
        np.testing.assert_allclose(differences, differences[0], atol=1e-8)

    def test_resume_keeps_the_saved_prefix_and_drops_a_cut_off_line(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(b'{"world": 0}\n{"world": 1, "error": "kept"}\n{"wor')
            self.assertEqual(read_completed_rows(stream, 3), [{'world': 0}, {'world': 1, 'error': 'kept'}])
            stream.write(b'{"world": 2}\n')
            self.assertEqual([row['world'] for row in read_completed_rows(stream, 3)], [0, 1, 2])
            with self.assertRaises(ValueError):
                read_completed_rows(stream, 2)
        with tempfile.TemporaryFile() as stream:
            stream.write(b'{"world": 1}\n')
            with self.assertRaises(ValueError):
                read_completed_rows(stream, 3)

    def test_resume_requires_the_same_model_code_and_settings(self):
        run = {'seed': SEED, 'divisions': ('A', 'B'), 'source': {
            'commit': 'a' * 40, 'model_tree': 'b' * 40, 'working_tree_clean': True,
        }}
        saved = json.loads(json.dumps(run))
        self.assertIsNone(resume_error(saved, run))
        self.assertIsNone(resume_error(saved, {**run, 'source': {**run['source'], 'commit': 'c' * 40}}))
        self.assertIn('source', resume_error(saved, {**run, 'source': {**run['source'], 'model_tree': 'c' * 40}}))
        self.assertIn('seed', resume_error(saved, {**run, 'seed': SEED + 1}))
        self.assertIsNone(resume_error(saved, {**run, 'workers': 1}))
        dirty = {**run, 'source': {**run['source'], 'working_tree_clean': False}}
        self.assertIn('clean source tree', resume_error(json.loads(json.dumps(dirty)), dirty))

    def test_resume_finishes_a_complete_run_whose_summary_was_never_published(self):
        source = {'commit': 'a' * 40, 'model_tree': 'b' * 40, 'working_tree_clean': True}
        network = SimpleNamespace(divisions=('A',), fixtures=())
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'run'

            def run(*flags):
                with patch.object(sys, 'argv', ['simulate', 'S0', str(output), '--smoke', *flags]), \
                        patch('model.simulate.source_metadata', return_value=source), \
                        patch('model.simulate.build_network', return_value=network), \
                        patch('model.simulate.create_worker_pool') as pool, redirect_stdout(StringIO()):
                    pool.return_value.__enter__.return_value.map = map_worlds
                    simulate_main()

            def map_worlds(function, requests):
                self.assertEqual(len(requests), expected)
                if requests:
                    raise InfrastructureError('World 0 in sample: RESOURCE_EXHAUSTED')
                return []

            expected = 1
            with self.assertRaises(SystemExit) as stopped:
                run()
            self.assertIn('--resume', str(stopped.exception))
            self.assertIn('RESOURCE_EXHAUSTED', (output / 'faults.jsonl').read_text())
            self.assertEqual((output / 'worlds.jsonl').read_text(), '')
            (output / 'worlds.jsonl').write_text('{"world": 0, "error": "fit failure"}\n')
            (output / 'summary.json.partial').write_text('{"wor')
            expected = 0
            with self.assertRaises(SystemExit):
                run('--resume', '--workers', '1')
            self.assertEqual(json.loads((output / 'summary.json').read_text())['failures'], 1)
            with redirect_stderr(StringIO()) as stderr, self.assertRaises(SystemExit):
                run('--resume')
            self.assertIn('nothing to resume', stderr.getvalue())

    def test_running_out_of_memory_is_not_a_fit_failure(self):
        posterior = JointPosterior(small_network())
        with patch.object(posterior, 'transport_map', side_effect=MemoryError), self.assertRaises(MemoryError):
            posterior.sample(np.array([0, 1, 2, 0]), np.random.SeedSequence(3), smoke=True)
        with patch('model.simulate.simulate_truth', side_effect=MemoryError), self.assertRaises(InfrastructureError):
            simulate_world(('S0', 0, True, SEED))

    def test_compiled_target_matches_the_reference_density_and_gradient(self):
        posterior = JointPosterior(small_network())
        outcomes = np.array([1, 0, 2, 1], dtype=np.int32)
        for threads in (1, 3):
            world = native.NativePosterior(posterior.network, posterior._structure, outcomes, threads)
            transport = posterior.transport_map(world)
            world.set_map(transport, MAP_TAPER)
            position = native.aligned(5 + world.count, 4)
            position[:] = np.random.default_rng(86).normal(0, 1.5, size=position.shape)
            gradient = native.aligned(*position.shape)
            values, coordinates, states = world.trajectory(position, native.aligned(*position.shape), gradient, 0.0, 0)
            reference = posterior.jax.value_and_grad(posterior.transport_potential)
            for chain in range(4):
                value, expected = reference(posterior.jnp.asarray(position[:, chain]), transport, outcomes)
                self.assertAlmostEqual(values[chain], float(value), places=9)
                np.testing.assert_allclose(gradient[:, chain], expected, rtol=1e-9, atol=1e-9)
                h, innovations, _ = posterior.transport(position[:, chain], transport)
                np.testing.assert_allclose(coordinates[:, chain], h, atol=1e-11)
                np.testing.assert_allclose(states[:, chain], posterior.decode(h, innovations), atol=1e-11)

    def test_compiled_trajectory_is_reversible(self):
        posterior = JointPosterior(small_network())
        world = posterior.world(np.array([1, 0, 2, 1]))
        world.set_map(posterior.transport_map(world), MAP_TAPER)
        position, momentum, gradient = (native.aligned(5 + world.count, 4) for _ in range(3))
        rng = np.random.default_rng(87)
        position[:], momentum[:] = rng.normal(size=position.shape), rng.normal(size=position.shape)
        start, start_momentum = position.copy(), momentum.copy()
        world.trajectory(position, momentum, gradient, 0.0, 0)
        world.trajectory(position, momentum, gradient, 0.1, 12)
        self.assertGreater(np.abs(position - start).max(), 0.1)
        momentum *= -1
        world.trajectory(position, momentum, gradient, 0.1, 12)
        np.testing.assert_allclose(position, start, atol=1e-10)
        np.testing.assert_allclose(-momentum, start_momentum, atol=1e-10)

    def test_compiled_conditional_fit_matches_the_reference(self):
        network = small_network()
        posterior = JointPosterior(network)
        outcomes = np.array([1, 0, 2, 1])
        world = posterior.world(outcomes)
        for coordinates in (np.zeros(5), np.array([0.5, -0.4, 0.3, 0.8, -0.6])):
            expected = conditional_fit(network, outcomes, coordinates)
            actual = world.conditional_fit(None, None, coordinates)
            np.testing.assert_allclose(actual.mode, expected.mode, atol=1e-4)
            np.testing.assert_allclose(np.triu(actual.factor), expected.factor.T, atol=1e-3)
            self.assertAlmostEqual(actual.log_evidence, expected.log_evidence, places=4)
            matrix, mean, scale = network.prior(coordinates)
            _, innovations, covariance = world.innovation_approximation(coordinates, actual.mode, covariance=True)
            _, _, variance = world.innovation_approximation(coordinates, actual.mode)
            jacobian = matrix.toarray() / scale[:, None]
            jacobian[network.thresholds] = 0
            jacobian[network.thresholds, network.thresholds] = 1 / actual.mode[network.thresholds]
            factor = np.triu(actual.factor)
            reference = jacobian @ np.linalg.inv(factor.T @ factor) @ jacobian.T
            np.testing.assert_allclose(np.tril(covariance), np.tril(reference), atol=1e-9)
            np.testing.assert_allclose(variance, np.diag(reference), atol=1e-9)

    def test_a_smaller_thread_team_stops_the_process(self):
        result = subprocess.run(
            [sys.executable, '-c', 'from model import native; native.require_threads(3)'],
            env={**os.environ, 'OMP_THREAD_LIMIT': '1'}, cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('OpenMP supplied 1 of 3 threads', result.stderr)

    def test_conditional_fit_recovers_from_a_misleading_cached_factor(self):
        posterior = JointPosterior(small_network())
        outcomes = np.array([1, 0, 2, 1])
        expected = posterior.world(outcomes).conditional_fit(None, None, np.zeros(5))
        world = posterior.world(outcomes)
        world.factor = np.asfortranarray(np.eye(world.count) * 1e8)
        actual = world.conditional_fit(None, None, np.zeros(5))
        np.testing.assert_allclose(actual.mode, expected.mode, atol=1e-5)
        self.assertAlmostEqual(actual.log_evidence, expected.log_evidence, places=7)

    def test_nonfinite_truths_and_tiny_thresholds_are_not_ranked_silently(self):
        network = small_network()
        posterior = JointPosterior(network)
        outcomes = np.array([1, 1, 1, 1])
        state = np.zeros(len(network.index))
        state[network.thresholds] = 1e-18
        expected = log_probability(network.design @ state, state[network.threshold_index], outcomes).sum()
        np.testing.assert_allclose(posterior.log_likelihoods(state[None, :], outcomes), [expected])
        with self.assertRaises(ValueError):
            calibration_ranks(lambda states, _: np.full(len(states), -np.inf), np.zeros(5), state, outcomes,
                              np.zeros((3, 5)), np.tile(state, (3, 1)), np.random.default_rng(1))
        with self.assertRaises(ValueError):
            native.league_shares({'A': np.full((1, 3), 800.0), 'B': np.full((1, 3), -800.0)}, [0.3], [0.5])

    def test_compiled_league_shares_match_the_published_definition(self):
        rng = np.random.default_rng(88)
        for draws in (1, 6, 9):
            rosters = {name: rng.normal(size=(draws, size)) for name, size in (('A', 3), ('B', 5), ('C', 4))}
            home, threshold = rng.normal(0.3, 0.1, draws), rng.uniform(0.3, 0.8, draws)
            expected = np.column_stack([league.whole for league in whole_rosters(rosters, home, threshold).values()])
            np.testing.assert_allclose(native.league_shares(rosters, home, threshold), expected, atol=1e-13)

    def test_a_step_size_that_needs_too_many_steps_is_a_fit_failure(self):
        posterior = JointPosterior(small_network())
        with patch('model.sampler.MAX_LEAPFROG_STEPS', 3), self.assertRaises(SamplerFitError) as error:
            posterior.sample(np.array([0, 1, 2, 0], dtype=np.int32), np.random.SeedSequence(3), smoke=True)
        self.assertIn('leapfrog steps', str(error.exception))
        self.assertLessEqual(error.exception.diagnostics['mean_leapfrog_steps'], 3)

    def test_smoke_metadata_matches_zero_based_draw_slices(self):
        metadata = smoke_solver_metadata()
        self.assertEqual(metadata['kept_posterior_draws'], 64)
        self.assertEqual(metadata['rank_draws'], 31)

    def test_reference_failure_bound_is_one_sided_exact_binomial(self):
        expected_zero_failure_bound = 1 - 0.05 ** (1 / 1000)
        self.assertAlmostEqual(binomial_upper_bound(0, 1000), expected_zero_failure_bound, places=12)
        self.assertEqual(binomial_upper_bound(1000, 1000), 1.0)

    def test_smoke_runs_four_distinct_chains(self):
        network = small_network()
        posterior = JointPosterior(network)
        result = posterior.sample(
            np.array([0, 1, 2, 0], dtype=np.int32), np.random.SeedSequence(2026122234), smoke=True,
        )
        self.assertEqual(result.chain_states.shape, (4, 64, len(network.index)))
        self.assertEqual(result.chain_coordinates.shape, (4, 64, 5))
        self.assertEqual(result.diagnostics['divergences'], 0)
        self.assertTrue(np.isfinite(result.chain_states).all())
        self.assertEqual(len(np.unique(result.chain_coordinates[:, -1, 0])), 4)


if __name__ == '__main__':
    unittest.main()
