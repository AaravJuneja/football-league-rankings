from copy import deepcopy
from datetime import date
from itertools import permutations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from . import export, fits, forecast
from .inputs import Fixture


SHOWN = {'log-loss-elo': ('0.000000', 'At most 0'), 'log-loss-base-rates': ('-0.100000', 'Below 0'),
         **{key: ('0.0000', 'At most 2.0000') for key in ('calibration-uefa', 'calibration-thirds')},
         'calibration-cup': ('0.0000', 'Absolute value at most 2.0000')}


def check(identifier, status='pass'):
    values = [{'label': 'Figure', 'value': SHOWN[identifier][0], 'limit': SHOWN[identifier][1]}] if identifier in SHOWN else []
    return {'id': identifier, 'name': identifier, 'status': status, 'summary': 'Invented check.', 'values': values}


def invented_world(synthetic=True):
    fixture = lambda day, comp, home, away, own, other, phase='main': Fixture(
        2024, date.fromisoformat(day), comp, 'Invented', home, away, own, other, 'nominal', phase)
    league = {'Bundesliga': ['bundesliga', 'Germany', 1, 3, 'Invented', 'https://example.com/bundesliga'],
              'Championship': ['championship', 'England', 2, 3, 'Invented', 'https://example.com/championship'],
              'Premier League': ['premier-league', 'England', 1, 3, 'Invented', 'https://example.com/premier-league'],
              'Segunda': ['segunda', 'Spain', 2, 3, 'Invented', 'https://example.com/segunda']}
    clubs = {name: [f'{row[0]}-{i}' for i in (1, 2, 3)] for name, row in league.items()}
    labels = {club: club.title() for squad in clubs.values() for club in squad}
    labels['bundesliga-1'] = 'Álpha'
    membership = {(2024, club): division for division, squad in clubs.items() for club in squad}
    membership[2023, 'bundesliga-1'] = 'Premier League'
    fixtures = [fixture('2024-08-10', name, home, away, name, name) for name, squad in clubs.items()
                for home, away in permutations(squad, 2)]
    fixtures.extend([
        fixture('2025-01-10', 'Champions League', 'bundesliga-1', 'premier-league-1', 'Bundesliga', 'Premier League'),
        fixture('2025-01-20', 'Champions League', 'bundesliga-2', 'premier-league-1', 'Bundesliga', 'Premier League'),
        fixture('2025-01-30', 'FA Cup', 'premier-league-1', 'championship-1', 'Premier League', 'Championship'),
        fixture('2025-02-01', 'Europa League', 'bundesliga-1', 'other', 'Bundesliga', ''),
        fixture('2025-03-09', 'Europa League', 'bundesliga-1', 'other', 'Bundesliga', '', 'qualifying'),
        fixture('2025-03-10', 'Europa League', 'bundesliga-1', 'bundesliga-2', 'Bundesliga', 'Bundesliga'),
    ])
    facts = {'divisions': league, 'clubs': labels, 'awards': [], 'adjustments': {}}
    tables = {name: {'status': 'withheld', 'reason': 'Reference not available.'} for name in league}
    sources = [export.source_credit('Invented source', 'https://example.com', 'Invented.', 'Invented data.')]
    context = (fixtures, membership, facts, export.build_evidence(fixtures, membership, facts), tables, sources)
    commit = 'a' * 40
    provenance = {'commit': commit, 'inputManifest': export.HISTORY_MANIFEST, 'status': 'pass', 'synthetic': synthetic}
    division_checks = {name: [check(identifier, 'fail' if name == 'Segunda' and identifier == 'direct-links' else 'pass')
                              for identifier in sorted(export.DIVISION_CHECKS)] for name in league}
    shared = np.array([[0.4, 0.5, 0.6]] * 20)
    own = np.array([[-0.2, 0., 0.1]] * 20)
    placement = {'metadata': {**provenance, 'draws': 20, 'computedOn': '2026-12-26'}, 'checks': [check('known-answers')],
                 'divisionChecks': division_checks, 'draws': {name: (squad, shared.copy(), own.copy()) for name, squad in clubs.items()}}
    scores = [{'group': group, 'matches': 20 if index == 0 else 10, 'model': 1., 'elo': 1., 'baseRates': 1.1}
              for index, group in enumerate(export.SCORE_GROUPS)]
    for row in scores[-2:]:
        row['note'] = 'Reported only'
        row['matches'] = 5
    calibration = [('third', third) for third in export.THIRDS]
    calibration.extend(('uefa' if row[2] == 1 else 'cup', name) for name, row in league.items())
    accuracy = {'seasons': export.SEASONS, 'scores': scores,
                'differences': [{'against': name, 'value': loss, 'byMatch': {'low': -0.3, 'high': 0.2},
                                 'byPairSeason': {'low': -0.25, 'high': 0.15}} for name, loss in [('Elo', 0.), ('Base rates', -0.1)]],
                'calibration': [{'group': group, 'kind': kind, 'results': 10, 'observed': 0.5, 'expected': 0.5,
                                 'standardized': 0.} for kind, group in calibration],
                'limits': {'uefa': 2., 'third': 2., 'cup': 2.}}
    untested = next(row for row in accuracy['calibration'] if row['group'] == 'Segunda')
    untested['reason'] = 'No positive predictive variance.'
    del untested['standardized']
    division_checks_untested = check('calibration-cup', 'review') | {'values': []}
    forecast = {'metadata': provenance, 'checks': [check(k) for k in sorted(export.RELEASE_CHECKS - {'known-answers'})],
                'divisionChecks': {'Championship': [check('calibration-cup')], 'Segunda': [division_checks_untested]},
                'accuracy': accuracy}
    return (commit, placement, forecast, *context)


class EvidenceTests(unittest.TestCase):
    def test_combines_link_classes_and_keeps_tied_clubs(self):
        _, _, _, fixtures, membership, facts, evidence, *_ = invented_world()
        export.audit_evidence(evidence, fixtures, membership, facts)
        germany = evidence['Bundesliga']
        self.assertEqual(germany['direct'], {'matches': 2, 'ownClubs': 2, 'latest': '2025-01-20'})
        self.assertEqual(germany['largest'], {'clubs': ['Álpha', 'Bundesliga-2'], 'matches': 1, 'share': 0.5})
        self.assertEqual(germany['outside'], 1)
        self.assertEqual(evidence['Championship']['opponents'], [{'name': 'Premier League', 'division': 'premier-league',
                                                                 'uefa': 0, 'cup': 1}])


class TableTests(unittest.TestCase):
    def setUp(self):
        self.clubs = ('a', 'b', 'c', 'd')
        self.facts = {'divisions': {name: [None] * 4 + ['Organizer', 'https://example.com']
                                   for name in ('Bundesliga', 'La Liga', 'Championship')}, 'awards': [], 'adjustments': {}}
        self.matches = [('a', 'b', 1, 0), ('b', 'a', 0, 0), ('a', 'c', 1, 0), ('c', 'a', 1, 0),
                        ('a', 'd', 0, 0), ('d', 'a', 0, 0), ('b', 'c', 10, 0), ('c', 'b', 0, 10),
                        ('b', 'd', 1, 0), ('d', 'b', 0, 10), ('c', 'd', 0, 1), ('d', 'c', 1, 0)]

    def test_head_to_head_changes_the_order(self):
        totals = export.tally(self.matches, self.clubs)
        self.assertEqual(totals['a']['points'] - totals['b']['points'], -4)
        totals['b']['points'] += -4
        self.assertEqual(export.table_order('La Liga', self.matches, totals)[:2], ['a', 'b'])
        self.assertEqual(export.table_order('Bundesliga', self.matches, totals)[:2], ['b', 'a'])

    def test_three_way_tie_restarts_on_the_remaining_two_clubs(self):
        matches = [('a', 'b', 4, 0), ('b', 'a', 0, 4), ('a', 'c', 1, 0), ('c', 'a', 8, 0),
                   ('b', 'c', 1, 0), ('c', 'b', 0, 0), ('a', 'd', 0, 0), ('d', 'a', 0, 0),
                   ('b', 'd', 3, 0), ('d', 'b', 3, 0), ('c', 'd', 0, 3), ('d', 'c', 3, 0)]
        totals = export.tally(matches, self.clubs)
        totals['a']['points'] = totals['b']['points'] = totals['c']['points'] = 20
        self.assertEqual(export.table_order('La Liga', matches, totals)[:3], ['a', 'b', 'c'])

    def test_award_and_deduction_verify_against_independent_expected_rows(self):
        self.facts['awards'] = [('Championship', '2024-10-01', 'b', 'd', 2, 0, 'Excluded.', 'Award.', 'https://example.com')]
        self.facts['adjustments'] = {'Championship': [('b', -2, 'Deduction.', 'https://example.com')]}
        matches = [row for row in self.matches if row[:2] != ('b', 'd')]
        expected = [(1, 'b', 6, 4, 1, 1, 32, 1, -2, 11), (2, 'a', 6, 2, 3, 1, 2, 1, 0, 9),
                    (3, 'd', 6, 2, 2, 2, 2, 12, 0, 8), (4, 'c', 6, 1, 0, 5, 1, 23, 0, 3)]
        row_fields = ('position', 'club', *export.TABLE_STATS, 'adjustment', 'points')
        reference = [dict(zip(row_fields, row, strict=True)) for row in expected]
        table = export.verify_table('Championship', self.clubs, matches, self.facts, reference)
        self.assertEqual(table['status'], 'verified')
        self.assertEqual(table['notes'], ['Award.', 'Deduction.'])
        reference[0]['goalsFor'] += 1
        self.assertEqual(export.verify_table('Championship', self.clubs, matches, self.facts, reference)['status'], 'withheld')
        self.assertEqual(export.verify_table('Championship', self.clubs, matches, self.facts, None)['status'], 'withheld')
        with self.assertRaisesRegex(ValueError, 'ordered fixture'):
            export.calculate_table('Championship', self.clubs, matches[:-1], self.facts)


class PublicationTests(unittest.TestCase):
    @unittest.skipUnless(forecast.LEDGER.is_dir(), 'The July ledger is local')
    def test_every_source_of_a_real_release_has_a_credit(self):
        facts = export.read_json(export.FACTS_PATH)
        july = [{**row, 'origin': int(row['origin'])} for row in export.read_csv(forecast.LEDGER / 'rosters.csv')]
        manifest = export.read_json(export.HISTORY_PATH / 'manifest.json')
        tables = {name: {'status': 'verified', 'source': {'name': row[4], 'url': row[5]}} for name, row in facts['divisions'].items()}
        with TemporaryDirectory() as directory:
            (Path(directory) / '2024').mkdir()
            (Path(directory) / '2024' / 'july.json').write_text(json.dumps(july))
            sources = export.credits(manifest, facts, tables, Path(directory))
        self.assertIn('Diario AS', {source['name'] for source in sources})

    def test_new_known_answer_runs_are_required_before_build(self):
        self.assertEqual(fits.KNOWN_ANSWERS.name, 'registered-hmc-20261226-network-v4')
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for scenario in ('S0', 'S2'):
                (root / scenario).mkdir()
                (root / scenario / 'worlds.jsonl').touch()
                export.write_json(root / scenario / 'run.json', {})
                export.write_json(root / scenario / 'summary.json', {'passed': True})
            with self.assertRaisesRegex(ValueError, 'S3 known-answer run is missing'):
                export.known_answer_check(root, [], synthetic=False)
            (root / 'S3').mkdir()
            (root / 'S3' / 'worlds.jsonl').touch()
            export.write_json(root / 'S3' / 'run.json', {})
            export.write_json(root / 'S3' / 'summary.json', {'passed': False})
            with self.assertRaisesRegex(ValueError, 'S3 known-answer gates did not pass'):
                export.known_answer_check(root, [], synthetic=False)
            self.assertEqual(export.known_answer_check(root, [], synthetic=True)['status'], 'review')

    def test_withheld_division_and_tied_draws(self):
        world = invented_world()
        document = export.assemble(*world, synthetic=True)
        self.assertEqual(document['kind'], 'example')
        by_id = {division['id']: division for division in document['divisions']}
        self.assertEqual(by_id['segunda']['state'], 'domestic')
        self.assertEqual(by_id['segunda']['figures']['scale'], 'own')
        self.assertNotIn('rank', by_id['segunda'])
        self.assertNotIn('whole', by_id['segunda']['figures'])
        self.assertEqual(by_id['bundesliga']['rank'], {'best': 1, 'worst': 1, 'of': 3})
        self.assertFalse(by_id['bundesliga']['clubs'][0]['newcomer'])
        self.assertTrue(by_id['bundesliga']['clubs'][1]['newcomer'])
        pair = next(pair for pair in document['pairs'] if pair['b'] == 'championship')
        self.assertEqual((pair['status'], pair['aAhead'], pair['bAhead']), ('not_separated', 0., 0.))
        withheld = [pair for pair in document['pairs'] if pair['b'] == 'segunda']
        self.assertEqual(len(withheld), 3)
        self.assertTrue(all(pair.keys() == {'a', 'b', 'status'} and pair['status'] == 'withheld' for pair in withheld))
        export.audit_figures(document, world[1]['draws'])

    def test_pair_threshold_counts_each_direction(self):
        a = np.array([1.] * 191 + [0.] * 9)
        b = np.zeros(200)
        pair, = export.pairs(('a', 'b'), {'a': a, 'b': b})
        self.assertEqual((pair['status'], pair['aAhead'], pair['bAhead']), ('a_stronger', 0.955, 0.))
        pair, = export.pairs(('a', 'b'), {'a': b, 'b': a})
        self.assertEqual((pair['status'], pair['aAhead'], pair['bAhead']), ('b_stronger', 0., 0.955))
        a[190] = 0.
        pair, = export.pairs(('a', 'b'), {'a': a, 'b': b})
        self.assertEqual(pair['status'], 'not_separated')

    def test_refuses_inputs_before_writing_a_release(self):
        with self.assertRaisesRegex(ValueError, 'Synthetic inputs'):
            export.assemble(*invented_world())
        for status in ('fail', 'review'):
            world = invented_world(synthetic=False)
            world[2]['metadata']['status'] = status
            with self.assertRaisesRegex(ValueError, 'incomplete or failed'):
                export.assemble(*world)
        world = invented_world(synthetic=False)
        world[2]['metadata']['commit'] = 'b' * 40
        with self.assertRaisesRegex(ValueError, 'different model commit'):
            export.assemble(*world)
        world = invented_world(synthetic=False)
        world[1]['draws'].pop('Championship')
        with self.assertRaisesRegex(ValueError, 'same divisions'):
            export.assemble(*world)

    def test_release_wide_required_checks_must_be_present_unique_and_pass(self):
        for problem in ('remove', 'repeat', 'fail', 'review'):
            world = invented_world(synthetic=False)
            checks = world[2]['checks']
            if problem == 'remove':
                checks.pop()
            elif problem == 'repeat':
                checks.append(checks[0])
            else:
                checks[0]['status'] = problem
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, 'checks'):
                export.assemble(*world)

    def test_placement_is_withheld_for_a_failed_cup_check(self):
        world = invented_world(synthetic=False)
        failed = world[2]['divisionChecks']['Championship'][0]
        failed['status'] = 'fail'
        with self.assertRaisesRegex(ValueError, 'Championship cup check disagrees'):
            export.assemble(*world)
        failed['values'][0]['value'] = '-2.0000'
        next(row for row in world[2]['accuracy']['calibration'] if row['group'] == 'Championship')['standardized'] = -2.00004
        document = export.assemble(*world)
        self.assertEqual(document['divisions'][1]['state'], 'domestic')
        self.assertIn('cup forecast check', document['divisions'][1]['reason'])
        self.assertEqual(document['divisions'][0]['rank']['of'], 2)

    def test_empty_calibration_exports_only_the_count_and_reason(self):
        world = invented_world()
        forecast, facts = world[2], world[5]
        accuracy = deepcopy(forecast['accuracy'])
        row = next(row for row in accuracy['calibration'] if row['group'] == 'Segunda')
        row.update(results=0, observed=None, expected=None, standardized=None, reason='No endpoints.')
        championship, segunda = accuracy['scores'][-2:]
        championship['matches'] += segunda['matches']
        segunda.update(matches=0, model=None, elo=None, baseRates=None)
        report = {**accuracy, 'synthetic': True, 'releaseDecisions': True,
                  'checks': {'log-loss-elo': {'status': 'pass', 'value': 0.},
                             'log-loss-base-rates': {'status': 'pass', 'value': -0.1},
                             'calibration-uefa': {'status': 'pass', 'limit': 2., 'observedMax': 0.},
                             'calibration-thirds': {'status': 'pass', 'limit': 2., 'observedMax': 0.}},
                  'cupChecks': {'Segunda': {'status': 'fail', 'limit': 2., 'standardized': None,
                                           'reason': 'No endpoints.'}}}
        adapted = export.adapt_forecast(report, world[0])['accuracy']
        empty = next(row for row in adapted['calibration'] if row['group'] == 'Segunda')
        self.assertEqual(empty, {'group': 'Segunda', 'kind': 'cup', 'results': 0, 'reason': 'No endpoints.'})
        export.validate_accuracy(adapted, facts)
        for field in ('observed', 'expected', 'standardized'):
            with self.subTest(figure=field):
                empty[field] = 0.
                with self.assertRaisesRegex(ValueError, 'Empty calibration group has figures'):
                    export.validate_accuracy(adapted, facts)
                del empty[field]
        del empty['reason']
        with self.assertRaisesRegex(ValueError, 'Expected nonempty text'):
            export.validate_accuracy(adapted, facts)

    def test_validator_rejects_tampering_and_accepts_untestable_calibration(self):
        world = invented_world(synthetic=False)
        document = export.assemble(*world)
        facts = world[5]
        export.validate(document, facts, expect_release=True)

        def untested(raw, kind, group):
            row = next(row for row in raw['accuracy']['calibration'] if (row['kind'], row['group']) == (kind, group))
            row.pop('standardized')
            row['reason'] = 'No positive predictive variance.'

        def residual(raw, kind, group, value, key):
            next(row for row in raw['accuracy']['calibration'] if (row['kind'], row['group']) == (kind, group))['standardized'] = value
            next(row for row in raw['checks'] if row['id'] == key)['values'][0]['value'] = f'{value:.4f}'

        for mutation in (
            lambda raw: raw.update(version=2),
            lambda raw: raw.update(kind='example'),
            lambda raw: raw.update(unknown=True),
            lambda raw: raw['divisions'][0]['checks'][0].update(status='review'),
            lambda raw: raw['divisions'][0]['checks'].pop(),
            lambda raw: raw['divisions'][0]['checks'].append(raw['divisions'][0]['checks'][0]),
            lambda raw: raw['pairs'][0].update(bAhead=0.98),
            lambda raw: raw['pairs'][-1].update(aAhead=0.03),
            lambda raw: raw['accuracy']['scores'].pop(),
            lambda raw: raw['accuracy']['scores'][-1].pop('note'),
            lambda raw: raw['accuracy']['calibration'][-1].pop('reason'),
            lambda raw: untested(raw, 'uefa', 'Bundesliga'),
            lambda raw: untested(raw, 'third', 'middle'),
            lambda raw: untested(raw, 'cup', 'Championship'),
            lambda raw: raw['accuracy']['calibration'][0].update(standardized=2.5),
            lambda raw: residual(raw, 'uefa', 'Bundesliga', 2.00004, 'calibration-uefa'),
            lambda raw: raw['accuracy']['limits'].update(uefa=1.9),
            lambda raw: raw['accuracy']['limits'].pop('third'),
            lambda raw: raw['accuracy']['limits'].pop('cup'),
            lambda raw: raw['divisions'][1]['checks'][-1]['values'][0].update(limit='Absolute value at most 3.0000'),
            lambda raw: raw['checks'][1]['values'].clear(),
            lambda raw: raw['divisions'][3]['checks'][-1].update(values=[{'label': 'Figure', 'value': '0.0000'}]),
            lambda raw: raw['divisions'][0]['checks'][-1].update(status='fail'),
            lambda raw: raw['divisions'][3].update(reason='Another reason.'),
        ):
            changed = deepcopy(document)
            mutation(changed)
            with self.assertRaises(ValueError):
                export.validate(changed, facts, expect_release=True)


if __name__ == '__main__':
    unittest.main()
