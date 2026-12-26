from contextlib import nullcontext
from copy import deepcopy
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad
from scipy.linalg import solve_triangular
from scipy.special import expit
from scipy.stats import norm

from model import fits, native, simulate
from model.inputs import Fixture
from model.placement import batch_mcse
from model.sampler import MAP_TAPER, JointPosterior, SampleResult, SamplerFitError
from model.strength import ELO_UNIT, Network, conditional_fit, derivatives
from model.test_placement import passing_diagnostics, schedule
from model.test_sampler import small_network


OUTCOMES = np.array([1, 0, 2, 1], dtype=np.int32)
COORDINATES = np.array([.2, -.3, .4, -.5, .6])


def sparse_reference(network, coordinates, innovations, shifts):
    matrix, mean, scale = network.prior(coordinates, shifts=shifts)
    right = mean + scale * innovations
    right[network.thresholds] = np.exp(innovations[network.thresholds])
    return solve_triangular(matrix.toarray(), right, lower=True, unit_diagonal=True)


def independent_innovation_potential(network, coordinates, innovations, shifts, outcomes):
    state = sparse_reference(network, coordinates, innovations, shifts)
    thresholds = state[network.threshold_index]
    gaps = network.design @ state
    home = 1 / (1 + np.exp(thresholds - gaps))
    away = 1 / (1 + np.exp(thresholds + gaps))
    probabilities = np.stack((home, 1 - home - away, away))
    selected = probabilities[outcomes, np.arange(len(outcomes))]
    threshold_values = state[network.thresholds]
    normal = np.delete(innovations, network.thresholds)
    return (.5 * (coordinates @ coordinates + normal @ normal + np.sum(((threshold_values - .55) / .15)**2))
            - innovations[network.thresholds].sum() - np.log(selected).sum())


class FitTests(unittest.TestCase):
    def test_invalid_starting_shifts_are_rejected(self):
        network = small_network()
        for shift in ({'Unknown': 1.}, {'Division A': np.inf}, {'Division A': 'unexpected'}):
            with self.assertRaisesRegex(ValueError, 'finite prior locations indexed by division'):
                JointPosterior(network, shifts=shift)

    def test_shifted_and_unshifted_targets_match_sparse_prior_and_independent_gradient(self):
        network = small_network()
        rng = np.random.default_rng(31)
        innovations = rng.normal(0, .3, size=len(network.index))
        innovations[network.thresholds] = np.log([.54, .63])
        for shift in (0., -200 / ELO_UNIT, 200 / ELO_UNIT):
            shifts = {'Division A': shift}
            posterior = JointPosterior(network, shifts=shifts)
            reference_state = sparse_reference(network, COORDINATES, innovations, shifts)
            np.testing.assert_allclose(posterior.decode(COORDINATES, innovations), reference_state, atol=1e-12)
            np.testing.assert_allclose(posterior.world(OUTCOMES).arrays['mean0'], network.prior(COORDINATES, shifts)[1])
            point = np.r_[COORDINATES, innovations]
            independent_gradient = np.array([
                independent_innovation_potential(network, COORDINATES, innovations + 1e-25j * offset, shifts, OUTCOMES).imag / 1e-25
                for offset in np.eye(len(innovations))
            ])
            exact_grad = posterior.jax.grad(posterior._potential)(point, OUTCOMES)
            np.testing.assert_allclose(exact_grad[5:], independent_gradient, rtol=0., atol=5e-11)
            world = posterior.world(OUTCOMES)
            transport = posterior.transport_map(world)
            self.compare_four_chains(posterior, world, transport)
            fit = world.conditional_fit(None, None, COORDINATES)
            reference = conditional_fit(network, OUTCOMES, COORDINATES, shifts=shifts)
            np.testing.assert_allclose(fit.mode, reference.mode, rtol=0., atol=5e-5)

    def compare_four_chains(self, posterior, world, transport, *, fixed=False, outcomes=OUTCOMES):
        world.set_map(transport, MAP_TAPER, fixed_coordinates=fixed)
        position, momentum, grad = (native.aligned(world.count + 5, 4) for _ in range(3))
        rng = np.random.default_rng(41)
        position[:] = rng.normal(0, .35, size=position.shape)
        if fixed:
            position[:5] = 0
        potential, coordinates, decoded = world.trajectory(position, momentum, grad, 0., 0)
        reference = posterior.jax.value_and_grad(posterior.transport_potential)
        for chain in range(4):
            value, gradient = reference(position[:, chain], transport, outcomes)
            self.assertLessEqual(abs(potential[chain] - float(value)), 2e-9)
            np.testing.assert_allclose(grad[:, chain], gradient, rtol=0., atol=5e-11)
            h, z, _ = posterior.transport(position[:, chain], transport)
            np.testing.assert_allclose(coordinates[:, chain], h, rtol=0., atol=1e-12)
            np.testing.assert_allclose(decoded[:, chain], posterior.decode(h, z), rtol=0., atol=1e-12)
        if fixed:
            momentum[5:] = rng.normal(size=momentum[5:].shape)
            initial = position.copy()
            _, coordinates, _ = world.trajectory(position, momentum, grad, .15, 19)
            np.testing.assert_array_equal(position[:5], 0.)
            np.testing.assert_array_equal(momentum[:5], 0.)
            np.testing.assert_array_equal(grad[:5], 0.)
            np.testing.assert_array_equal(coordinates.T, np.tile(COORDINATES, (4, 1)))
            self.assertGreater(np.max(abs(position - initial)), .1)

    def test_transport_precision_conventions_and_fixed_target(self):
        network = small_network()
        posterior = JointPosterior(network)
        world = posterior.world(OUTCOMES)
        self.compare_four_chains(posterior, world, posterior.fixed_transport_map(world, COORDINATES), fixed=True)
        native_fit = world.conditional_fit(None, None, COORDINATES)
        python_fit = conditional_fit(network, OUTCOMES, COORDINATES)
        matrix, _, scale = network.prior(COORDINATES)
        weighted = matrix.toarray() / scale[:, None]
        design, thresholds = network.design.toarray(), network.threshold_design.toarray()

        def precision(mode):
            _, _, gg, gt, tt = derivatives(design @ mode, mode[network.threshold_index], OUTCOMES)
            mixed = design.T @ (gt[:, None] * thresholds)
            return (weighted.T @ weighted + design.T @ (gg[:, None] * design) + mixed + mixed.T
                    + thresholds.T @ (tt[:, None] * thresholds))

        upper = np.triu(native_fit.factor)
        np.testing.assert_allclose(upper.T @ upper, precision(native_fit.mode), rtol=0., atol=1e-9)
        np.testing.assert_allclose(python_fit.factor @ python_fit.factor.T, precision(python_fit.mode), rtol=0., atol=1e-9)

    def test_zero_shift_and_row_mask_leave_target_unchanged(self):
        network = small_network()
        baseline = JointPosterior(network)
        masked = JointPosterior(network.with_rows(np.ones(len(OUTCOMES), dtype=bool)), shifts={'Division A': 0.})
        point = np.r_[COORDINATES, np.full(len(network.index), -.5)]
        for target in (baseline, masked):
            world = target.world(OUTCOMES)
            world.set_map(target.fixed_transport_map(world, COORDINATES), MAP_TAPER, fixed_coordinates=True)
            position, momentum, gradient = (native.aligned(len(point), 4) for _ in range(3))
            position[5:] = point[5:, None]
            value, _, _ = world.trajectory(position, momentum, gradient, 0., 0)
            if target is baseline:
                expected, expected_gradient = value, gradient
            else:
                np.testing.assert_array_equal(value, expected)
                np.testing.assert_array_equal(gradient, expected_gradient)
        none = network.with_rows(np.zeros(len(OUTCOMES), dtype=bool))
        posterior = JointPosterior(none)
        outcomes = OUTCOMES[:0]
        world = posterior.world(outcomes)
        np.testing.assert_array_equal(world.log_likelihoods(np.ones((3, len(network.index)))), np.zeros(3))
        self.compare_four_chains(posterior, world, posterior.fixed_transport_map(world, COORDINATES),
                                 fixed=True, outcomes=outcomes)

    def test_fixed_conditional_contrast_against_numerical_integration(self):
        match = Fixture(2020, date(2020, 8, 1), 'A', '', 'ENG:a', 'ENG:b', 'A', 'A', 'neutral', 'main')
        network = Network((match,), {(2020, 'ENG:a'): 'A', (2020, 'ENG:b'): 'A'}, 2020)
        posterior = JointPosterior(network)
        sample = posterior.sample(np.array([0]), np.random.SeedSequence(3106), fixed_coordinates=COORDINATES)
        expected = np.broadcast_to(COORDINATES, sample.chain_coordinates.shape)
        np.testing.assert_array_equal(sample.chain_coordinates, expected)
        contrast = ELO_UNIT * (sample.chain_states[..., network.index['club', 2020, 'ENG:a']]
                               - sample.chain_states[..., network.index['club', 2020, 'ENG:b']])
        gap_sd = np.sqrt(2) * .5 * np.exp(.3 * COORDINATES[0])

        def moments(power):
            def integrand(gap):
                win, _ = quad(lambda t: norm.pdf(t, loc=.55, scale=.15) * expit(gap * gap_sd - t),
                              0., 2., epsabs=1e-13, epsrel=1e-12)
                return norm.pdf(gap) * win * (gap * gap_sd * ELO_UNIT)**power
            return quad(integrand, -12., 12., epsabs=1e-9, epsrel=1e-12)[0]

        normalization, first, second = map(moments, range(3))
        mean = first / normalization
        sd = np.sqrt(second / normalization - mean**2)
        actual_mean, actual_sd = contrast.mean(), contrast.std(ddof=1)
        mean_mcse = batch_mcse(contrast)
        sd_mcse = batch_mcse((contrast - actual_mean)**2) / (2 * actual_sd)
        self.assertLessEqual(abs(actual_mean - mean), 3 * mean_mcse + 1e-6)
        self.assertLessEqual(abs(actual_sd - sd), 3 * sd_mcse + 1e-6)

    def test_seed_words_match_registered_encoding(self):
        import hashlib
        import struct

        digest = hashlib.sha256(b'shift:division-a:+1').digest()
        self.assertEqual(fits.seed_words(8, 2024, 'shift:division-a:+1'),
                         [2026122602, 8, 2024, *struct.unpack('<4I', digest[:16])])

    def test_july_seed_year_and_saved_failure_are_reused_on_resume(self):
        network = small_network()
        with tempfile.TemporaryDirectory() as directory, \
                patch('model.fits.provenance', return_value={'synthetic': True}), \
                patch('model.fits.pinned_worker', return_value=nullcontext([0, 1, 2])), \
                patch('model.fits.sampler.JointPosterior', side_effect=SamplerFitError('invented failure')) as draw:
            output = Path(directory) / 'fit.npz'
            options = {'output': output, 'input_manifest': 'toy', 'stream': 'forecast', 'synthetic': True, 'seed_year': 2023}

            def run():
                return fits.run_fit(network.fixtures, OUTCOMES, network.membership, 2022, **options)

            with self.assertRaisesRegex(SamplerFitError, 'Fit requires review'):
                run()
            self.assertEqual(fits.read_metadata(output)['identity']['seed'], fits.seed_words(1, 2023, 'forecast'))
            with self.assertRaisesRegex(SamplerFitError, 'Saved fit requires review'):
                run()
            draw.assert_called_once()

    def test_declared_constant_diagnostics_do_not_report_meaningless_estimates(self):
        const = np.zeros((4, 12))
        self.assertEqual(fits.chain_diagnostics({'a': const}, constants=['a']), {'a': {'status': 'constant'}})
        const[0, 0] = 1.
        with self.assertRaises(SamplerFitError):
            fits.chain_diagnostics({'a': const}, constants=['a'])

    def test_real_fit_source_guard_runs_before_input_validation(self):
        with patch('model.fits.subprocess.run') as run:
            run.return_value.stdout = ' M model/sampler.py\n'
            with self.assertRaisesRegex(ValueError, 'clean model'):
                fits.run_fit(None, None, None, 2024, output='unused', input_manifest='invented')
        self.assertEqual(run.call_args.args[0], ['git', 'status', '--porcelain', '--', 'model', 'requirements-nuts.txt', 'EXPERIMENTS.md'])

    def test_archive_metadata_and_draws_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'fit.npz'
            metadata = {'status': 'pass', 'identity': {'synthetic': True, 'seed': [1, 2]}}
            draws = np.arange(2000).reshape(4, 500)
            fits.save_archive(output, metadata, draws=draws)
            saved, arrays = fits.load_archive(output)
            self.assertEqual(saved.pop('arrays').keys(), {'draws'})
            self.assertEqual(saved, metadata)
            np.testing.assert_array_equal(arrays['draws'], draws)
            self.assertEqual(list(Path(directory).iterdir()), [output])
            recorded = fits.read_metadata(output)
            draws[0, 0] += 1
            np.savez(output, metadata=json.dumps(recorded), draws=draws)
            with self.assertRaisesRegex(ValueError, 'recorded hashes'):
                fits.load_archive(output)

    def test_resume_rejects_figures_that_do_not_match_the_saved_draws(self):
        network = Network(*schedule(), 2024)
        shape = (fits.sampler.CHAINS, fits.sampler.DRAWS_PER_CHAIN)
        states = np.random.default_rng(5).normal(0, .2, (*shape, len(network.index)))
        states[..., network.thresholds] = .55
        headline, means = map(np.asarray, zip(*(fits.league_figures(network, chain) for chain in states), strict=True))
        diagnostics = passing_diagnostics(network.divisions)
        quantities = diagnostics.pop('quantities')
        sample = SampleResult(states, np.zeros((*shape, 5)), diagnostics, np.zeros(5))
        with tempfile.TemporaryDirectory() as directory, \
                patch('model.fits.provenance', return_value={'synthetic': True}), \
                patch('model.fits.pinned_worker', return_value=nullcontext([0])), \
                patch('model.fits.fit_diagnostics', return_value=(quantities, headline, means)), \
                patch('model.fits.sampler.JointPosterior') as posterior:
            posterior.return_value.sample.return_value = sample
            output = Path(directory) / 'fit.npz'

            def run():
                return fits.run_fit(network.fixtures, np.zeros(len(network.fixtures), dtype=int), network.membership, 2024,
                                    output=output, input_manifest='toy', synthetic=True)

            run()
            run()
            posterior.assert_called_once()
            metadata, arrays = fits.load_fit(output)
            arrays['headline'][0, 0, 0] += 1e-6
            fits.save_archive(output, metadata, **arrays)
            for read in (run, lambda: fits.load_fit(output)):
                with self.assertRaisesRegex(ValueError, 'do not reproduce'):
                    read()
            arrays['headline'][0, 0, 0] = np.nan
            fits.save_archive(output, metadata, **arrays)
            with self.assertRaisesRegex(ValueError, 'incomplete or invalid arrays'):
                run()

    def test_saved_fit_must_meet_every_registered_limit(self):
        divisions = ('A', 'B')
        identity = {'divisions': divisions, 'fixture_count': 4, 'fixed_coordinates': None}
        valid = passing_diagnostics(divisions)
        self.assertTrue(fits.passing_diagnostics(identity, valid))
        for path, value in ((('divergences',), 1), (('step_sizes',), [.001] * 4), (('step_sizes',), [.2, .2, .2, .3]),
                            (('warmup_per_chain',), 10), (('keep_every',), 2), (('quantities',), {}),
                            (('quantities', 'headline:A:B', 'rhat'), 1.01), (('quantities', 'headline:A:B', 'rhat'), None),
                            (('quantities', 'log_likelihood', 'tail_ess'), 399.),
                            (('quantities', 'roster_mean:B'), {'status': 'constant'})):
            changed = deepcopy(valid)
            target = changed
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path, value=value):
                self.assertFalse(fits.passing_diagnostics(identity, changed))
        fixed = {**identity, 'fixed_coordinates': [0.] * 5}
        self.assertFalse(fits.passing_diagnostics(fixed, valid))
        valid['quantities'].update({name: {'status': 'constant'} for name in fits.HYPERPARAMETERS})
        self.assertTrue(fits.passing_diagnostics(fixed, valid))

    def test_known_answers_reject_invalid_worlds_and_other_source(self):
        divisions = ['A', 'B', 'C']
        world = {'seconds': 1., 'coverage': [True] * 3, 'pair_coverage': [True] * 3, 'elo_pair_coverage': [True] * 3,
                 'elo_pair_median_half_width': 80., 'claims': 2, 'false_claims': 0, 'divergences': 0, 'mean_leapfrog_steps': 10.,
                 'step_sizes': [.25] * 4, 'mean_accept_prob': .9, 'energy_bfmi': [1.] * 4, 'backend': 'cpu', 'devices': ['x'],
                 'warmup_per_chain': 200, 'draws_per_chain': 2000, 'keep_every': 4, 'max_rank_normalized_rhat': 1.001,
                 'min_bulk_ess': 900., 'min_tail_ess': 900., 'rank_subset_ess': [600.] * 6}
        self.assertTrue(fits.valid_world(world, divisions))
        metadata = {'seed': simulate.SEED, 'solver': fits.SOLVER, 'engine': simulate.ENGINE, 'smoke': False, 'development': False,
                    'history_manifest': fits.HISTORY_MANIFEST, 'registered_target_manifest': fits.TARGET_MANIFEST,
                    'divisions': divisions, 'world_count': 300, 'native': {}, 'software': {}, 'process_start_method': 'spawn',
                    'fixtures': 19381, 'source': fits.SIMULATION_SOURCE}
        with tempfile.TemporaryDirectory() as directory, patch('model.simulate.formal_s0_gate_error', return_value=None), \
                patch('model.simulate.SCENARIOS', {'S0': 0, 'S2': 2}):
            root = Path(directory)

            def save(scenario, change=None, **fields):
                (root / scenario).mkdir(exist_ok=True)
                worlds = [{'world': index, **world, **(change or {})} for index in range(300)]
                summary = simulate.review(worlds, divisions, 'S2')
                self.assertTrue(summary['passed'])
                if scenario == 'S2':
                    fields['s0_run'] = {name: fits.sha256((root / 'S0' / name).read_bytes()).hexdigest() for name in fits.RUN_FILES}
                (root / scenario / 'run.json').write_text(json.dumps({**metadata, 'scenario': scenario, **fields}))
                (root / scenario / 'summary.json').write_text(json.dumps(summary))
                (root / scenario / 'worlds.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in worlds))

            with patch('model.simulate.review', side_effect=lambda rows, names, _, run=simulate.review: run(rows, names, 'S2')):
                save('S0')
                save('S2')
                fits.known_answers(root, divisions)
                for change in ({'divergences': 1}, {'step_sizes': [.001] * 4}, {'min_bulk_ess': 10.}, {'rank_subset_ess': [1.] * 6}):
                    save('S2', change)
                    with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'registered sampler limits'):
                        fits.known_answers(root, divisions)
                save('S2', source={**fits.SIMULATION_SOURCE, 'model_tree': 'f' * 40})
                with self.assertRaisesRegex(ValueError, 'does not match the registered'):
                    fits.known_answers(root, divisions)

    def test_every_command_loads_three_blas_threads(self):
        for name in ('placement', 'forecast', 'export'):
            with self.subTest(name=name):
                code = f'import model.{name}; from model.fits import blas_threads; print(blas_threads())'
                result = subprocess.run([sys.executable, '-c', code], cwd=fits.ROOT, capture_output=True, text=True,
                                        env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})
                self.assertEqual(result.stdout, '3\n', result.stderr)
        code = 'import numpy; from model.fits import blas_threads; blas_threads()'
        result = subprocess.run([sys.executable, '-c', code], cwd=fits.ROOT, capture_output=True, text=True,
                                env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})
        self.assertIn('OpenBLAS threads, found', result.stderr)

    def test_real_provenance_requires_the_known_answers(self):
        with (patch('model.fits.subprocess.run') as run, patch('model.fits.formal_software_error', return_value=None),
              patch('model.fits.native.build_metadata', return_value={}), patch('model.fits.blas_threads', return_value=3),
              patch('model.fits.known_answers', side_effect=ValueError('S3 known-answer run is missing')) as check):
            run.return_value.stdout = ''
            with self.assertRaisesRegex(ValueError, 'S3 known-answer'):
                fits.provenance(synthetic=False)
            check.assert_called_once_with()
            fits.provenance(synthetic=True)
            check.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
