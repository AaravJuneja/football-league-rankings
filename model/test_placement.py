from concurrent.futures import ThreadPoolExecutor
from datetime import date
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np
from scipy.special import expit

from model import fits, placement
from model.inputs import Fixture
from model.placement import (
    Fit, batch_mcse, components, cut_ledger, division_decisions, fit_plan, fixture_key, joint_comparisons,
    release_arrays, relative_means, removal_check, starting_check, statistics,
)
from model.strength import ELO_UNIT, Network


def schedule():
    rosters = {'A': ('ENG:a', 'ENG:b', 'ENG:c', 'ENG:d'), 'B': ('ENG:e', 'ENG:f', 'ENG:g'),
               'C': ('GER:h', 'GER:i', 'GER:j'), 'D': ('ESP:k', 'ESP:l', 'ESP:m')}
    membership = {(2024, club): division for division, clubs in rosters.items() for club in clubs}

    def match(day, competition, home, away, phase='main'):
        return Fixture(2024, date(2024, 8, day), competition, '', home, away, membership.get((2024, home), ''),
                       membership.get((2024, away), ''), 'neutral', phase)

    fixtures = (
        match(1, 'FA Cup', 'ENG:a', 'ENG:e'),
        match(2, 'Champions League', 'GER:h', 'ENG:b'),
        match(3, 'Europa League', 'ENG:a', 'FRA:outside'),
        match(4, 'Conference League', 'POR:outside', 'ENG:b'),
        match(5, 'Champions League', 'ENG:b', 'ENG:c'),
        match(6, 'A', 'ENG:a', 'ENG:b'),
        match(7, 'Champions League', 'NED:outside', 'POR:outside'),
        match(8, 'Europa League', 'ESP:k', 'POR:outside'),
        match(9, 'Champions League', 'ENG:a', 'GER:h', 'qualifying'),
    )
    return fixtures, membership


def moments(mean=0., variance=1., mean_mcse=0., variance_mcse=0.):
    return {'mean': mean, 'variance': variance, 'mean_mcse': mean_mcse, 'variance_mcse': variance_mcse,
            'interval90': [mean - 1, mean + 1]}


def passing_diagnostics(divisions):
    entry = {'status': 'pass', 'rhat': 1.001, 'bulk_ess': 900., 'tail_ess': 900.}
    return {'divergences': 0, 'step_sizes': [.25] * 4, 'warmup_per_chain': 200, 'draws_per_chain': 2000,
            'keep_every': 4, 'backend': 'cpu',
            'quantities': {name: entry.copy() for name in fits.diagnostic_names(divisions)}}


class RunTests(unittest.TestCase):
    def setUp(self):
        self.fixtures, self.membership = schedule()
        self.fixtures = tuple(sorted(self.fixtures, key=fixture_key))
        primary = tuple(match for match in self.fixtures if match.phase == 'main')
        self.divisions = tuple(sorted(set(self.membership.values())))
        self.ledger, self.masks = cut_ledger(primary, self.divisions)
        self.plan = fit_plan(self.divisions, self.ledger['cuts'])
        self.failing = set()
        self.calls = []
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name)
        self.outcomes = Mock(return_value=np.zeros(len(self.fixtures), dtype=int))
        for name, replacement in (
                ('ProcessPoolExecutor', lambda **_: ThreadPoolExecutor(1)), ('execute_fit', self.execute_fit),
                ('real_outcomes', self.outcomes), ('CUT_LEDGER_SHA256', placement.ledger_hash(self.ledger)),
                ('write_release', lambda output, *_: (output / 'release-draws.npz').write_bytes(b'invented')),
                ('fits.saved_figures', lambda identity, states: self.figures),
                ('fits.provenance', lambda *, synthetic: {'synthetic': synthetic, 'source': {'commit': 'invented'}})):
            replaced = patch(f'model.placement.{name}', replacement)
            replaced.start()
            self.addCleanup(replaced.stop)

    def execute_fit(self, fit, worker, inputs, output, synthetic):
        path = output / f'{fit.key}.npz'
        self.calls.append(fit.key)
        if not path.exists():
            passed = fit.key not in self.failing
            shape = (fits.sampler.CHAINS, fits.sampler.DRAWS_PER_CHAIN)
            arrays = {'chain_states': np.zeros((*shape, 1)), 'chain_coordinates': np.zeros((*shape, 5)), 'map_center': np.zeros(5)}
            self.figures = [np.random.default_rng(3).normal(size=(*shape, 4))] * 2
            arrays.update(zip(('headline', 'roster_means'), self.figures, strict=True))
            fits.save_archive(path, {'status': 'pass' if passed else 'fail', 'diagnostics': passing_diagnostics(self.divisions),
                                     'identity': {'divisions': self.divisions, 'state_keys': [0], 'fixture_count': 8,
                                                  'synthetic': synthetic, 'source': {'commit': 'invented'},
                                                  'seed': fits.seed_words(fit.purpose, 2024, fit.stream),
                                                  'fixed_coordinates': None}}, **(arrays if passed else {}))
        fits.load_fit(path)

    def run_plan(self, *, resume=False):
        placement.run_schedule(self.output, self.fixtures, self.membership, self.ledger, self.masks, self.plan,
                               synthetic=False, resume=resume, workers=2)

    def test_an_unreviewed_ledger_stops_before_results_are_opened(self):
        with patch('model.placement.CUT_LEDGER_SHA256', 'another ledger'), self.assertRaisesRegex(ValueError, 'reviewed ledger'):
            self.run_plan()
        self.outcomes.assert_not_called()
        self.assertEqual(self.calls, [])

    def test_a_failed_check_fit_stops_the_run_and_is_never_retried(self):
        self.failing = {'7-cut-club-a'}
        for resume in (False, True):
            with self.assertRaisesRegex(fits.sampler.SamplerFitError, 'requires review'):
                self.run_plan(resume=resume)
            self.assertFalse((self.output / 'complete.json').exists())
            self.assertFalse((self.output / 'divisions').exists())
        self.assertFalse((self.output / '8-qualifiers.npz').exists())

    def test_a_failed_sensitivity_is_reported_and_the_run_completes(self):
        self.failing = {'8-qualifiers', '8-all-cups'}
        self.run_plan()
        completed = json.loads((self.output / 'complete.json').read_text())
        self.assertEqual({name for name in completed if name.endswith('.npz')},
                         {'release-draws.npz', *(f'{fit.key}.npz' for fit in self.plan)})
        decision = json.loads((self.output / 'divisions' / 'a' / 'decisions.json').read_text())
        self.assertEqual(decision['unavailable_sensitivities'], ['8-all-cups', '8-qualifiers'])
        self.assertEqual((decision['status'], decision['unavailable_fits']), ('pass', []))
        self.run_plan(resume=True)
        self.assertEqual(json.loads((self.output / 'complete.json').read_text()), completed)
        clearance = self.output.with_name(self.output.name + '-clearance.json')
        self.addCleanup(clearance.unlink)
        placement.clear_forecasts(self.output, clearance)
        self.assertEqual(json.loads(clearance.read_text()).keys(), {'synthetic', 'source', 'known_answers', 'completion', 'complete_sha256'})
        with patch('model.placement.fits.provenance', return_value={'synthetic': False, 'source': {'commit': 'later'}}):
            with self.assertRaisesRegex(ValueError, 'different source'):
                placement.clear_forecasts(self.output, clearance)
        path = self.output / '1-full.npz'
        metadata, arrays = fits.load_archive(path)
        arrays['headline'][0, 0, 0] += 1
        np.savez(path, metadata=json.dumps(metadata), **arrays)
        with self.assertRaisesRegex(ValueError, 'differ from the completed run'):
            placement.clear_forecasts(self.output, clearance)
        with self.assertRaisesRegex(ValueError, 'recorded hashes'):
            self.run_plan(resume=True)
        self.assertFalse((self.output / 'complete.json').exists())

    def test_clearance_requires_the_registered_plan(self):
        self.run_plan()
        path = self.output / 'run.json'
        run = json.loads(path.read_text())
        for change in ({'fit_order': [], 'selected': []}, {'selected': run['selected'][:-1]},
                       {'fit_order': run['fit_order'][:-1], 'selected': run['selected'][:-1]}):
            path.write_text(json.dumps(run | change))
            (self.output / 'complete.json').write_text(json.dumps(placement.completed_files(self.output)))
            with self.subTest(change=change.keys()), self.assertRaisesRegex(ValueError, 'registered fit plan'):
                placement.finished_run(self.output)
        path.write_text(json.dumps(run))
        (self.output / 'complete.json').write_text(json.dumps(placement.completed_files(self.output)))
        placement.finished_run(self.output)
        with patch('model.placement.CUT_LEDGER_SHA256', 'another ledger'), self.assertRaisesRegex(ValueError, 'cut ledger'):
            placement.finished_run(self.output)

    def test_flagged_removals_need_findings_tied_to_the_run(self):
        self.run_plan()
        path = self.output / 'divisions' / 'b' / 'decisions.json'
        decision = json.loads(path.read_text())
        flagged = decision['removals'][0]
        flagged.update(normalization='defined', standardized_shift=2.5, investigate=True, status='pass')
        path.write_text(json.dumps(decision))
        (self.output / 'complete.json').write_text(json.dumps(placement.completed_files(self.output)))
        review = placement.review_record(self.output)
        entry, = review['findings']
        self.assertEqual((entry['division'], entry['cut'], entry['standardized_shift']), ('B', flagged['fit'], 2.5))
        self.assertEqual(len(review['cleared_by_raw_shift']), len(self.divisions) * len(decision['removals']) - 1)

        def verify(**changes):
            entry.update(changes)
            (self.output / 'review.json').write_text(json.dumps(review))
            placement.verify_review(self.output)

        with self.assertRaisesRegex(ValueError, 'written finding'):
            verify(finding=' ')
        verify(finding='The removed matches agree with the ledger.')
        with self.assertRaisesRegex(ValueError, 'differs from the finished run'):
            verify(standardized_shift=1.9)


class PlacementTests(unittest.TestCase):
    def test_schedule_ties_outsiders_and_empty_link_count(self):
        fixtures, membership = schedule()
        ledger, masks = cut_ledger(fixtures, tuple(sorted(set(membership.values()))))
        cut = ledger['cuts']['cut:club:a']
        self.assertEqual(cut['tied_clubs'], ['ENG:a', 'ENG:b'])
        self.assertEqual(cut['removed_keys'], list(map(fixture_key, fixtures[:4])))
        self.assertEqual(cut['dropped_matches'], 4)
        self.assertEqual(ledger['divisions']['A']['largest'], {'clubs': ['ENG:a', 'ENG:b'], 'matches': 1, 'share': 0.5})
        self.assertEqual(ledger['divisions']['A']['direct']['latest'], '2024-08-02')
        self.assertEqual(ledger['divisions']['D']['direct'], {'matches': 0, 'ownClubs': []})
        self.assertTrue(masks['cut:club:d'].all())
        self.assertEqual(ledger['cuts']['cut:competition:champions-league']['removed_keys'],
                         [fixture_key(fixtures[i]) for i in (1, 4, 6)])
        self.assertEqual(components(ledger['divisions']), [['A', 'B', 'C'], ['D']])
        self.assertEqual(ledger['cuts']['all-cups']['components'], [['A', 'C'], ['B'], ['D']])
        full = Network(fixtures, membership, 2024)
        reduced = full.with_rows(masks['cut:club:a'])
        for name in ('index', 'rosters', 'membership', 'club_seasons', 'european_clubs'):
            self.assertEqual(getattr(full, name), getattr(reduced, name))
        self.assertIn(('club', 2024, 'FRA:outside'), reduced.index)
        self.assertIn(('europe', 'FRA:outside'), reduced.index)
        self.assertNotIn('FRA:outside', {match.away for match in reduced.fixtures})
        np.testing.assert_array_equal(reduced.design.toarray(), full.design.toarray()[4:])
        np.testing.assert_array_equal(reduced.threshold_design.toarray(), full.threshold_design.toarray()[4:])

    def test_exact_starting_strength_threshold_and_error_interval(self):
        for sign in (-1, 1):
            for value, status in ((np.nextafter(25., 0.), 'pass'), (25., 'pass'), (np.nextafter(25., 26.), 'fail')):
                result = starting_check(moments(), moments(sign * value))
                self.assertEqual(result['status'], status)
        self.assertEqual(starting_check(moments(), moments(26., mean_mcse=0.6))['status'], 'review')

    def test_exact_standardized_thresholds_and_rectangle(self):
        for sign in (-1, 1):
            for value, investigate in ((np.nextafter(2., 0.), False), (2., False), (np.nextafter(2., 3.), True)):
                result = removal_check(moments(), moments(sign * value, 2.))
                self.assertEqual(result['investigate'], investigate)
                self.assertEqual(result['status'], 'pass')
            for value, status in ((np.nextafter(3., 0.), 'pass'), (3., 'pass'), (np.nextafter(3., 4.), 'fail')):
                self.assertEqual(removal_check(moments(), moments(sign * value, 2.))['status'], status)
        result = removal_check(moments(), moments(3.1, 2., mean_mcse=.1, variance_mcse=.05))
        self.assertEqual(result['status'], 'review')
        np.testing.assert_allclose(result['absolute_standardized_bounds'], [2.9 / np.sqrt(1.1), 3.3 / np.sqrt(.9)])
        self.assertEqual(removal_check(moments(), moments(1., 1.01))['status'], 'fail')

    def test_undefined_variance_increase_and_conservative_raw_fallback(self):
        beta_reduced = 9 / (10**2 * 11)
        beta_full = 18 / (11**2 * 12)
        self.assertLess(beta_reduced - beta_full, 0.)
        for full, reduced in ((1., 1.), (beta_full, beta_reduced)):
            result = removal_check(moments(variance=full), moments(9., reduced, .5))
            json.dumps(result, allow_nan=False)
            self.assertEqual(result['normalization'], 'undefined')
            self.assertNotIn('standardized_shift', result)
            self.assertEqual(result['absolute_shift_bounds'][1], 10.)
            self.assertEqual(result['status'], 'pass')
            self.assertEqual(removal_check(moments(variance=full), moments(-9.001, reduced, .5))['status'], 'review')
        unresolved = removal_check(moments(variance_mcse=.5), moments(11., 2.))
        self.assertEqual(unresolved['variance_difference'], 2 * unresolved['variance_difference_mcse'])
        self.assertEqual(unresolved['normalization'], 'undefined')
        self.assertEqual(unresolved['status'], 'review')

    def test_invalid_moments_never_reach_the_fallback(self):
        for changes in ({'variance': np.nan}, {'variance': np.inf}, {'variance': 0.}, {'mean': np.nan},
                        {'mean_mcse': np.nan}, {'variance_mcse': np.nan}, {'mean_mcse': -1.}):
            invalid = moments() | changes
            for full, reduced in ((moments(), invalid), (invalid, moments())):
                for check in (removal_check, starting_check):
                    with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, 'finite moments'):
                        check(full, reduced)
        chains = np.zeros((4, 2000))
        chains[0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, 'finite draws'):
            statistics(chains)

    def test_gaussian_variance_difference_uses_reduced_minus_full(self):
        # Prior and both observation errors have variance 4. The outcomes are 0 and 3.
        full = moments(1., 4 / 3)
        reduced = moments(0., 2.)
        result = removal_check(full, reduced)
        self.assertAlmostEqual(result['variance_difference'], 2 / 3)
        self.assertAlmostEqual(result['standardized_shift'], -np.sqrt(3 / 2))
        self.assertEqual(result['status'], 'pass')

    def test_roster_contrast_and_batch_errors_use_all_four_chains(self):
        np.testing.assert_allclose(relative_means(np.array([[30., 10., 5.]])), [[22.5, -7.5, -15.]])
        batch_means = np.arange(80.)
        chains = np.repeat(batch_means, 100).reshape(4, 2000)
        self.assertAlmostEqual(batch_mcse(chains), batch_means.std(ddof=1) / np.sqrt(80))
        computed = statistics(chains)
        self.assertAlmostEqual(computed['variance'], chains.flatten().var(ddof=1))
        self.assertAlmostEqual(computed['variance_mcse'], ((batch_means - chains.mean())**2).std(ddof=1) / np.sqrt(80))

    def test_every_cut_for_every_division_and_no_pass_from_missing_or_failed_fit(self):
        divisions = tuple('ABCDEFGHI')
        named_cuts = {f'cut:club:{label.lower()}': {'label': label, 'dropped_matches': i}
                      for i, label in enumerate(divisions)}
        named_cuts.update({f'cut:competition:{kind}': {'label': kind, 'dropped_matches': 4} for kind in ('p', 'q', 'r')})
        named_cuts['all-cups'] = {'label': 'All cups', 'dropped_matches': 3}
        report = {'divisions': {label: {'direct': {'matches': int(label != 'I')}} for label in divisions}, 'cuts': named_cuts}
        plan = fit_plan(divisions, named_cuts)
        self.assertEqual(len(plan), 46)
        valid = {'status': 'pass', 'divisions': {division: moments() for division in divisions}}
        results = dict.fromkeys(plan, valid)
        failed = Fit(7, 'cut:club:a')
        results[failed] = {'status': 'pass', 'divisions': valid['divisions'] | {'B': moments(4., 2.)}}
        decisions = division_decisions(report, plan, results, synthetic=True)
        self.assertEqual(decisions['A']['status'], 'pass')
        self.assertEqual(decisions['B']['status'], 'fail')
        self.assertEqual(decisions['I']['status'], 'fail')
        self.assertEqual([check['id'] for check in decisions['B']['checks']],
                         ['starting-strength', 'direct-links', 'link-removal'])
        self.assertEqual(len(decisions['B']['removals']), 12)
        self.assertEqual(len(decisions['B']['sensitivities']), 14)
        self.assertEqual(decisions['B']['removals'][0]['dropped_matches'], 0)
        self.assertEqual(decisions['B']['investigate'], [failed.key])
        self.assertEqual(decisions['B']['checks'][2]['values'][0],
                         {'label': 'A (0 matches dropped)', 'value': '+4.00 points, +4.00 standardized', 'limit': '3 standardized'})
        results.pop(Fit(8, 'qualifiers'))
        decisions = division_decisions(report, plan, results, synthetic=True)
        self.assertEqual(decisions['A']['status'], 'pass')
        self.assertEqual(decisions['A']['unavailable_sensitivities'], ['8-qualifiers'])
        self.assertEqual(decisions['A']['unavailable_fits'], [])
        results[failed] = {'status': 'review', 'reason': 'Fit failed diagnostics'}
        decisions = division_decisions(report, plan, results, synthetic=True)
        self.assertEqual(decisions['A']['status'], 'review')
        self.assertEqual(decisions['A']['unavailable_fits'], [failed.key])

    def test_joint_pairs_and_rank_ranges_preserve_ties_and_ignore_withheld(self):
        array = np.ones(2000)
        result = joint_comparisons({'a': array, 'b': array, 'c': 2 * array, 'd': 3 * array}, ['a', 'b', 'c'])
        self.assertEqual(result['rank'], {'a': {'best': 2, 'worst': 2, 'of': 3}, 'b': {'best': 2, 'worst': 2, 'of': 3},
                                          'c': {'best': 1, 'worst': 1, 'of': 3}})
        pairs = {(row['a'], row['b']): row for row in result['pairs']}
        self.assertEqual(set(pairs), set(combinations('abcd', 2)))
        self.assertEqual(pairs['a', 'b']['status'], 'not_separated')
        self.assertEqual(pairs['a', 'b']['aAhead'], 0.)
        self.assertEqual(pairs['a', 'b']['bAhead'], 0.)
        self.assertEqual(pairs['a', 'd'], {'a': 'a', 'b': 'd', 'status': 'withheld'})
        self.assertEqual(pairs['b', 'c']['status'], 'b_stronger')
        for ahead, status in ((1909, 'not_separated'), (1910, 'a_stronger'), (1911, 'a_stronger')):
            different = np.r_[np.ones(ahead), np.zeros(2000 - ahead)]
            self.assertEqual(joint_comparisons({'a': different, 'b': np.zeros(2000)}, ['a', 'b'])['pairs'][0]['status'], status)
        other = np.r_[np.zeros(100), 2 * np.ones(1900)]
        ranges = joint_comparisons({'a': array, 'b': other}, ['a', 'b'])['rank']
        self.assertEqual(ranges['a'], {'best': 1, 'worst': 2, 'of': 2})

    def test_release_arrays_share_draw_order_and_center_own_scale(self):
        fixtures, membership = schedule()
        network = Network(fixtures, membership, 2024)
        states = np.zeros((2, len(network.index)))
        states[:, network.thresholds] = .55
        states[:, network.index['home', 'UEFA']] = .35
        states[:, network.index['home', 'ENG']] = .7
        states[:, network.index['threshold', 'ENG']] = .85
        strengths = np.array([[2., 1., 0., -1.], [-1., 0., 2., 1.]])
        states[:, [network.index['club', 2024, club] for club in network.rosters['A']]] = strengths
        states[:, network.index['europe', 'ENG:a']] = [.25, -.5]
        draws = release_arrays(network, states)

        def shares(ratings, home, threshold):
            count = len(ratings)
            def share(gap):
                return (1 + expit(gap - threshold) - expit(-gap - threshold)) / 2
            return [sum((share(gap + home) + share(gap - home)) / 2
                        for rival in range(count) if rival != i for gap in [rating - ratings[rival]]) / (count - 1)
                    for i, rating in enumerate(ratings)]

        for i, ratings in enumerate(strengths):
            own = shares(ratings, .7, .85)
            np.testing.assert_allclose(draws['own__a__clubs'][i], own - np.median(own))
            self.assertAlmostEqual(draws['own__a__spread'][i], np.ptp(own))
            self.assertAlmostEqual(draws['roster_means_elo'][i, 0], ratings.mean() * ELO_UNIT)
        np.testing.assert_allclose(draws['shared__a__whole'], draws['shared__a__clubs'].mean(axis=1))
        np.testing.assert_allclose(draws['shared__a__spread'], np.ptp(draws['shared__a__clubs'], axis=1))
        self.assertFalse(np.allclose(draws['shared__a__whole'], draws['neutral__a__whole']))
        self.assertFalse(np.allclose(draws['shared__a__whole'], draws['with_uefa__a__whole']))


if __name__ == '__main__':
    unittest.main()
