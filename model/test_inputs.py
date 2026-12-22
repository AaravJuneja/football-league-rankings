from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch

from model.inputs import HISTORY_MANIFEST, Fixture, load_history


class InputTests(unittest.TestCase):
    def test_load_history_reads_and_validates_only_the_historical_freeze(self):
        history = Path('/frozen/history')
        fixture = Fixture(2024, date(2024, 8, 1), 'Premier League', '', 'ENG:a', 'ENG:b',
                          'Premier League', 'Premier League', 'nominal', 'main')
        membership = {(2024, 'ENG:a'): 'Premier League', (2024, 'ENG:b'): 'Premier League'}
        manifest = {'selection_counts': {'matches': 1, 'club_seasons': 2}}
        with patch('model.inputs.verify_manifest', return_value=manifest) as verify, \
                patch('model.inputs.roster_lookup', return_value=membership) as roster, \
                patch('model.inputs.read_schedule', return_value=(fixture,)) as schedule:
            fixtures, loaded_membership = load_history(history)

        verify.assert_called_once_with(history, HISTORY_MANIFEST, 'outputs', ('rosters.csv', 'fixtures.csv'))
        roster.assert_called_once_with(history / 'rosters.csv')
        schedule.assert_called_once_with(history / 'fixtures.csv', membership, range(2020, 2025))
        self.assertEqual(fixtures, (fixture,))
        self.assertIs(loaded_membership, membership)


if __name__ == '__main__':
    unittest.main()
