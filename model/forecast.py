"""Prepare, fit, lock and score the registered retrospective July forecasts."""

import argparse
from collections import Counter
from csv import DictReader
from dataclasses import asdict
from datetime import date, datetime, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
from time import monotonic

os.environ['OPENBLAS_NUM_THREADS'] = '3'

import numpy as np
from numpy.lib.format import open_memmap
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve_triangular
from scipy.special import expit

from model import inputs, scoring
from model.benchmarks import DIVISION_COUNTRY, SECOND_TIERS, base_rate_forecast, country, elo_forecast, ordered_logs, target_class
from model.inputs import CONTINENTAL, CROSS_TIER, Fixture
from model.strength import NEUTRAL, PRIOR_LOCATION, PRIOR_SCALE, Network
from model.summary import whole_rosters


PRIMARY_ORIGINS = (2022, 2023, 2024)
LEDGER = inputs.ROOT / 'july-rosters-v1'
LEDGER_SHA256 = '435d3be829ecbe963ee420a5037ae39e2ca50fb82705fee556ffd9731b2ad6e5'
EVIDENCE_SHA256 = '9089603311d629675d76cd7fdcd2a39010edd6ad504c4f2c5ea0dcf8cc90ff95'
REGULATION = {'home win': 0, 'draw': 1, 'away win': 2}
LABELS = {'cross': 'All cross-division matches', 'U': 'UEFA matches',
          'C': 'Domestic cup matches', 'D': 'League matches'}
METHODS = ('model', 'elo', 'baseRates')
LOCKED_ORIGIN = ('targets.json', 'thirds.json', 'predictions.npz', 'draw-logs.npy', 'reference-sums.npy',
                 'details.json')


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, data):
    temporary = path.with_name(path.name + '.partial')
    temporary.write_text(json.dumps(data, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')
    temporary.replace(path)


def hashes(folder, names):
    return {name: digest(folder / name) for name in names}


def verify(folder, recorded, names):
    if set(recorded) != set(names) or hashes(folder, names) != recorded:
        raise ValueError(f'Artifact checksum mismatch: {folder}')


def fixture_id(match):
    return json.dumps(match.key, default=str, ensure_ascii=True, separators=(',', ':'))


def source_key(row):
    return json.dumps([row[name] for name in ('date', 'competition', 'home', 'away')],
                      ensure_ascii=True, separators=(',', ':'))


def fixture_record(match):
    return {**asdict(match), 'day': match.day.isoformat(), 'id': fixture_id(match)}


def decode_fixtures(rows):
    matches = []
    ids = set()
    for row in rows:
        match = Fixture(**{key: date.fromisoformat(value) if key == 'day' else value
                           for key, value in row.items() if key != 'id'})
        key = fixture_id(match)
        if key in ids or row['id'] != key or match.home == match.away or match.venue not in inputs.VENUES:
            raise ValueError('Duplicate or invalid fixture in bundle')
        matches.append(match)
        ids.add(key)
    return tuple(matches)


def validate_match_roster(match, membership):
    for club, division in ((match.home, match.home_division), (match.away, match.away_division)):
        if membership.get((match.season, club), '') != division:
            raise ValueError(f'Fixture membership differs from the roster: {fixture_id(match)}')


def training_eligible(match):
    return match.phase == 'main' and (match.competition in CONTINENTAL or target_class(match) in {'C', 'D'})


def split_fixtures(historical, held_out, origin):
    cutoff = date(origin, 7, 1)
    training = tuple(sorted((match for match in historical if match.day < cutoff and training_eligible(match)),
                            key=lambda match: match.key))
    expected_scope = held_out if origin == 2025 else historical
    targets = tuple(sorted((match for match in expected_scope if match.season == origin and target_class(match)),
                           key=fixture_id))
    validate_split(training, targets, origin)
    return training, targets


def validate_split(training, targets, origin):
    cutoff = date(origin, 7, 1)
    if any(not training_eligible(match) or not 2020 <= match.season < origin
           or not date(match.season, 7, 1) <= match.day < min(cutoff, date(match.season + 1, 7, 1))
           for match in training):
        raise ValueError(f'Training fixture violates the {origin} cutoff')
    if any(match.season != origin or not cutoff <= match.day < date(origin + 1, 7, 1) or not target_class(match)
           for match in targets):
        raise ValueError(f'Invalid {origin} target fixture')
    train_ids = {fixture_id(match) for match in training}
    target_ids = [fixture_id(match) for match in targets]
    if len(train_ids) != len(training) or len(set(target_ids)) != len(targets) or train_ids.intersection(target_ids):
        raise ValueError('Training and target keys must be unique and disjoint')
    if target_ids != sorted(target_ids):
        raise ValueError('Target keys must be in lexical order')


def read_july(path):
    rows = []
    seen = set()
    with path.open(encoding='utf-8', newline='') as stream:
        reader = DictReader(stream)
        if reader.fieldnames != ['origin', 'division', 'club', 'source', 'source_date', 'note']:
            raise ValueError('Unexpected July roster ledger columns')
        for row in reader:
            year = int(row['origin'])
            key = year, row['club']
            source_date = date.fromisoformat(row['source_date'])
            if (year not in range(2021, 2026) or key in seen or row['division'] not in DIVISION_COUNTRY
                    or not row['club'] or not row['source']
                    or (source_date >= date(year, 7, 1) and not row['note'].strip())):
                raise ValueError(f'Missing, duplicate or uncorroborated July assignment: {key}')
            rows.append({**row, 'origin': year})
            seen.add(key)
    return rows


def verify_roster(rows, membership, origin):
    actual = {club: division for (year, club), division in membership.items() if year == origin}
    july = {row['club']: row['division'] for row in rows if row['origin'] == origin}
    if july != actual:
        missing = sorted(set(actual.items()) - set(july.items()))
        extra = sorted(set(july.items()) - set(actual.items()))
        raise ValueError(f'{origin} July roster mismatch. Missing: {missing}; extra: {extra}')
    return july


def schedule_only(origins):
    membership = inputs.roster_lookup(inputs.HISTORY_PATH / 'rosters.csv')
    historical = inputs.read_schedule(inputs.HISTORY_PATH / 'fixtures.csv', membership, range(2020, 2025))
    held_out = ()
    if 2025 in origins:
        membership.update(inputs.roster_lookup(inputs.TARGET_PATH / 'rosters.csv'))
        held_out = inputs.read_schedule(inputs.TARGET_PATH / 'schedule.csv', membership, {2025})
    return historical, held_out, membership


def verify_frozen_counts(historical, held_out, membership, splits):
    history = inputs.verify_manifest(inputs.HISTORY_PATH, inputs.HISTORY_MANIFEST, 'outputs', ('rosters.csv',))
    signed = history['selection_counts']
    if (len(historical) != signed['matches'] or sum(year < 2025 for year, _ in membership) != signed['club_seasons']
            or sum(map(training_eligible, historical)) != signed['without_qualifying']):
        raise ValueError('Historical counts differ from the frozen manifest')
    signed_main = history['without_qualifying_by_season']
    for origin, (training, targets) in splits.items():
        expected_training = sum(
            row['eligible_regular_season'] + row['uefa_main_matches'] + sum(row['cross_tier'].values())
            for year, row in signed_main.items() if int(year) < origin)
        if len(training) != expected_training:
            raise ValueError(f'{origin} training count differs from the frozen manifest')
        counts = Counter(map(target_class, targets))
        if origin < 2025:
            row = signed_main[str(origin)]
            expected = {'U': row['direct_uefa_matches'], 'C': sum(row['cross_tier'].values()),
                        'D': row['eligible_regular_season']}
            if counts != expected:
                raise ValueError(f'{origin} targets differ from the frozen manifest')
    if held_out:
        target = inputs.verify_manifest(inputs.TARGET_PATH, inputs.TARGET_MANIFEST, 'output_files',
                                        ('rosters.csv', 'schedule.csv'))
        all_counts = Counter(match.competition for match in held_out)
        if (target['training_manifest_sha256'] != inputs.HISTORY_MANIFEST or all_counts != target['matches_by_competition']
                or sum(year == 2025 for year, _ in membership) != target['club_count']):
            raise ValueError('2025 schedule or roster differs from the frozen manifest')
        if 2025 in splits:
            removed = [match for match in held_out if target_class(match) is None]
            # The historic target manifest still includes the two mislabeled qualifying legs.
            if (len(removed) != 2 or any(match.phase != 'qualifying' for match in removed)
                    or sum(map(training_eligible, held_out)) != len(splits[2025][1])):
                raise ValueError('Unexpected 2025 target selection')
    return history


def historical_results(selected):
    outcomes = {}
    for row in inputs.read_csv(inputs.HISTORY_PATH / 'fixtures.csv'):
        key = source_key(row)
        if key not in selected:
            continue
        if key in outcomes:
            raise ValueError('Duplicate historical source outcome')
        home, away = int(row['home_goals']), int(row['away_goals'])
        if min(home, away) < 0:
            raise ValueError('Negative goals in a historical source outcome')
        outcomes[key] = int(home == away) + 2 * int(home < away)
    if outcomes.keys() != selected:
        raise ValueError('Historical score keys do not equal selected fixture keys')
    return outcomes


def diagnostic_results(held_out):
    outcomes = {}
    for row in inputs.read_csv(inputs.TARGET_PATH / 'outcomes.csv'):
        key = source_key(row)
        if key in outcomes:
            raise ValueError('Duplicate 2025 source outcome')
        outcomes[key] = REGULATION[row['outcome']]
    if outcomes.keys() != {fixture_id(match) for match in held_out}:
        raise ValueError('2025 score keys do not equal the frozen schedule keys')
    return outcomes


def eligibility_audit(historical, held_out):
    exclusions = [{'id': source_key(row), 'season': int(row['season']), 'reason': row['exclusion']}
                  for row in inputs.read_csv(inputs.HISTORY_PATH / 'excluded.csv')]
    for match in historical + held_out:
        if match.phase != 'main':
            exclusions.append({'id': fixture_id(match), 'season': match.season, 'reason': 'qualifying phase'})
        elif match.season >= 2022 and match.competition in CONTINENTAL and target_class(match) is None:
            exclusions.append({'id': fixture_id(match), 'season': match.season,
                               'reason': 'outside or same division UEFA fixture, excluded from targets only'})
    return sorted(exclusions, key=lambda row: (row['season'], row['id'], row['reason']))


def synthetic_results(fixtures, membership):
    """Generate a coherent invented season sequence from the source network's prior."""
    fixtures = tuple(sorted(fixtures, key=fixture_id))
    network = Network(fixtures, membership, max(match.season for match in fixtures))
    truth_rng = scoring.rng(6, 0, 'forecast-truth')
    matrix, mean, scale = network.prior(truth_rng.normal(size=5))
    residual = truth_rng.normal(mean, scale)
    for index in network.thresholds:
        while residual[index] <= 0:
            residual[index] = truth_rng.normal(mean[index], scale[index])
    truth = spsolve_triangular(matrix, residual, lower=True, unit_diagonal=True)
    gap, threshold = network.design @ truth, truth[network.threshold_index]
    uniform = scoring.rng(6, 0, 'forecast-outcomes').random(len(fixtures))
    outcomes = np.where(uniform < expit(gap - threshold), 0, np.where(uniform < expit(gap + threshold), 1, 2))
    return {fixture_id(match): int(outcome) for match, outcome in zip(fixtures, outcomes, strict=True)}


def training_identity(identity):
    training = {key: value for key, value in identity.items() if key not in {'july_ledger', 'july_evidence'}}
    return training | {'input_source': {'history': identity['input_source']['history']}}


def write_bundle(root, origin, training, targets, membership, july, outcomes, identity):
    folder = root / str(origin)
    folder.mkdir()
    previous = [[year, club, division] for (year, club), division in sorted(membership.items()) if year < origin]
    training_rows = [{**fixture_record(match), 'outcome': outcomes[fixture_id(match)]} for match in training]
    write_json(folder / 'training.json', {'fixtures': training_rows, 'membership': previous})
    write_json(folder / 'targets.json', [fixture_record(match) for match in targets])
    write_json(folder / 'july.json', [row for row in july if 2021 <= row['origin'] <= origin])
    counts = dict(Counter(target_class(match) for match in targets))
    window = {'origin': origin, 'cutoff': date(origin, 7, 1).isoformat(), 'dateConvention': 'local civil completion date'}
    write_json(folder / 'training-manifest.json', {**training_identity(identity), **window, 'count': len(training),
                                                 'files': hashes(folder, ('training.json',))})
    write_json(folder / 'schedule-manifest.json', {**identity, **window, 'counts': counts,
                                                  'files': hashes(folder, ('targets.json', 'july.json'))})
    scores = root / 'scores' / str(origin)
    scores.mkdir()
    write_json(scores / 'outcomes.json', [[fixture_id(match), outcomes[fixture_id(match)]] for match in targets])
    write_json(scores / 'manifest.json', {'origin': origin, 'synthetic': identity['synthetic'],
                                          'schedule': digest(folder / 'schedule-manifest.json'),
                                          'files': hashes(scores, ('outcomes.json',))})


def read_clearance(path, identity):
    """Return the hash of the finished placement run. Neither file holds a placement result."""
    if path is None:
        raise ValueError('Real forecasts require the clearance written after placement finished')
    clearance = read_json(path)
    if clearance['synthetic'] or any(clearance[key] != identity[key] for key in ('source', 'known_answers')):
        raise ValueError('The placement clearance is for a different source or known-answer run')
    completion = Path(clearance['completion'])
    if not completion.is_file() or digest(completion) != clearance['complete_sha256']:
        raise ValueError('The placement clearance does not name a completed run')
    return clearance['complete_sha256']


def prepared_files(origins, kinds):
    paths = {'training': '{}/training-manifest.json', 'schedule': '{}/schedule-manifest.json', 'scores': 'scores/{}/manifest.json'}
    return [paths[kind].format(origin) for origin in origins for kind in kinds]


def write_prepared(root, origins, identity):
    names = [*prepared_files(origins, ('training', 'schedule', 'scores')), 'eligibility-audit.json']
    write_json(root / 'prepared.json', {'origins': origins, 'synthetic': identity['synthetic'], 'identity': identity,
                                        'files': hashes(root, names)})


def verify_prepared(root, origins, kinds, *, synthetic):
    """Check the manifests a step uses against the current source and clearance before it reads their bundles."""
    from model.fits import provenance

    prepared = read_json(root / 'prepared.json')
    identity = prepared['identity']
    if not set(origins) <= set(prepared['origins']) or prepared['synthetic'] != synthetic or identity['synthetic'] != synthetic:
        raise ValueError('Prepared scope and flags must match this command')
    if not synthetic:
        current = json.loads(json.dumps(provenance(synthetic=False)))
        current |= {'placement_clearance': read_clearance(root / 'clearance.json', current),
                    'july_ledger': LEDGER_SHA256, 'july_evidence': EVIDENCE_SHA256}
        if any(identity.get(key) != value for key, value in current.items()):
            raise ValueError('The prepared forecasts have a different source, environment, clearance or July ledger')
    # The audit lists later fixtures, so a step that reads only training must not open it.
    audit = ['eligibility-audit.json'] if 'schedule' in kinds else []
    for name in prepared_files(origins, kinds) + audit:
        if digest(root / name) != prepared['files'][name]:
            raise ValueError(f'Prepared file checksum mismatch: {name}')
    for kind, expected in (('training', training_identity(identity)), ('schedule', identity)):
        for name in prepared_files(origins, (kind,)) if kind in kinds else ():
            manifest = read_json(root / name)
            if any(manifest.get(key) != value for key, value in expected.items()):
                raise ValueError(f'Prepared manifest has a different identity: {name}')


def prepare(root, origins, *, synthetic, clearance=None):
    from model.fits import provenance

    identity = provenance(synthetic=synthetic)
    identity['input_source'] = {'history': inputs.HISTORY_MANIFEST}
    if 2025 in origins:
        identity['input_source']['target_2025'] = inputs.TARGET_MANIFEST
    historical, held_out, membership = schedule_only((2025,) if synthetic else origins)
    if synthetic:
        july = [{'origin': year, 'club': club, 'division': division, 'source': 'synthetic fixture-network substitute',
                 'source_date': date(year, 6, 30).isoformat(), 'note': ''}
                for (year, club), division in sorted(membership.items()) if 2021 <= year <= max(origins)]
        identity['july_ledger'] = 'synthetic fixture-network substitute'
    else:
        from model.placement import finished_run

        current = json.loads(json.dumps(identity))
        identity['placement_clearance'] = read_clearance(clearance, current)
        run = finished_run(Path(read_json(clearance)['completion']).parent)
        if any(run.get(key) != current[key] for key in ('synthetic', 'source', 'known_answers')):
            raise ValueError('The cleared placement run is for a different source or known-answer run')
        verify(LEDGER, {'rosters.csv': LEDGER_SHA256, 'README.md': EVIDENCE_SHA256}, ('rosters.csv', 'README.md'))
        july = read_july(LEDGER / 'rosters.csv')
        identity['july_ledger'], identity['july_evidence'] = LEDGER_SHA256, EVIDENCE_SHA256
        if 2025 in origins and not any(row['origin'] == 2025 for row in july):
            july.extend({'origin': year, 'club': club, 'division': division,
                         'source': 'frozen retrospective 2025 roster', 'source_date': '',
                         'note': 'No 2025 dated ledger. Diagnostic only.'}
                        for (year, club), division in sorted(membership.items()) if year == 2025)
    for year in range(2021, min(max(origins), 2024) + 1):
        verify_roster(july, membership, year)
    if 2025 in origins:
        verify_roster(july, membership, 2025)
    splits = {origin: split_fixtures(historical, held_out, origin) for origin in origins}
    history_manifest = verify_frozen_counts(historical, held_out, membership, splits)

    root.mkdir(parents=True)
    (root / 'scores').mkdir()
    if not synthetic:
        write_json(root / 'clearance.json', read_json(clearance))
    if synthetic:
        streams = {name: scoring.seed_words(6, 0, name) for name in ('forecast-truth', 'forecast-outcomes')}
        write_json(root / 'synthetic-streams.json', streams)
        # Both scopes use the same synthetic world, with only schedule columns from either freeze.
        world = tuple(match for match in historical + held_out if training_eligible(match))
        outcomes = synthetic_results(world, membership)
    else:
        inputs.verify_manifest(inputs.HISTORY_PATH, inputs.HISTORY_MANIFEST, 'outputs', ('fixtures.csv', 'excluded.csv'))
        identity['history_eligibility'] = history_manifest['eligibility']
        identity['history_audit_exclusions'] = history_manifest['selection_counts']['excluded_from_pilot_scope']
        selected = {fixture_id(match) for training, targets in splits.values()
                    for match in training + tuple(match for match in targets if match.season < 2025)}
        outcomes = historical_results(selected)
        if held_out:
            target_manifest = inputs.verify_manifest(inputs.TARGET_PATH, inputs.TARGET_MANIFEST, 'output_files',
                                                      ('rosters.csv', 'schedule.csv', 'outcomes.csv'))
            if target_manifest['training_manifest_sha256'] != inputs.HISTORY_MANIFEST:
                raise ValueError('2025 targets specify the wrong history freeze')
            outcomes.update(diagnostic_results(held_out))
    for origin, (training, targets) in splits.items():
        write_bundle(root, origin, training, targets, membership, july, outcomes, identity)
    audit = eligibility_audit(historical, held_out if 2025 in origins else ())
    write_json(root / 'eligibility-audit.json', audit)
    write_prepared(root, origins, identity)


def load_training(folder, origin):
    manifest = read_json(folder / 'training-manifest.json')
    verify(folder, manifest['files'], ('training.json',))
    training = read_json(folder / 'training.json')
    rows = training['fixtures']
    outcomes = [row.pop('outcome') for row in rows]
    if any(type(outcome) is not int or outcome not in (0, 1, 2) for outcome in outcomes):
        raise ValueError('Invalid training outcome code')
    fixtures = decode_fixtures(rows)
    validate_split(fixtures, (), origin)
    membership = {(year, club): division for year, club, division in training['membership']}
    if (len(membership) != len(training['membership']) or not all(2020 <= year < origin
            and division in DIVISION_COUNTRY for (year, _), division in membership.items())):
        raise ValueError('Duplicate or invalid historical roster entry')
    for match in fixtures:
        validate_match_roster(match, membership)
    if manifest['origin'] != origin or manifest['count'] != len(fixtures):
        raise ValueError('Invalid training manifest scope or count')
    return fixtures, np.asarray(outcomes, dtype=np.int32), membership, manifest


def load_schedule(folder, origin, training):
    manifest = read_json(folder / 'schedule-manifest.json')
    verify(folder, manifest['files'], ('targets.json', 'july.json'))
    targets = decode_fixtures(read_json(folder / 'targets.json'))
    validate_split(training, targets, origin)
    rows = read_json(folder / 'july.json')
    dated = {(row['origin'], row['club']): row['division'] for row in rows}
    july = {year: {club: division for (season, club), division in dated.items() if season == year}
            for year in range(2021, origin + 1)}
    for match in targets:
        validate_match_roster(match, dated)
    if (len(dated) != len(rows) or any(not 2021 <= row['origin'] <= origin for row in rows)
            or not all(july.values())
            or manifest['origin'] != origin or manifest['counts'] != Counter(map(target_class, targets))):
        raise ValueError('Invalid target manifest scope, roster or counts')
    return targets, july, manifest


def fit(origin, folder, *, synthetic, full_fit=None, worker=0):
    from model.fits import run_fit

    verify_prepared(folder.parent, (origin,), ('training',), synthetic=synthetic)
    fixtures, outcomes, membership, manifest = load_training(folder, origin)
    if manifest['synthetic'] != synthetic:
        raise ValueError('Training bundle has the wrong synthetic flag')
    output = folder / 'fit.npz'
    lock_path = folder / 'fit-lock.json'
    train_hash = digest(folder / 'training-manifest.json')
    if lock_path.exists() and read_json(lock_path) != {'archive': digest(output), 'train': train_hash}:
        raise ValueError('Existing fit checksum mismatch')
    if origin != 2025 and full_fit is not None:
        raise ValueError('Only the 2025 diagnostic can read a placement fit')
    if origin == 2025 and full_fit is not None:
        verify_fit(full_fit, origin, fixtures, outcomes, membership, synthetic)
        if not output.exists():
            temporary = output.with_suffix('.partial')
            shutil.copyfile(full_fit, temporary)
            temporary.replace(output)
        if digest(output) != digest(full_fit):
            raise ValueError('Existing diagnostic fit differs from the supplied full fit')
    elif origin == 2025 and not synthetic:
        raise ValueError('Supply the registered five-season primary placement archive with --full-fit')
    else:
        stream = 'full' if origin == 2025 else 'forecast'
        run_fit(fixtures, outcomes, membership, origin - 1, output=output,
                input_manifest=train_hash, stream=stream, seed_year=2024 if origin == 2025 else origin,
                synthetic=synthetic, worker=worker)
    write_json(lock_path, {'archive': digest(output), 'train': train_hash})


def verify_fit(path, origin, fixtures, outcomes, membership, synthetic):
    from model.fits import load_fit, provenance

    metadata, arrays = load_fit(path)
    name, year = ('full', 2024) if origin == 2025 else ('forecast', origin)
    expected = {'synthetic': synthetic, 'seed': scoring.seed_words(1, year, name), 'stream': name,
                'final_season': origin - 1, 'shifts': {}, 'fixed_coordinates': None, 'keep_sha256': None,
                'fixtures_sha256': sha256(json.dumps([asdict(match) for match in fixtures], default=str).encode()).hexdigest(),
                'membership_sha256': sha256(json.dumps(sorted(membership.items())).encode()).hexdigest(),
                'outcomes_sha256': sha256(outcomes.astype('<i4').tobytes()).hexdigest()}
    if any(metadata['identity'].get(key) != value for key, value in expected.items()):
        raise ValueError('Forecast fit inputs or settings do not match the registered primary fit')
    if origin == 2025 and not synthetic and metadata['identity'].get('input_manifest') != inputs.HISTORY_MANIFEST:
        raise ValueError('2025 requires the placement primary fit from the registered history freeze')
    if not synthetic:
        current = json.loads(json.dumps(provenance(synthetic=False)))
        for key in ('source', 'software', 'native', 'solver', 'known_answers'):
            if metadata['identity'].get(key) != current[key]:
                raise ValueError(f'Forecast fit differs from the registered {key}')
    return metadata, arrays


def innovation_names(network, july, targets):
    clubs = set(july) | {club for match in targets for club in (match.home, match.away)}
    europe = {club for match in targets if match.competition in CONTINENTAL for club in (match.home, match.away)}
    return sorted([*(f'division:{division}' for division in network.divisions),
                   *(f'club:{club}' for club in clubs),
                   *(f'uefa:{club}' for club in europe - set(network.european_clubs))])


def advance_draws(network, states, coordinates, july, targets, innovation):
    """Extend each joint draw by one year in the original residual coordinates."""
    previous = network.final_season
    old = lambda key: states[..., network.index[key]]
    hyper = PRIOR_LOCATION + PRIOR_SCALE * coordinates
    tau, sigma, tau_outside, kappa = np.moveaxis(np.exp(hyper[..., [0, 2, 3, 4]]), -1, 0)
    rho = expit(hyper[..., 1])
    previous_levels = {division: old(('division', previous, division)) for division in network.divisions}
    levels = {division: value + sigma * innovation(f'division:{division}')
              for division, value in previous_levels.items()}
    outside, entrant = old(('outside',)), old(('entrant',))
    last_outside = {}
    for season, club in network.club_seasons:
        if (season, club) in network.membership:
            last_outside.pop(club, None)
        else:
            last_outside[club] = season

    clubs = {}
    for name in innovation_names(network, july, targets):
        if not name.startswith('club:'):
            continue
        club = name.removeprefix('club:')
        z = innovation(name)
        if club in july:
            division = july[club]
            if (previous, club) in network.membership:
                mean = levels[division] + rho * (old(('club', previous, club)) - previous_levels[division])
                spread = tau * np.sqrt(1 - rho**2)
            else:
                mean, spread = levels[division] + entrant, tau
        elif club in last_outside:
            season = last_outside[club]
            retention = rho ** (previous + 1 - season)
            mean = outside + retention * (old(('club', season, club)) - outside)
            spread = tau_outside * np.sqrt(1 - retention**2)
        else:
            mean, spread = outside, tau_outside
        clubs[club] = mean + spread * z

    europe = {}
    for match in targets:
        if match.competition not in CONTINENTAL:
            continue
        for club in (match.home, match.away):
            if club not in europe:
                key = 'europe', club
                europe[club] = old(key) if key in network.index else kappa * innovation(f'uefa:{club}')
    return clubs, europe


def match_terms(fixtures, clubs, europe, network, states):
    gaps, thresholds = [], []
    for match in fixtures:
        international = match.competition in CONTINENTAL
        home_group = 'UEFA' if international else country(match)
        threshold_group = 'UEFA' if international or match.competition in CROSS_TIER else home_group
        gap = clubs[match.home] - clubs[match.away]
        if international:
            gap += europe[match.home] - europe[match.away]
        if match.venue not in NEUTRAL:
            gap += states[..., network.index['home', home_group]]
        gaps.append(gap)
        thresholds.append(states[..., network.index['threshold', threshold_group]])
    return np.stack(gaps, axis=-1), np.stack(thresholds, axis=-1)


def july_thirds(july, clubs, uefa_home, uefa_threshold):
    rosters = {division: sorted(club for club, label in july.items() if label == division)
               for division in sorted(set(july.values()))}
    figures = whole_rosters({division: np.column_stack([clubs[club] for club in roster])
                             for division, roster in rosters.items()}, uefa_home, uefa_threshold)
    thirds = {}
    for division, roster in rosters.items():
        means = figures[division].clubs.mean(axis=0)
        order = sorted(range(len(roster)), key=lambda index: (-means[index], roster[index]))
        size = len(roster) // 3
        for position, index in enumerate(order):
            name = 'top' if position < size else 'bottom' if position >= len(roster) - size else 'middle'
            thirds[roster[index]] = {'third': name, 'figure': float(means[index])}
    return thirds


def lead_predictions(output, origin, targets, july, network, states, coordinates):
    from model.fits import chain_diagnostics
    from model.sampler import KEEP_EVERY

    streams = innovation_names(network, july, targets)
    write_json(output / 'innovation-streams.json', {name: scoring.seed_words(2, origin, name) for name in streams})
    innovation = lambda name: scoring.rng(2, origin, name).standard_normal(states.shape[:2])
    clubs, europe = advance_draws(network, states, coordinates, july, targets, innovation)
    retain = lambda values: values[:, ::KEEP_EVERY].reshape(-1, *values.shape[2:])
    thirds = july_thirds(july, {club: retain(values) for club, values in clubs.items()},
                         retain(states[..., network.index['home', 'UEFA']]),
                         retain(states[..., network.index['threshold', 'UEFA']]))
    home, away = scoring.group_endpoints(targets, {club: row['third'] for club, row in thirds.items()})
    weights = csr_matrix(home[:, :scoring.MANDATORY].astype(float) - away[:, :scoring.MANDATORY])
    group_sums = np.broadcast_to(away[:, :scoring.MANDATORY].sum(axis=0), (*states.shape[:2], scoring.MANDATORY)).copy()
    group_sums = group_sums.astype(float)
    write_json(output / 'thirds.json', thirds)
    draw_logs = open_memmap(output / 'draw-logs.npy', mode='w+', dtype=np.float64,
                           shape=(len(retain(states[..., 0])), len(targets), 3))
    prediction = np.empty((len(targets), 3))
    for start in range(0, len(targets), 32):
        batch = slice(start, start + 32)
        gap, threshold = match_terms(targets[batch], clubs, europe, network, states)
        logs = ordered_logs(gap, threshold)
        conditional = np.exp(logs[..., 0]) + 0.5 * np.exp(logs[..., 1])
        contribution = conditional.reshape(-1, conditional.shape[-1]) @ weights[batch]
        group_sums += contribution.reshape(group_sums.shape)
        draw_logs[:, batch] = retain(logs)
        prediction[batch] = scoring.mixture_logs(draw_logs[:, batch])
    draw_logs.flush()

    counts = home.sum(axis=0) + away.sum(axis=0)
    quantities = {f'{family}:{name}': group_sums[..., index] / counts[index]
                  for index, (family, name) in enumerate(scoring.GROUPS[:scoring.MANDATORY]) if counts[index]}
    constants = [name for name, values in quantities.items() if np.all(values == values.flat[0])]
    active = set(quantities) - set(constants)
    diagnostics = (chain_diagnostics(quantities, constants=constants) if active else
                   {name: {'status': 'constant'} for name in constants})
    for index, (family, name) in enumerate(scoring.GROUPS[:scoring.MANDATORY]):
        if not counts[index]:
            diagnostics[f'{family}:{name}'] = {'status': 'untested', 'reason': 'no endpoints at this origin'}
    if any(row['status'] == 'fail' for row in diagnostics.values()):
        failed = {name: row for name, row in diagnostics.items() if row['status'] == 'fail'}
        raise ValueError(f'{origin} forecast share diagnostics require review: {json.dumps(failed)}')
    return draw_logs, prediction, home, away, diagnostics


def predict_origin(root, output, origin, synthetic):
    folder = root / str(origin)
    started = monotonic()
    training, outcomes, membership, train = load_training(folder, origin)
    targets, july, schedule = load_schedule(folder, origin, training)
    if train['synthetic'] != synthetic or schedule['synthetic'] != synthetic:
        raise ValueError('Forecast bundle has the wrong synthetic flag')
    for year in range(2021, origin):
        verify_roster([{'origin': year, 'club': club, 'division': division} for club, division in july[year].items()],
                      membership, year)
    archive = folder / 'fit.npz'
    lock = read_json(folder / 'fit-lock.json')
    if lock != {'archive': digest(archive), 'train': digest(folder / 'training-manifest.json')}:
        raise ValueError('Fit checksum mismatch')
    metadata, arrays = verify_fit(archive, origin, training, outcomes, membership, synthetic)
    network = Network(training, membership, origin - 1)
    if metadata['identity']['state_keys'] != [list(key) for key in network.index]:
        raise ValueError('Fit state keys do not match the training network')
    states, coordinates = arrays['chain_states'], arrays['chain_coordinates']
    output.mkdir()
    draw_logs, lead, home, away, diagnostics = lead_predictions(output, origin, targets, july[origin], network,
                                                               states, coordinates)
    elo, elo_details = elo_forecast(training, outcomes, membership, july, origin, targets)
    rates, rate_counts = base_rate_forecast(training, outcomes, targets)
    probabilities = np.exp(draw_logs)
    means, variance = scoring.group_moments(probabilities, home, away)
    counts = home.sum(axis=0) + away.sum(axis=0)
    mean = means.mean(axis=0)
    simulated = scoring.simulate_shares(probabilities, home, away, scoring.rng(5, origin, 'draw-selection'),
                                        scoring.rng(5, origin, 'categorical-outcomes'), scoring.REFERENCES)
    np.save(output / 'reference-sums.npy', simulated, allow_pickle=False)
    np.savez(output / 'predictions.npz', logs=np.stack((lead, elo, rates), axis=1), home=home, away=away,
             mean=mean, variance=variance, counts=counts)
    shutil.copyfile(folder / 'targets.json', output / 'targets.json')
    write_json(output / 'details.json', {'origin': origin, 'fit': metadata['identity'], 'fitLock': lock,
                                         'schedule': digest(folder / 'schedule-manifest.json'),
                                         'eloCalibration': elo_details, 'baseRateCounts': rate_counts,
                                         'diagnostics': diagnostics, 'counts': schedule['counts'],
                                         'extremeRows': dict(zip(METHODS, (np.any(
                                             np.stack((lead, elo, rates), axis=1) < np.log(1e-12), axis=-1
                                         ).sum(axis=0).tolist()), strict=True)),
                                         'seconds': monotonic() - started})
    return mean, variance, counts, simulated


def predict(root, origins, *, synthetic):
    locked, output = root / 'locked', root / 'locked.partial'
    if locked.exists():
        raise ValueError('These forecasts are already locked')
    verify_prepared(root, origins, ('training', 'schedule'), synthetic=synthetic)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    streams = {str(origin): {name: scoring.seed_words(5, origin, name)
                            for name in ('draw-selection', 'categorical-outcomes')} for origin in origins}
    streams['bootstrap'] = {str(origin): {kind: {str(purpose): scoring.seed_words(purpose, origin, kind)
                                                for purpose in (3, 4)} for kind in ('U', 'C')}
                            for origin in origins}
    write_json(output / 'streams.json', streams)
    moments = []
    origin_limits = {}
    for origin in origins:
        aggregate = predict_origin(root, output / str(origin), origin, synthetic)
        moments.append(aggregate)
        mean, variance, counts, simulated = aggregate
        origin_maxima = scoring.reference_maxima(simulated, mean, variance, counts)
        origin_limits[origin] = {family: scoring.reference_limit(values) for family, values in origin_maxima.items()}
    mean, variance, counts, simulated = (sum(values) for values in zip(*moments, strict=True))
    maxima = scoring.reference_maxima(simulated, mean, variance, counts)
    np.savez(output / 'reference.npz', mean=mean, variance=variance, counts=counts, **maxima)
    limits = {family: scoring.reference_limit(values) for family, values in maxima.items()}
    limits['cupRowsWithFixtures'] = [row for row in SECOND_TIERS if counts[scoring.GROUPS.index(('C', row))]]
    limits['perOriginDescriptive'] = origin_limits
    write_json(output / 'limits.json', limits)
    names = [f'{origin}/{name}' for origin in origins for name in (*LOCKED_ORIGIN, 'innovation-streams.json')]
    names += ['streams.json', 'reference.npz', 'limits.json']
    write_json(output / 'seal.json', {'origins': origins, 'synthetic': synthetic, 'files': hashes(output, names),
                                      'prepared': digest(root / 'prepared.json'),
                                      'created': datetime.now(timezone.utc).isoformat()})
    output.replace(locked)


def outcomes_for(root, origin, targets, schedule, synthetic):
    folder = root / 'scores' / str(origin)
    manifest = read_json(folder / 'manifest.json')
    if (manifest['origin'] != origin or manifest['synthetic'] != synthetic or manifest['schedule'] != schedule):
        raise ValueError('Score manifest does not match the locked forecast')
    verify(folder, manifest['files'], ('outcomes.json',))
    pairs = read_json(folder / 'outcomes.json')
    if (any(type(value) is not int or value not in (0, 1, 2) for _, value in pairs)
            or [key for key, _ in pairs] != [fixture_id(match) for match in targets]):
        raise ValueError('Score keys must match the locked schedule exactly')
    return np.asarray([value for _, value in pairs], dtype=int)


def loss_summary(label, losses, mask):
    values = losses[mask]
    return {'group': label, 'matches': len(values), **{
        name: float(values[:, index].mean()) if len(values) else None for index, name in enumerate(METHODS)}}


def calibration_gates(rows, maxima):
    groups = {family: [rows[scoring.GROUPS.index((family, name))] for name in names]
              for family, names in scoring.FAMILIES.items()}
    families = {family: scoring.family_gate([row for row in members if family != 'C' or row['results']], maxima[family])
                for family, members in groups.items()}
    cup = {}
    for row in groups['C']:
        limit = families['C']['limit']
        value = row['standardized']
        status = 'review'
        if not row['results']:
            status = 'fail'
        elif limit is not None and value is not None:
            status = 'fail' if abs(value) > limit else 'pass'
        cup[row['group']] = {'status': status, 'standardized': value, 'limit': limit,
                             'reason': row['reason'] or ('common limit unavailable' if limit is None else None)}
    return families, cup


def score(root, origins, *, synthetic):
    output = root / 'locked'
    seal = read_json(output / 'seal.json')
    if seal['origins'] != list(origins) or seal['synthetic'] != synthetic or seal['prepared'] != digest(root / 'prepared.json'):
        raise ValueError('Forecast seal has the wrong scope')
    verify_prepared(root, origins, ('training', 'schedule', 'scores'), synthetic=synthetic)
    names = [f'{origin}/{name}' for origin in origins for name in (*LOCKED_ORIGIN, 'innovation-streams.json')]
    verify(output, seal['files'], [*names, 'reference.npz', 'limits.json', 'streams.json'])
    with np.load(output / 'reference.npz', allow_pickle=False) as reference:
        mean, variance = reference['mean'], reference['variance']
        maxima = {family: reference[family] for family in scoring.FAMILIES}
    cohorts = {}
    for origin in origins:
        folder = output / str(origin)
        targets = decode_fixtures(read_json(folder / 'targets.json'))
        details = read_json(folder / 'details.json')
        outcomes = outcomes_for(root, origin, targets, details['schedule'], synthetic)
        with np.load(folder / 'predictions.npz', allow_pickle=False) as arrays:
            cohorts[origin] = (targets, outcomes, *[arrays[key] for key in ('logs', 'home', 'away', 'mean', 'variance')])
    report = evaluate(output, cohorts, mean, variance, maxima)
    report['referenceLimits'] = read_json(output / 'limits.json')
    report.update(synthetic=synthetic, releaseDecisions=origins == PRIMARY_ORIGINS,
                  forecastSeal=digest(output / 'seal.json'))
    write_json(root / 'results.json', report)
    write_json(root / 'results.sha256.json', hashes(root, ('results.json',)))


def evaluate(output, cohorts, mean, variance, maxima):
    cells, season_losses, season_calibration, origin_mcse, season_reference = {}, {}, {}, {}, {}
    fixtures = []
    all_losses, all_classes, all_outcomes, all_home, all_away = [], [], [], [], []
    total = sum(target_class(match) in {'U', 'C'} for rows in cohorts.values() for match in rows[0])
    if not total:
        raise ValueError('The mandatory cross-division sample is empty')
    for origin, (targets, outcomes, logs, home, away, origin_mean, origin_variance) in cohorts.items():
        classes = np.array([target_class(match) for match in targets])
        cross = classes != 'D'
        losses = -logs[np.arange(len(targets)), :, outcomes]
        differences = losses[:, :1] - losses[:, 1:]
        for kind in ('U', 'C'):
            mask = classes == kind
            cells[origin, kind] = (tuple(match for match, keep in zip(targets, mask, strict=True) if keep), differences[mask])
        season_losses[origin] = {'scores': [loss_summary(LABELS[kind], losses, cross if kind == 'cross' else classes == kind)
                                            for kind in LABELS],
                                 'crossDifferences': differences[cross].mean(axis=0).tolist() if cross.any() else None}
        season_calibration[origin] = scoring.calibration_rows(targets, outcomes, home, away, origin_mean, origin_variance)
        simulated = np.load(output / str(origin) / 'reference-sums.npy', allow_pickle=False)
        origin_reference = scoring.reference_maxima(simulated, origin_mean, origin_variance,
                                                     home.sum(axis=0) + away.sum(axis=0))
        season_reference[origin], _ = calibration_gates(season_calibration[origin], origin_reference)
        draw_logs = np.load(output / str(origin) / 'draw-logs.npy', mmap_mode='r', allow_pickle=False)
        origin_mcse[origin] = scoring.loss_mcse(draw_logs, logs[:, 0], outcomes, cross, total)
        fixtures.extend(targets)
        all_losses.append(losses)
        all_classes.append(classes)
        all_outcomes.append(outcomes)
        all_home.append(home)
        all_away.append(away)
    losses, classes, outcomes, home, away = map(np.concatenate, (all_losses, all_classes, all_outcomes, all_home, all_away))
    cross = classes != 'D'
    scores = [loss_summary(LABELS[kind], losses, cross if kind == 'cross' else classes == kind) for kind in LABELS]
    pre_knockout = (classes == 'U') & np.array([scoring.round_label(match) in {'group', 'league'} for match in fixtures])
    for tier in SECOND_TIERS:
        mask = (classes == 'C') & np.asarray([tier in (match.home_division, match.away_division) for match in fixtures])
        scores.append({**loss_summary(f'{tier} cup matches', losses, mask), 'note': 'Reported only'})
    intervals = scoring.bootstrap(cells)
    point_differences = losses[:, :1] - losses[:, 1:]
    comparisons = {}
    for subset in ('cross', 'U', 'C'):
        mask = cross if subset == 'cross' else classes == subset
        if mask.any():
            comparisons[subset] = [{'against': name, 'value': float(point_differences[mask, index].mean()),
                                    **{label: bounds[index] for group, label, bounds in intervals if group == subset}}
                                   for index, name in enumerate(('Elo', 'Base rates'))]
    mcse = float(np.linalg.norm(list(origin_mcse.values())))
    elo, base = point_differences[cross].mean(axis=0)
    calibration = scoring.calibration_rows(fixtures, outcomes, home, away, mean, variance)
    families, cup = calibration_gates(calibration, maxima)
    per_benchmark = {}
    for name, value, strict in (('log-loss-elo', elo, False), ('log-loss-base-rates', base, True)):
        status = 'pass' if (value < 0 if strict else value <= 0) else 'fail'
        near_zero = mcse > 0 and abs(value) <= 2 * mcse
        per_benchmark[name] = {'status': 'review' if status == 'pass' and near_zero else status,
                               'observedStatus': status, 'value': float(value), 'mcse': mcse,
                               'nearZero': bool(near_zero)}
    checks = {**per_benchmark, 'calibration-uefa': families['U'], 'calibration-thirds': families['D']}
    statuses = {check['status'] for check in checks.values()}
    forecast_status = 'fail' if 'fail' in statuses else 'review' if 'review' in statuses else 'pass'
    repeated = []
    if len(cohorts) == 3:
        for index, row in enumerate(calibration[:scoring.MANDATORY]):
            residuals = [year[index]['observed'] - year[index]['expected'] for year in season_calibration.values()
                         if year[index]['results'] and year[index]['expected'] is not None]
            if len(residuals) == 3 and (min(residuals) > 0 or max(residuals) < 0):
                repeated.append({'group': row['group'], 'kind': row['kind'], 'residuals': residuals})
    leave_out = {}
    if len(cohorts) > 1:
        for origin in cohorts:
            remaining = [values for (year, _), (_, values) in cells.items() if year != origin]
            leave_out[origin] = np.concatenate(remaining).mean(axis=0).tolist()
    counts = [{'origin': year, 'class': kind, 'matches': len(targets), 'leaguePairs': len({tuple(sorted(
        (match.home_division, match.away_division))) for match in targets})}
              for (year, kind), (targets, _) in sorted(cells.items())]
    return {'seasons': [f'{year}/{(year + 1) % 100:02d}' for year in cohorts], 'scores': scores,
            'uefaWithoutKnockout': loss_summary('UEFA before knockouts', losses, pre_knockout),
            'differences': comparisons['cross'], 'differencesByClass': comparisons,
            'calibration': calibration[:scoring.MANDATORY], 'calibrationBySeason': season_calibration,
            'calibrationFamilies': families, 'descriptiveReferenceBySeason': season_reference,
            'repeatedSigns': repeated, 'scoresBySeason': season_losses,
            'leaveOneOriginOut': leave_out, 'bootstrapCells': counts, 'mcseByOrigin': origin_mcse,
            'pooledLossGate': scoring.loss_gate(elo, base, mcse), 'forecastStatus': forecast_status,
            'checks': checks, 'cupChecks': cup}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest='command', required=True)
    for command in (prepare, fit, predict, score):
        sub = subcommands.add_parser(command.__name__)
        sub.add_argument('directory', type=Path)
        sub.add_argument('--synthetic', action='store_true')
        sub.add_argument('--diagnostic-2025', action='store_true')
        if command is prepare:
            sub.add_argument('--clearance', type=Path, help='Written by model.placement --clear after a finished run')
        if command is fit:
            sub.add_argument('--full-fit', type=Path)
            sub.add_argument('--origin', type=int, choices=PRIMARY_ORIGINS)
            sub.add_argument('--worker', type=int, choices=(0, 1), default=0)
    args = parser.parse_args()
    origins = (2025,) if args.diagnostic_2025 else PRIMARY_ORIGINS
    root = args.directory / ('diagnostic-2025' if args.diagnostic_2025 else 'release')
    started = monotonic()
    if args.command == 'prepare':
        prepare(root, origins, synthetic=args.synthetic, clearance=args.clearance)
    elif args.command == 'fit':
        if args.full_fit is not None and not args.diagnostic_2025:
            parser.error('--full-fit is only for the separate 2025 diagnostic')
        origin = 2025 if args.diagnostic_2025 else args.origin
        if origin not in origins:
            parser.error('fit takes one --origin per process: 2022, 2023 or 2024')
        fit(origin, root / str(origin), synthetic=args.synthetic, full_fit=args.full_fit, worker=args.worker)
    elif args.command == 'predict':
        predict(root, origins, synthetic=args.synthetic)
    else:
        score(root, origins, synthetic=args.synthetic)
    print(f'{"SYNTHETIC " if args.synthetic else ""}{args.command}: {root} ({monotonic() - started:.2f} s)')


if __name__ == '__main__':
    main()
