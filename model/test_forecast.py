from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal, localcontext
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import expit

from model import benchmarks, forecast, scoring
from model.benchmarks import base_rate_forecast, calibrate_elo, elo_boundary, elo_day, elo_forecast, ordered_logs, target_class
from model.inputs import Fixture, read_schedule
from model.strength import Network


def match(year, home='ENG:a', away='ENG:b', *, day=None, competition='Premier League',
          divisions=('Premier League', 'Premier League'), venue='neutral', phase='main', stage='League'):
    return Fixture(year, day or date(year, 9, 1), competition, stage, home, away, *divisions, venue, phase)


class Bundles(unittest.TestCase):
    def test_cutoff_completion_date_keys_and_classes(self):
        past = match(2021, day=date(2022, 6, 30), stage='split match')
        target = match(2022, day=date(2022, 7, 1), stage='full replay')
        outside = match(2021, 'XX:c', 'XX:d', competition='Europa League', divisions=('', ''))
        same = match(2021, day=date(2021, 10, 1), competition='Europa League')
        qualifier = replace(same, phase='qualifying')
        wrong_cup = match(2022, competition='FA Cup', venue='alternate host')
        league = match(2022, day=date(2022, 10, 1), venue='relocated neutral')
        training, targets = forecast.split_fixtures((past, target, outside, same, qualifier, wrong_cup, league), (), 2022)
        self.assertEqual(training, (outside, same, past))
        self.assertEqual(targets, (target, league))
        with self.assertRaisesRegex(ValueError, 'unique and disjoint'):
            forecast.split_fixtures((past, past), (), 2022)
        with self.assertRaisesRegex(ValueError, 'violates'):
            forecast.split_fixtures((replace(target, day=date(2022, 6, 30)),), (), 2022)
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'test.csv'
            source.write_text('season,date,competition,stage,home,away,home_div,away_div,venue,phase,exclusion\n'
                              '2022,2022-07-01,Europa League,Third qualifying round,ENG:a,XX:d,Premier League,,home,main,\n')
            roster = {(2022, 'ENG:a'): 'Premier League'}
            self.assertEqual(read_schedule(source, roster, {2022})[0].phase, 'qualifying')
            source.write_text(source.read_text().rstrip() + 'award\n')
            with self.assertRaisesRegex(ValueError, 'excluded fixture'):
                read_schedule(source, roster, {2022})

    def test_roster_2021_must_match_and_be_dated(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'rosters.csv'
            header = 'origin,division,club,source,source_date,note\n'
            path.write_text(header + '2021,Premier League,ENG:a,organizer,2021-06-30,\n')
            july = forecast.read_july(path)
            self.assertEqual(forecast.verify_roster(july, {(2021, 'ENG:a'): 'Premier League'}, 2021),
                             {'ENG:a': 'Premier League'})
            with self.assertRaisesRegex(ValueError, '2021 July roster mismatch'):
                forecast.verify_roster(july, {(2021, 'ENG:b'): 'Premier League'}, 2021)
            path.write_text(header + '2021,Premier League,ENG:a,organizer,2021-07-01,\n')
            with self.assertRaisesRegex(ValueError, 'uncorroborated July assignment'):
                forecast.read_july(path)
            path.write_text(header + '2021,Premier League,ENG:a,organizer,2021-07-02,corroborates the June roster\n')
            self.assertEqual(forecast.read_july(path)[0]['source_date'], '2021-07-02')

    def test_real_forecasts_wait_for_a_matching_placement_clearance(self):
        identity = {'source': {'commit': 'a'}, 'known_answers': {'S0': 'b'}}
        with self.assertRaisesRegex(ValueError, 'require the clearance'):
            forecast.read_clearance(None, identity)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'clearance.json'
            completion = Path(tmp) / 'complete.json'
            completion.write_text('{}')
            finished = forecast.digest(completion)
            clearance = {'synthetic': False, **identity, 'completion': str(completion), 'complete_sha256': finished}
            forecast.write_json(path, clearance)
            self.assertEqual(forecast.read_clearance(path, identity), finished)
            for change in ({'complete_sha256': None}, {'complete_sha256': 'c' * 64}, {'completion': str(completion) + '.missing'}):
                forecast.write_json(path, clearance | change)
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'completed run'):
                    forecast.read_clearance(path, identity)
            for change in ({'synthetic': True}, {'source': {'commit': 'z'}}, {'known_answers': {}}):
                forecast.write_json(path, clearance | change)
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'different source'):
                    forecast.read_clearance(path, identity)

    def test_real_steps_reject_bundles_from_another_commit(self):
        current = {'source': {'commit': 'new'}, 'known_answers': {'S0': 'b'}, 'synthetic': False}
        inputs_used = {'input_source': {'history': 'invented'}}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            completion = root / 'complete.json'
            completion.write_text('{}')
            finished = forecast.digest(completion)

            def prepare(stale=None, **changes):
                identity = {**current, **inputs_used, 'placement_clearance': finished, 'july_ledger': forecast.LEDGER_SHA256,
                            'july_evidence': forecast.EVIDENCE_SHA256, **changes}
                clearance = {key: identity[key] for key in ('source', 'known_answers', 'synthetic')}
                forecast.write_json(root / 'clearance.json', clearance | {'completion': str(completion), 'complete_sha256': finished})
                for name in (*forecast.prepared_files((2022,), ('training', 'schedule', 'scores')), 'eligibility-audit.json'):
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    forecast.write_json(root / name, identity | (stale or {}))
                forecast.write_prepared(root, (2022,), identity)

            with patch('model.fits.provenance', return_value=current), patch('model.fits.run_fit') as run_fit:
                prepare()
                (root / 'eligibility-audit.json').unlink()
                forecast.verify_prepared(root, (2022,), ('training',), synthetic=False)
                for changes in ({'source': {'commit': 'old'}}, {'placement_clearance': 'd' * 64}, {'july_ledger': 'e' * 64}):
                    prepare(**changes)
                    for step in (lambda: forecast.fit(2022, root / '2022', synthetic=False),
                                 lambda: forecast.predict(root, (2022,), synthetic=False)):
                        with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, 'different source'):
                            step()
                prepare(stale={'source': {'commit': 'old'}})
                with self.assertRaisesRegex(ValueError, 'manifest has a different identity'):
                    forecast.fit(2022, root / '2022', synthetic=False)
                prepare()
                (root / '2022' / 'training-manifest.json').write_text('{}')
                with self.assertRaisesRegex(ValueError, 'Prepared file checksum'):
                    forecast.fit(2022, root / '2022', synthetic=False)
                run_fit.assert_not_called()

    def test_2025_full_fit_identity_rejects_changed_results_and_seed(self):
        from model import fits

        fixture = match(2024)
        membership = {(2024, club): 'Premier League' for club in (fixture.home, fixture.away)}
        outcomes = np.array([0], dtype=np.int32)
        identity = {'synthetic': True, 'seed': scoring.seed_words(1, 2024, 'full'), 'stream': 'full',
                    'final_season': 2024, 'shifts': {}, 'fixed_coordinates': None, 'keep_sha256': None,
                    'fixtures_sha256': sha256(json.dumps([asdict(fixture)], default=str).encode()).hexdigest(),
                    'membership_sha256': sha256(json.dumps(sorted(membership.items())).encode()).hexdigest(),
                    'outcomes_sha256': sha256(outcomes.astype('<i4').tobytes()).hexdigest()}
        metadata = {'identity': identity}
        with patch.object(fits, 'load_fit', return_value=(metadata, {})):
            self.assertEqual(forecast.verify_fit(None, 2025, (fixture,), outcomes, membership, True), (metadata, {}))
            with self.assertRaisesRegex(ValueError, 'do not match'):
                forecast.verify_fit(None, 2025, (fixture,), outcomes + 1, membership, True)
            identity['seed'] = scoring.seed_words(1, 2025, 'full')
            with self.assertRaisesRegex(ValueError, 'do not match'):
                forecast.verify_fit(None, 2025, (fixture,), outcomes, membership, True)

    def test_score_changes_leave_earlier_inputs_and_predictions_identical(self):
        from model import fits
        from model.sampler import CHAINS, DRAWS_PER_CHAIN

        training = (match(2020), match(2021))
        target = match(2022, away='ESP:d', competition='Europa League', divisions=('Premier League', 'La Liga'))
        divisions = {'ENG:a': 'Premier League', 'ENG:b': 'Premier League', 'ENG:c': 'Premier League',
                     'ESP:d': 'La Liga', 'ESP:e': 'La Liga', 'ESP:f': 'La Liga'}
        membership = {(year, club): division for year in (2020, 2021, 2022, 2023)
                      for club, division in divisions.items()}
        july = [{'origin': year, 'club': club, 'division': division} for (year, club), division in membership.items()
                if year > 2020]
        network = Network(training, membership, 2021)
        shape = (CHAINS, DRAWS_PER_CHAIN)
        states = np.full((*shape, len(network.index)), 0.5)
        coordinates = np.zeros((*shape, 5))
        next_target = replace(target, season=2023, day=date(2023, 9, 1))
        identity = {'synthetic': True, 'input_source': {'history': 'invented'}}

        def fake_fit(*args, output, **kwargs):
            self.assertEqual(len(args[0]), 2)
            self.assertEqual(args[3], 2021)
            self.assertEqual(kwargs['stream'], 'forecast')
            self.assertEqual(kwargs['seed_year'], 2022)
            self.assertFalse((output.parent / 'targets.json').exists())
            fits.save_archive(output, {'identity': {'state_keys': list(network.index)}},
                              chain_states=states, chain_coordinates=coordinates)

        with TemporaryDirectory() as tmp, patch.object(scoring, 'REFERENCES', 20):
            digests = []
            for label in range(2):
                folder = Path(tmp) / str(label)
                scores = folder / 'scores'
                scores.mkdir(parents=True)
                outcomes = {forecast.fixture_id(row): 0 for row in (*training, next_target)}
                outcomes[forecast.fixture_id(target)] = label
                forecast.write_bundle(folder, 2022, training, (target,), membership, july, outcomes, identity)
                forecast.write_bundle(folder, 2023, (*training, target), (next_target,), membership, july, outcomes, identity)
                forecast.write_json(folder / 'eligibility-audit.json', {})
                forecast.write_prepared(folder, (2022,), identity)
                schedule = folder / '2022' / 'targets.json'
                schedule.rename(folder / 'off-mount.json')
                with patch.object(fits, 'run_fit', side_effect=fake_fit):
                    forecast.fit(2022, folder / '2022', synthetic=True)
                (folder / 'off-mount.json').rename(schedule)
                with patch.object(forecast, 'outcomes_for', side_effect=AssertionError('opened scores before predict')):
                    with self.assertRaises(FileNotFoundError):
                        forecast.score(folder, (2022,), synthetic=True)
                scores.rename(folder / 'withheld')
                with (patch.object(forecast, 'verify_fit', side_effect=lambda path, *a: fits.load_archive(path)),
                      patch.object(fits, 'chain_diagnostics', return_value={})):
                    forecast.predict(folder, (2022,), synthetic=True)
                locked = folder / 'locked' / '2022'
                digests.append((forecast.digest(folder / '2022' / 'training.json'),
                                forecast.digest(locked / 'predictions.npz'),
                                forecast.digest(folder / '2023' / 'training.json')))
                with self.assertRaises(FileNotFoundError):
                    forecast.score(folder, (2022,), synthetic=True)
                (folder / 'withheld').rename(scores)
                forecast.score(folder, (2022,), synthetic=True)
                report = forecast.read_json(folder / 'results.json')
                self.assertEqual(report['calibration'][0]['kind'], 'uefa')
                self.assertEqual(report['checks']['calibration-uefa']['status'], 'review')
                self.assertIn(report['forecastStatus'], ('fail', 'review'))
                if label == 0:
                    first_score = report['scores'][0]['model']
                else:
                    second_score = report['scores'][0]['model']
                score_folder = scores / '2022'
                file = score_folder / 'outcomes.json'
                row = forecast.read_json(file)[0]
                file.write_text(file.read_text() + '\n')
                with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                    forecast.score(folder, (2022,), synthetic=True)
                forecast.write_json(file, [row, row])
                manifest = forecast.read_json(score_folder / 'manifest.json')
                manifest['files'] = forecast.hashes(score_folder, ('outcomes.json',))
                forecast.write_json(score_folder / 'manifest.json', manifest)
                with self.assertRaisesRegex(ValueError, 'Prepared file checksum'):
                    forecast.score(folder, (2022,), synthetic=True)
                with self.assertRaisesRegex(ValueError, 'Score keys must match'):
                    forecast.outcomes_for(folder, 2022, (target,), manifest['schedule'], True)
                (locked / 'thirds.json').write_text('{}')
                with patch.object(forecast, 'outcomes_for', side_effect=AssertionError('opened scores before seal check')):
                    with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                        forecast.score(folder, (2022,), synthetic=True)
            self.assertEqual(digests[0][:2], digests[1][:2])
            self.assertNotEqual(digests[0][2], digests[1][2])
            self.assertNotEqual(first_score, second_score)


class Benchmarks(unittest.TestCase):
    def test_same_day_elo_and_simultaneous_boundary(self):
        ratings = {'ENG:a': 1600.0, 'ENG:b': 1500.0, 'ENG:c': 1400.0, 'ENG:d': 1520.0, 'ENG:z': 1000.0}
        m1 = match(2021, venue='alternate host')
        m2 = match(2021, 'ENG:b', 'ENG:c', venue='relocated neutral')
        e1 = 1 / (1 + 10**(-160 / 400))
        e2 = 1 / (1 + 10**(-100 / 400))
        elo_day(ratings, [m1, m2], [0, 1])
        np.testing.assert_allclose([ratings['ENG:a'], ratings['ENG:b'], ratings['ENG:c']],
                                   [1600 + 20 * (1 - e1), 1500 - 20 * (1 - e1) + 20 * (0.5 - e2),
                                    1400 - 20 * (0.5 - e2)])
        before = ratings.copy()
        elo_boundary(ratings, {'ENG:a': 'top', 'ENG:b': 'top', 'ENG:c': 'second', 'ENG:d': 'second'},
                     {'ENG:a': 'second', 'ENG:c': 'top', 'ENG:d': 'second', 'ENG:z': 'top', 'ENG:e': 'second'})
        self.assertEqual(ratings['ENG:a'], before['ENG:a'])
        self.assertEqual(ratings['ENG:c'], before['ENG:c'])
        self.assertEqual(ratings['ENG:z'], before['ENG:b'])
        self.assertEqual(ratings['ENG:e'], (before['ENG:c'] + before['ENG:d']) / 2)

    def test_elo_calibration_uses_earlier_dated_july_tables(self):
        prior = match(2020, home='ENG:b', away='ENG:a')
        replay = match(2021)
        target = match(2022)
        membership = {(2020, club): 'Premier League' for club in ('ENG:a', 'ENG:b')}
        july = {year: {'ENG:a': 'Premier League', 'ENG:b': 'Premier League'} for year in (2021, 2022)}
        with patch('model.benchmarks.calibrate_elo', return_value=np.array([np.log(10), 0.55])) as calibrate:
            logs, details = elo_forecast([prior, replay], [0, 2], membership, july, 2022, [target])
            self.assertEqual(details['D:ENG']['rows'], 1)
            self.assertEqual(calibrate.call_args.args, ([-20 / 400], [2]))
        final_gap = (-20 + 40 * (0 - 1 / (1 + 10**(20 / 400)))) / 400
        np.testing.assert_allclose(logs[0], ordered_logs(np.log(10) * final_gap, 0.55))

    def test_elo_newton_finish_recovers_missed_gradient_and_matches_decimal_solution(self):
        generator = np.random.default_rng(62)
        gaps = generator.normal(0.15, 0.35, 400)
        outcomes = generator.choice(3, 400, p=(.34, .3, .36))
        with patch.object(benchmarks, 'finish_elo', wraps=benchmarks.finish_elo) as finish:
            actual = calibrate_elo(gaps, outcomes)
        objective, initial = finish.call_args.args
        self.assertGreater(np.max(np.abs(objective(initial)[1])), 1e-6)
        expected = decimal_calibration(gaps, outcomes)
        np.testing.assert_allclose(actual, expected, atol=2e-9, rtol=0)
        self.assertLessEqual(np.max(np.abs(objective(actual)[1])), 1e-6)

    def test_elo_newton_keeps_the_active_bound_and_empty_stratum(self):
        beta, threshold = calibrate_elo(np.zeros(24), np.zeros(24, dtype=int))
        self.assertAlmostEqual(beta, float(Decimal(10).ln()), places=12)
        self.assertEqual(threshold, 1e-6)
        np.testing.assert_array_equal(calibrate_elo([], []), [np.log(10), .55])

    def test_seed_root_and_name_words_are_registered(self):
        name = 'club:ENG:a'
        words = sha256(name.encode('utf-8')).digest()[:16]
        self.assertEqual(scoring.seed_words(2, 2022, name)[:3], [2026122602, 2, 2022])
        self.assertEqual(np.asarray(scoring.seed_words(2, 2022, name)[3:], dtype='<u4').tobytes(), words)

    def test_smoothing_neutral_symmetry_and_empty_stratum(self):
        domestic = match(2021, venue='home')
        neutral = replace(domestic, venue='relocated neutral')
        outside = match(2021, 'XX:i', 'XX:j', competition='Europa League', divisions=('', ''), venue='home')
        uefa = match(2022, away='ESP:d', competition='Europa League', divisions=('Premier League', 'La Liga'))
        logs, counts = base_rate_forecast([domestic, neutral, outside], [0, 2, 2], [domestic, neutral, uefa])
        np.testing.assert_allclose(np.exp(logs), [[0.6, 0.2, 0.2], [0.4, 0.2, 0.4], [1/3, 1/3, 1/3]])
        self.assertEqual(counts, {'D:ENG': [1, 0, 0], 'U': [0, 0, 0]})

    def test_log_of_probability_average_and_stable_triplets(self):
        logs = np.log([[0.1, 0.2, 0.7], [0.9, 0.01, 0.09]])
        self.assertAlmostEqual(-scoring.mixture_logs(logs)[0], -np.log(0.5))
        for gap, threshold in ((0, .55), (1.2, 2), (-500, 1e-10), (300, 50)):
            direct = ordered_logs(gap, threshold)
            expected = [expit(gap - threshold), expit(-gap + threshold) - expit(-gap - threshold),
                        expit(-gap - threshold)]
            self.assertTrue(np.isfinite(direct).all())
            np.testing.assert_allclose(np.exp(direct), expected, atol=1e-14)
            np.testing.assert_array_equal(direct, ordered_logs(-gap, threshold)[::-1])


def decimal_calibration(gaps, outcomes):
    """Independent score equations in Decimal, with finite differences for their Jacobian."""
    with localcontext() as context:
        context.prec = 60
        gaps = [Decimal(float(x)) for x in gaps]
        p = Decimal('0.5')
        step = Decimal('1e-16')

        def score(beta, threshold):
            gradient_beta = (beta - Decimal(10).ln()) / 4
            gradient_threshold = 4 * (threshold - Decimal('.55'))
            for x, y in zip(gaps, outcomes, strict=True):
                home = 1 / (1 + (threshold - beta * x).exp())
                away = 1 / (1 + (threshold + beta * x).exp())
                hp, ap = home * (1 - home), away * (1 - away)
                probability = (home, 1 - home - away, away)[y]
                gradient_beta -= x * (hp, ap - hp, -ap)[y] / probability
                gradient_threshold -= (-hp, hp + ap, -ap)[y] / probability
            return gradient_beta, gradient_threshold

        beta, threshold = Decimal('.3'), Decimal('.6')
        for _ in range(8):
            g, q = score(beta, threshold)
            if max(abs(g), abs(q)) <= Decimal('1e-36'):
                return float(beta), float(threshold)
            g_b, q_b = [(a - b) * p / step for a, b in zip(score(beta + step, threshold),
                                                          score(beta - step, threshold), strict=True)]
            g_t, q_t = [(a - b) * p / step for a, b in zip(score(beta, threshold + step),
                                                          score(beta, threshold - step), strict=True)]
            determinant = g_b * q_t - g_t * q_b
            beta -= (g * q_t - q * g_t) / determinant
            threshold -= (q * g_b - g * q_b) / determinant
    raise AssertionError('Independent Decimal solver did not converge')


class Forward(unittest.TestCase):
    def test_independent_residual_equations_and_venue_terms(self):
        top, second = 'Premier League', 'Championship'
        a, b, c, x, y, z = ('ENG:a', 'ENG:b', 'ENG:c', 'XX:x', 'XX:y', 'XX:z')
        historic = (match(2020, x, y, competition='Europa League', divisions=('', '')),
                    match(2021, z, y, competition='Europa League', divisions=('', '')))
        roster = {(2020, a): top, (2020, b): top, (2021, z): second, (2022, a): top, (2022, c): second}
        # z has an old outside spell, then joins the panel, then exits without a new outside state.
        historic = (replace(historic[1], season=2020, day=date(2020, 10, 1)), historic[0])
        network = Network(historic, roster, 2022)
        july = {a: second, b: top, c: second}
        target = match(2023, b, x, competition='Europa League', divisions=(top, ''), venue='nominal')
        future = (target, match(2023, x, b, competition='Europa League', divisions=('', top)),
                  match(2023, a, z, competition='Europa League', divisions=(second, ''), venue='alternate host'))
        states = np.linspace(-1.0, 1.0, len(network.index))[None, :]
        states[..., network.thresholds] = .4
        states[..., network.index['threshold', 'UEFA']] = .7
        coords = np.array([[.1, -.3, .4, .2, -.5]])
        innovations = {name: (index - 3) / 7 for index, name in enumerate(forecast.innovation_names(network, july, future))}
        calls = []

        def innovation(name):
            calls.append(name)
            return innovations[name]

        clubs, uefa = forecast.advance_draws(network, states, coords, july, future, innovation)
        self.assertCountEqual(calls, innovations.keys())
        extended = Network(historic + future, roster | {(2023, club): division for club, division in july.items()}, 2023)
        full_state = np.empty(len(extended.index))
        full_state[[extended.index[key] for key in network.index]] = states[0]
        sigma = .10 * np.exp(.6 * coords[0, 2])
        for division in (top, second):
            full_state[extended.index['division', 2023, division]] = (
                states[0, network.index['division', 2022, division]] + sigma * innovations['division:' + division])
        for club, rating in clubs.items():
            full_state[extended.index['club', 2023, club]] = rating[0]
        for club, deviation in uefa.items():
            full_state[extended.index['europe', club]] = deviation[0]
        matrix, mean, sd = extended.prior(coords[0])
        residuals = (matrix @ full_state - mean) / sd
        for club in clubs:
            self.assertAlmostEqual(residuals[extended.index['club', 2023, club]], innovations['club:' + club])
        for match_type in ('Premier League', 'FA Cup', 'Europa League'):
            row = replace(target, away=a, competition=match_type,
                          away_division=top if match_type == 'Premier League' else second)
            gap, threshold = forecast.match_terms([row, replace(row, venue='relocated neutral')], clubs, uefa, network, states)
            expected = clubs[b] - clubs[a] + (uefa[b] - uefa[a] if match_type == 'Europa League' else 0)
            home_group = 'UEFA' if match_type == 'Europa League' else 'ENG'
            np.testing.assert_allclose(gap, [[float(expected[0] + states[0, network.index['home', home_group]]),
                                             float(expected[0])]])
            np.testing.assert_allclose(threshold, .4 if match_type == 'Premier League' else .7)
        self.assertEqual(uefa[x][0], states[0, network.index['europe', x]])
        self.assertAlmostEqual(residuals[extended.index['europe', b]], innovations['uefa:' + b])
        self.assertEqual(target_class(replace(target, away_division=second)), None)

    def test_fixed_july_thirds_break_exact_ties_by_club_id(self):
        clubs = ('ENG:f', 'ENG:e', 'ENG:d', 'ENG:c', 'ENG:b')
        roster = dict.fromkeys(clubs, 'Premier League')
        strengths = {club: np.array([1.0, 1.0]) for club in clubs}
        thirds = forecast.july_thirds(roster, strengths, np.array([0.1, 0.3]), np.array([0.4, 0.6]))
        self.assertEqual({club: row['third'] for club, row in thirds.items()},
                         dict(zip(sorted(clubs), ('top', 'middle', 'middle', 'middle', 'bottom'), strict=True)))


class Scoring(unittest.TestCase):
    def test_ties_and_block_resampling(self):
        self.assertEqual(scoring.loss_gate(0, -1, 0)['status'], 'pass')
        self.assertEqual(scoring.loss_gate(-1, 0, 0)['status'], 'fail')
        self.assertEqual(scoring.loss_gate(-.01, -1, .01)['status'], 'review')
        self.assertEqual(scoring.loss_gate(.01, -1, .01)['status'], 'fail')
        a = match(2022, away='ESP:z', competition='Europa League', divisions=('Premier League', 'La Liga'))
        b = replace(a, home=a.away, away=a.home, home_division=a.away_division, away_division=a.home_division)
        c = replace(a, away='ITA:q', away_division='Serie A')
        sums, counts = scoring.block_totals([a, b, c], np.array([[1, 10], [3, 30], [7, 70]]))
        np.testing.assert_array_equal(sums, [[4, 40], [7, 70]])
        np.testing.assert_array_equal(counts, [2, 1])
        values = scoring.bootstrap_cell(sums, counts, np.random.default_rng(15), 100)
        np.testing.assert_allclose(sorted(set(values[:, 0])), [2, 11 / 3, 7])
        np.testing.assert_allclose(values[:, 1], 10 * values[:, 0])

    def test_calibration_against_full_two_fixture_enumeration(self):
        p = np.array([[[.8, .1, .1], [.7, .2, .1]], [[.1, .1, .8], [.1, .2, .7]]])
        home = np.array([[1, 0, 1], [1, 0, 0]], dtype=bool)
        away = np.array([[0, 1, 1], [0, 1, 0]], dtype=bool)
        means, variance = scoring.group_moments(p, home, away)
        weights, states = [], []
        for draw, left, right in product(range(2), range(3), range(3)):
            x, y = 1 - left / 2, 1 - right / 2
            weights.append(.5 * p[draw, 0, left] * p[draw, 1, right])
            states.append([x + y, 2 - x - y, 1])
        weights, states = np.array(weights), np.array(states)
        exact_mean = weights @ states
        # Shares from a same-third match cancel exactly, including a draw.
        exact_mean[2] = 1
        exact_var = weights @ (states - exact_mean)**2
        np.testing.assert_allclose(means.mean(axis=0), exact_mean)
        np.testing.assert_allclose(variance, exact_var)
        self.assertEqual(variance[2], 0)
        sim = scoring.simulate_shares(p, home, away, np.random.default_rng(1), np.random.default_rng(2), 20000, batch=64)
        same = scoring.simulate_shares(p, home, away, np.random.default_rng(1), np.random.default_rng(2), 20000, batch=512)
        np.testing.assert_array_equal(sim, same)
        np.testing.assert_array_equal(sim[:, 2], 1)
        np.testing.assert_allclose(np.cov(sim[:, :2].T, bias=True)[0, 1], -exact_var[0], atol=.02)
        observed_max = np.max(np.abs(scoring.standardized(sim[:, :2], exact_mean[:2], exact_var[:2])), axis=1)
        exact_max = np.max(np.abs(scoring.standardized(states[:, :2], exact_mean[:2], exact_var[:2])), axis=1)
        for value in set(exact_max):
            np.testing.assert_allclose((observed_max <= value).mean(), weights[exact_max <= value].sum(), atol=.02)

    def test_each_family_can_fail_alone_and_equality_passes(self):
        maxima = {family: np.ones(20) for family in ('U', 'D', 'C')}
        for failed in ('U', 'D', 'C', None):
            rows = [{'group': name, 'results': 1, 'standardized': 2 if family == failed and index == 0 else 1,
                     'reason': None} for family, names in scoring.FAMILIES.items() for index, name in enumerate(names)]
            families, cups = forecast.calibration_gates(rows, maxima)
            self.assertEqual([family for family, row in families.items() if row['status'] == 'fail'],
                             [] if failed is None else [failed])
            self.assertEqual(cups['Segunda']['status'], 'pass')
            self.assertEqual(cups['Championship']['status'], 'fail' if failed == 'C' else 'pass')

    def test_missing_cup_fixture_uses_one_row_limit_but_invalid_variance_cannot(self):
        count = np.ones(len(scoring.GROUPS), dtype=int)
        sums = np.ones((20, len(scoring.GROUPS)))
        mean, variance = np.zeros_like(count, dtype=float), np.ones_like(count, dtype=float)
        cup = scoring.GROUPS.index(('C', 'Championship'))
        uefa = scoring.GROUPS.index(('U', 'Ligue 1'))
        variance[cup], variance[uefa] = np.nan, 0
        self.assertTrue(np.isnan(scoring.reference_maxima(sums, mean, variance, count)['C']).all())
        count[cup] = 0
        maxima = scoring.reference_maxima(sums, mean, variance, count)
        np.testing.assert_array_equal(maxima['C'], 1)
        self.assertTrue(np.isnan(maxima['U']).all())
        rows = [{'group': name, 'results': int(count[index]), 'standardized': 1 if variance[index] == 1 else None,
                 'reason': 'unavailable' if variance[index] != 1 else None}
                for index, (_, name) in enumerate(scoring.GROUPS)]
        families, cups = forecast.calibration_gates(rows, maxima)
        self.assertEqual(families['U']['status'], 'review')
        self.assertEqual(cups['Championship']['status'], 'fail')
        self.assertEqual(cups['Segunda']['status'], 'pass')


if __name__ == '__main__':
    unittest.main()
