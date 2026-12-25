"""Load the frozen European fixture network and cutoff-safe forecast splits."""

from collections import Counter
from csv import DictReader
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / '.pilot-local' / 'europe-history'
HISTORY_PATH = ROOT / 'development-v2'
TARGET_PATH = ROOT / 'development-targets-2025-v3'
HISTORY_MANIFEST = '9722cc05f1cb3bff1011a83c804d713c14402e7f5c48ae130e2cb63527e1b0be'
TARGET_MANIFEST = '44c4bac9f73cd5e6fe208669a2ed7fb8924019131100f589e1c3b1cc255c44f1'

SEASON_ORIGINS = (2022, 2023, 2024, 2025)
CONTINENTAL = frozenset(('Champions League', 'Europa League', 'Conference League'))
CROSS_TIER = frozenset(('FA Cup', 'EFL Cup', 'Copa del Rey'))
VENUES = frozenset(('nominal', 'home', 'alternate host', 'neutral', 'relocated neutral'))


@dataclass(frozen=True, slots=True)
class Fixture:
    season: int
    day: date
    competition: str
    stage: str
    home: str
    away: str
    home_division: str
    away_division: str
    venue: str
    phase: str

    @property
    def key(self):
        return self.day, self.competition, self.home, self.away


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        yield from DictReader(stream)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_manifest(folder, checksum, hashes_field, files):
    path = folder / 'manifest.json'
    if digest(path) != checksum:
        raise ValueError(f'Frozen manifest checksum mismatch: {path}')
    manifest = json.loads(path.read_text(encoding='utf-8'))
    for name in files:
        if digest(folder / name) != manifest[hashes_field][name]:
            raise ValueError(f'Input checksum mismatch: {folder / name}')
    return manifest


def roster_lookup(path):
    membership = {}
    for row in read_csv(path):
        key = int(row['season']), row['club']
        if key in membership:
            raise ValueError(f'Duplicate roster entry: {key}')
        membership[key] = row['division']
    return membership


def read_schedule(path, membership, seasons):
    fixtures = []
    seen = set()
    for row in read_csv(path):
        phase = row['phase']
        # The legacy 2025/26 holdout labels the Nice and Benfica qualifying legs as main.
        if row['competition'] in CONTINENTAL and 'qualifying' in row['stage'].casefold():
            phase = 'qualifying'
        fixture = Fixture(
            season=int(row['season']), day=date.fromisoformat(row['date']),
            competition=row['competition'], stage=row['stage'], home=row['home'], away=row['away'],
            home_division=row['home_div'], away_division=row['away_div'], venue=row['venue'], phase=phase,
        )
        if fixture.season not in seasons or not date(fixture.season, 7, 1) <= fixture.day < date(fixture.season + 1, 7, 1):
            raise ValueError(f'Fixture outside the declared seasons: {fixture.key}')
        if fixture.key in seen or fixture.home == fixture.away:
            raise ValueError(f'Duplicate or self fixture: {fixture.key}')
        if fixture.venue not in VENUES or row['phase'] not in {'main', 'qualifying'} or row.get('exclusion'):
            raise ValueError(f'Invalid or excluded fixture: {fixture.key}')
        divisions = (membership.get((fixture.season, fixture.home), ''), membership.get((fixture.season, fixture.away), ''))
        if divisions != (fixture.home_division, fixture.away_division):
            raise ValueError(f'Fixture membership differs from the season roster: {fixture.key}')
        seen.add(fixture.key)
        fixtures.append(fixture)
    return tuple(fixtures)


def load_history(history=HISTORY_PATH):
    manifest = verify_manifest(history, HISTORY_MANIFEST, 'outputs', ('rosters.csv', 'fixtures.csv'))
    membership = roster_lookup(history / 'rosters.csv')
    historical = read_schedule(history / 'fixtures.csv', membership, range(2020, 2025))
    counts = manifest['selection_counts']
    if (len(historical), len(membership)) != (counts['matches'], counts['club_seasons']):
        raise ValueError('Historical fixture or roster count differs from its manifest')
    return historical, membership


def load_network(history=HISTORY_PATH, target=TARGET_PATH):
    historical, membership = load_history(history)
    target_manifest = verify_manifest(target, TARGET_MANIFEST, 'output_files', ('rosters.csv', 'schedule.csv'))
    if target_manifest['training_manifest_sha256'] != HISTORY_MANIFEST:
        raise ValueError('Forecast targets were joined to a different historical freeze')

    target_membership = roster_lookup(target / 'rosters.csv')
    if membership.keys() & target_membership.keys():
        raise ValueError('Training and target rosters overlap by season and club')
    membership.update(target_membership)
    held_out = read_schedule(target / 'schedule.csv', membership, {2025})
    if Counter(match.competition for match in held_out) != target_manifest['matches_by_competition']:
        raise ValueError('Forecast target counts differ from their manifest')
    if len(target_membership) != target_manifest['club_count']:
        raise ValueError('Forecast roster count differs from its manifest')
    return historical, held_out, membership


def season_split(historical, held_out, origin, *, include_qualifying):
    if origin not in SEASON_ORIGINS:
        raise ValueError(f'Unsupported retrospective origin: {origin}')
    cutoff = date(origin, 7, 1)
    training = tuple(match for match in historical if match.day < cutoff
                     and (include_qualifying or match.phase == 'main'))
    candidates = held_out if origin == 2025 else historical
    # Use the same targets under both training windows and retain legacy qualifiers separately.
    evaluation = tuple(match for match in candidates if match.season == origin and match.phase == 'main' and (
        match.competition not in CONTINENTAL or match.home_division and match.away_division
        and match.home_division != match.away_division
    ))
    return training, evaluation


def main():
    historical, held_out, membership = load_network()
    qualifiers = sum(match.phase == 'qualifying' for match in held_out)
    print(f'{len(historical):,} historical fixtures; {len(held_out):,} 2025/26 fixtures ({qualifiers} qualifiers); '
          f'{len(membership):,} club-seasons')
    for season in SEASON_ORIGINS:
        training, targets = season_split(historical, held_out, season, include_qualifying=False)
        uefa = sum(match.competition in CONTINENTAL for match in targets)
        cups = sum(match.competition in CROSS_TIER for match in targets)
        print(f'{season}/{str(season + 1)[-2:]}: {len(training):,} training; '
              f'{uefa} direct UEFA, {cups} cross-tier cup, {len(targets) - uefa - cups:,} domestic targets')


if __name__ == '__main__':
    main()
