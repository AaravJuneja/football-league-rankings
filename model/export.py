"""Build and audit the Whole Table version 1 export."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date
from hashlib import sha256
from itertools import combinations, groupby, permutations
import json
from math import ceil, fsum
import os
from pathlib import Path
import re
from statistics import median, quantiles
from unicodedata import normalize
from urllib.parse import urlsplit

os.environ['OPENBLAS_NUM_THREADS'] = '3'

import numpy as np

from .inputs import CONTINENTAL, CROSS_TIER, HISTORY_MANIFEST, HISTORY_PATH, ROOT
from .inputs import digest, load_history, read_csv


SEASON = 2024
SEASONS = ['2022/23', '2023/24', '2024/25']
REFERENCE_PATH = ROOT / 'final-tables-2024'
FACTS_PATH = Path(__file__).with_name('release_facts.json')
TABLE_STATS = ('played', 'won', 'drawn', 'lost', 'goalsFor', 'goalsAgainst')
RELEASE_CHECKS = {'known-answers', 'log-loss-elo', 'log-loss-base-rates', 'calibration-uefa', 'calibration-thirds'}
DIVISION_CHECKS = {'starting-strength', 'direct-links', 'link-removal'}
THIRDS = ('top', 'middle', 'bottom')
SCORE_GROUPS = ('All cross-division matches', 'UEFA matches', 'Domestic cup matches', 'League matches',
                'Championship cup matches', 'Segunda cup matches')
PAIR_THRESHOLD = 0.955


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def alphabetical(name):
    return normalize('NFKD', name).encode('ascii', 'ignore').decode().casefold(), name


def club_id(key):
    return key.lower().replace(':', '-')


def rosters_for(membership, season):
    rosters = defaultdict(list)
    for (year, club), division in membership.items():
        if year == season:
            rosters[division].append(club)
    return rosters


def build_evidence(fixtures, membership, facts):
    divisions = facts['divisions']
    rosters = rosters_for(membership, SEASON)
    domestic = Counter()
    opponents = Counter()
    club_links = defaultdict(Counter)
    latest = {}
    outside = Counter()
    notes = defaultdict(list)
    for division, _, _, _, _, _, note, _, _ in facts['awards']:
        notes[division].append(note)
    for match in fixtures:
        if match.phase != 'main':
            continue
        if match.competition in divisions:
            if match.season == SEASON:
                domestic[match.competition] += 1
            continue
        uefa = match.competition in CONTINENTAL
        if not uefa and match.competition not in CROSS_TIER:
            raise ValueError(f'Unrecognized competition: {match.competition}')
        sides = ((match.home, match.home_division), (match.away, match.away_division))
        for (club, own), (_, other) in (sides, sides[::-1]):
            if not own or own == other:
                continue
            if not other:
                if uefa:
                    outside[own] += 1
                continue
            opponents[own, other, uefa] += 1
            club_links[own][club] += 1
            latest[own] = max(match.day, latest.get(own, match.day))

    result = {}
    for division, (_, _, _, size, _, _) in divisions.items():
        expected = size * (size - 1)
        if len(rosters[division]) != size or expected != domestic[division] + len(notes[division]):
            raise ValueError(f'{division} domestic fixtures or exclusions are incomplete')
        links = club_links[division]
        count = links.total()
        entry = {
            'domestic': {'expected': expected, 'used': domestic[division], 'notes': notes[division]},
            'window': {'from': '2020/21', 'to': '2024/25'},
            'direct': {'matches': count, 'ownClubs': len(links)},
            'opponents': [],
            'outside': outside[division],
        }
        for other in sorted(divisions, key=alphabetical):
            uefa, cup = (opponents[division, other, field] for field in (True, False))
            if uefa or cup:
                entry['opponents'].append({'name': other, 'division': divisions[other][0], 'uefa': uefa, 'cup': cup})
        if count:
            entry['direct']['latest'] = latest[division].isoformat()
            max_links = max(links.values())
            names = [facts['clubs'][club] for club, total in links.items() if total == max_links]
            entry['largest'] = {'clubs': sorted(names, key=alphabetical), 'matches': max_links, 'share': max_links / count}
        result[division] = entry
    return result


def audit_evidence(evidence, fixtures, membership, facts):
    divisions = facts['divisions']
    rosters = rosters_for(membership, SEASON)
    main = [match for match in fixtures if match.phase == 'main']
    for division, entry in evidence.items():
        domestic = {(match.home, match.away) for match in main if match.season == SEASON and match.competition == division}
        expected = set(permutations(rosters[division], 2))
        omitted = {(home, away) for name, _, home, away, *_ in facts['awards'] if name == division}
        links = [match for match in main if match.competition in CONTINENTAL | CROSS_TIER
                 and division in {match.home_division, match.away_division}]
        direct = [match for match in links if match.home_division and match.away_division
                  and match.home_division != match.away_division]
        clubs = [match.home if match.home_division == division else match.away for match in direct]
        assert expected - domestic == omitted and not domestic - expected, division
        assert (len(expected), len(domestic)) == (entry['domestic']['expected'], entry['domestic']['used']), division
        assert (len(direct), len(set(clubs))) == (entry['direct']['matches'], entry['direct']['ownClubs']), division
        assert sum(match.competition in CONTINENTAL and not (match.home_division and match.away_division)
                   for match in links) == entry['outside'], division
        actual = {row['name']: (row['uefa'], row['cup']) for row in entry['opponents']}
        for other in divisions.keys() - {division}:
            pair = [match for match in direct if other in {match.home_division, match.away_division}]
            assert actual.get(other, (0, 0)) == (sum(match.competition in CONTINENTAL for match in pair),
                                                 sum(match.competition in CROSS_TIER for match in pair)), division
        if direct:
            totals = {club: clubs.count(club) for club in set(clubs)}
            maximum = max(totals.values())
            names = {facts['clubs'][club] for club in totals if totals[club] == maximum}
            assert names == set(entry['largest']['clubs']) and maximum == entry['largest']['matches'], division
            assert maximum / len(direct) == entry['largest']['share'], division
            assert max(match.day.isoformat() for match in direct) == entry['direct']['latest'], division
        else:
            assert 'largest' not in entry and 'latest' not in entry['direct'], division


def historical_context():
    fixtures, membership = load_history()
    facts = read_json(FACTS_PATH)
    manifest = read_json(HISTORY_PATH / 'manifest.json')
    if digest(HISTORY_PATH / 'excluded.csv') != manifest['outputs']['excluded.csv']:
        raise ValueError('Frozen exclusion ledger does not match its manifest')
    omitted = {(r['competition'], r['date'], r['home'], r['away']) for r in read_csv(HISTORY_PATH / 'excluded.csv')
               if r['season'] == str(SEASON) and r['competition'] in facts['divisions']}
    if omitted != {tuple(award[:4]) for award in facts['awards']}:
        raise ValueError('Frozen 2024/25 domestic exclusions do not match the documented awards')
    evidence = build_evidence(fixtures, membership, facts)
    audit_evidence(evidence, fixtures, membership, facts)
    return fixtures, membership, facts, evidence, manifest


def tally(matches, clubs):
    totals = {club: Counter() for club in clubs}
    for home, away, hg, ag in matches:
        for club, scored, conceded in ((home, hg, ag), (away, ag, hg)):
            row = totals[club]
            row['played'] += 1
            row['won'] += scored > conceded
            row['drawn'] += scored == conceded
            row['lost'] += scored < conceded
            row['goalsFor'] += scored
            row['goalsAgainst'] += conceded
        totals[away]['awayGoals'] += ag
    for row in totals.values():
        row['difference'] = row['goalsFor'] - row['goalsAgainst']
        row['points'] = 3 * row['won'] + row['drawn']
    return totals


def ordered_groups(clubs, values, columns):
    def key(club):
        return tuple(values[club][column] for column in columns)
    return [list(group) for _, group in groupby(sorted(clubs, key=key, reverse=True), key=key)]


class UnresolvedOrder(ValueError):
    pass


def table_order(division, matches, totals):
    typical = ('difference', 'goalsFor')
    mini = ('points', 'difference', 'goalsFor', 'awayGoals')
    before, head_to_head, after = {
        'Bundesliga': (typical, ('difference', 'awayGoals'), ('awayGoals',)),
        'Championship': (typical, mini[:3], ('won', 'awayGoals')),
        'Eredivisie': (typical, mini, ()),
        'La Liga': ((), mini[:2], typical),
        'Ligue 1': (('difference',), mini, ('goalsFor', 'awayGoals')),
        'Premier League': (typical, ('points', 'awayGoals'), ()),
        'Primeira Liga': ((), mini[:2], ('difference', 'won', 'goalsFor')),
        'Segunda': ((), mini[:2], typical),
        'Serie A': ((), mini[:2], typical),
    }[division]

    def resolve(group):
        if len(group) == 1:
            return group
        subset = set(group)
        mutual = tally((match for match in matches if set(match[:2]) <= subset), group)
        if division in {'La Liga', 'Segunda'}:
            criteria = [(mutual, field) for field in (head_to_head if len(group) > 2 else ('difference',))]
            criteria += [(totals, field) for field in after]
            for values, field in criteria:
                parts = ordered_groups(group, values, (field,))
                if len(parts) > 1:
                    return [club for part in parts for club in resolve(part)]
        else:
            parts = ordered_groups(group, mutual, head_to_head)
            final = [part for tied in parts for part in ordered_groups(tied, totals, after)]
            if all(len(part) == 1 for part in final):
                return [part[0] for part in final]
        raise UnresolvedOrder('The recorded scores do not resolve a tie under the competition rules.')

    order = []
    if division == 'Serie A':
        for group in ordered_groups(totals, totals, ('points',)):
            if len(group) > 1 and (not order or len(order) < len(totals) - 3 < len(order) + len(group)):
                raise UnresolvedOrder('This Serie A tie requires a separate deciding match.')
            order.extend(group)
        order.clear()
    for group in ordered_groups(totals, totals, ('points', *before)):
        order.extend(resolve(group))
    return order


def calculate_table(division, roster, results, facts):
    matches = list(results)
    notes = []
    for name, _, home, away, hg, ag, _, note, _ in facts['awards']:
        if name == division:
            matches.append((home, away, hg, ag))
            notes.append(note)
    expected = set(permutations(roster, 2))
    if len(matches) != len(expected) or {row[:2] for row in matches} != expected:
        raise ValueError(f'{division} must have one result per ordered fixture')
    if any(type(score) is not int or score < 0 for row in matches for score in row[2:]):
        raise ValueError(f'{division} has an invalid score')
    totals = tally(matches, roster)
    for club, adjustment, note, _ in facts['adjustments'].get(division, []):
        totals[club]['points'] += adjustment
        totals[club]['adjustment'] = adjustment
        notes.append(note)
    ordered = table_order(division, matches, totals)
    fields = (*TABLE_STATS, 'adjustment', 'points')
    rows = [{'position': pos, 'club': club_id(club), **{field: totals[club][field] for field in fields}}
            for pos, club in enumerate(ordered, start=1)]
    return rows, notes


def verify_table(division, roster, results, facts, reference):
    if reference is None:
        return {'status': 'withheld', 'reason': 'We could not open a complete organizer record for this season.'}
    try:
        rows, notes = calculate_table(division, roster, results, facts)
    except UnresolvedOrder as error:
        return {'status': 'withheld', 'reason': str(error)}
    if rows != reference:
        return {'status': 'withheld', 'reason': 'The calculated table differs from the organizer’s final table.'}
    name, url = facts['divisions'][division][-2:]
    return {'status': 'verified', 'rows': rows, 'source': {'name': name, 'url': url}, 'notes': notes}


def real_tables(membership, facts, references):
    """Open the season's scores. Only a release build calls this, after the forecast checks."""
    if digest(HISTORY_PATH / 'manifest.json') != HISTORY_MANIFEST:
        raise ValueError('The standings input is not the frozen release history')
    manifest = read_json(HISTORY_PATH / 'manifest.json')
    path = HISTORY_PATH / 'fixtures.csv'
    if digest(path) != manifest['outputs']['fixtures.csv']:
        raise ValueError('The standings fixtures do not match the frozen manifest')
    results = defaultdict(list)
    for row in read_csv(path):
        if row['season'] == str(SEASON) and row['competition'] in facts['divisions'] and row['phase'] == 'main':
            results[row['competition']].append((row['home'], row['away'], int(row['home_goals']), int(row['away_goals'])))
    rosters = rosters_for(membership, SEASON)
    tables = {}
    for division, (identifier, *_) in facts['divisions'].items():
        path = references / f'{identifier}.json'
        reference = read_json(path) if path.is_file() and digest(path) == facts['referenceHashes'].get(identifier) else None
        tables[division] = verify_table(division, rosters[division], results[division], facts, reference)
    return tables


def estimate(values):
    low, value, high = np.quantile(values, (0.05, 0.5, 0.95), method='linear')
    return {'value': float(value), 'low': float(low), 'high': float(high)}


def figures(clubs, shared):
    size = clubs.shape[1]
    third = size // 3
    ordered = np.sort(clubs, axis=1)
    result = {
        'scale': 'shared' if shared else 'own',
        'top': estimate(ordered[:, -third:].mean(axis=1)),
        'middle': estimate(ordered[:, third:-third].mean(axis=1)),
        'bottom': estimate(ordered[:, :third].mean(axis=1)),
        'spread': estimate(np.ptp(clubs, axis=1)),
        'thirds': {'top': third, 'middle': size - 2 * third, 'bottom': third},
    }
    if shared:
        result.update(whole=estimate(clubs.mean(axis=1)), median=estimate(np.median(clubs, axis=1)))
    return result


def pair_status(a, b):
    if a >= PAIR_THRESHOLD:
        return 'a_stronger'
    if b >= PAIR_THRESHOLD:
        return 'b_stronger'
    return 'not_separated'


def pairs(identifiers, whole):
    for a, b in combinations(sorted(identifiers), 2):
        pair = {'a': a, 'b': b, 'status': 'withheld'}
        if a in whole and b in whole:
            gap = whole[a] - whole[b]
            ahead_a, ahead_b = float(np.mean(gap > 0)), float(np.mean(gap < 0))
            pair.update(status=pair_status(ahead_a, ahead_b), gap=estimate(gap), aAhead=ahead_a, bAhead=ahead_b)
        yield pair


def require(test, message):
    if not test:
        raise ValueError(message)


def check_ids(checks, required, *, passing=False):
    counts = Counter(check['id'] for check in checks)
    require(counts.keys() == required and all(n == 1 for n in counts.values()),
            f'Unexpected, missing or repeated checks: expected {sorted(required)}, got {dict(counts)}')
    if passing:
        failed = [check['id'] for check in checks if check['id'] in required and check['status'] != 'pass']
        require(not failed, f'Required checks did not pass: {", ".join(failed)}')


def division_check_ids(tier):
    return DIVISION_CHECKS | ({'calibration-cup'} if tier == 2 else set())


def compatible_run(metadata, commit, synthetic):
    require(metadata['synthetic'] is synthetic, 'Synthetic inputs require explicit example mode')
    require(metadata['commit'] == commit, 'Input run was made at a different model commit')
    if not synthetic:
        require(metadata['inputManifest'] == HISTORY_MANIFEST, 'Input run used a different historical freeze')
        require(metadata['status'] == 'pass', 'Input run is incomplete or failed')


def division_state(checks, direct):
    failures = {check['id'] for check in checks if check['status'] != 'pass'}
    if 'direct-links' in failures or not direct:
        return 'No eligible match directly linked this division to another division in the model.'
    if 'calibration-cup' in failures:
        return 'The cup forecast check did not clear this division for cross-division comparison.'
    if 'starting-strength' in failures:
        return 'The comparison did not clear the check for sensitivity to starting strengths.'
    if 'link-removal' in failures:
        return 'The comparison did not clear the checks that remove groups of linking matches.'
    return None


def assemble(commit, placement, forecast, fixtures, membership, facts, evidence, tables, sources, *, synthetic=False):
    pm, fm = placement['metadata'], forecast['metadata']
    compatible_run(pm, commit, synthetic)
    compatible_run(fm, commit, synthetic)
    require(pm['inputManifest'] == fm['inputManifest'], 'Placement and forecast input manifests differ')
    checks = placement['checks'] + forecast['checks']
    check_ids(checks, RELEASE_CHECKS, passing=not synthetic)
    divisions = []
    whole = {}
    rosters = rosters_for(membership, SEASON)
    last_roster = {club for (year, club) in membership if year == SEASON - 1}
    expected = set(facts['divisions'])
    require(expected == set(rosters) == set(placement['draws']) == set(placement['divisionChecks']),
            'The release rosters, draw archive and placement checks must cover the same divisions')
    require(set(forecast['divisionChecks']) == {name for name, data in facts['divisions'].items() if data[2] == 2},
            'Expected separate cup checks for both second tiers')
    draw_count = pm['draws']
    for name in sorted(expected, key=alphabetical):
        identifier, country, tier, size, *_ = facts['divisions'][name]
        draw_clubs, shared, own = placement['draws'][name]
        require(len(draw_clubs) == size and set(draw_clubs) == set(rosters[name]), f'{name} draw roster differs')
        require(shared.shape == own.shape == (draw_count, size) and np.isfinite(shared).all() and np.isfinite(own).all(),
                f'{name} has incomplete or invalid draws')
        division_checks = placement['divisionChecks'][name] + forecast['divisionChecks'].get(name, [])
        check_ids(division_checks, division_check_ids(tier))
        direct = evidence[name]['direct']['matches']
        reason = division_state(division_checks, direct)
        state = 'domestic' if reason else 'placed'
        draws = own if reason else shared
        if not reason:
            whole[identifier] = draws.mean(axis=1)
        division = {'id': identifier, 'name': name, 'country': country, 'tier': tier, 'state': state,
                    'figures': figures(draws, not reason), 'evidence': evidence[name], 'checks': division_checks,
                    'finalTable': tables[name]}
        if reason:
            division['reason'] = reason
        clubs = [{'id': club_id(club), 'name': facts['clubs'][club], 'estimate': estimate(series),
                  'newcomer': club not in last_roster} for club, series in zip(draw_clubs, draws.T, strict=True)]
        division['clubs'] = sorted(clubs, key=lambda club: alphabetical(club['name']))
        divisions.append(division)
    for division in divisions:
        identifier = division['id']
        if identifier in whole:
            rank = 1 + sum(values > whole[identifier] for values in whole.values())
            best, worst = np.quantile(rank, (0.05, 0.95), method='inverted_cdf')
            division['rank'] = {'best': int(best), 'worst': int(worst), 'of': len(whole)}
    days = [match.day for match in fixtures if match.phase == 'main']
    document = {
        'version': 1, 'kind': 'example' if synthetic else 'release', 'season': '2024/25',
        'inputsFrom': min(days).isoformat(), 'cutoff': max(days).isoformat(), 'computedOn': pm['computedOn'],
        'model': {'commit': commit, 'inputManifest': pm['inputManifest'], 'draws': draw_count},
        'divisions': divisions, 'pairs': list(pairs((row['id'] for row in divisions), whole)),
        'checks': checks, 'accuracy': forecast['accuracy'], 'sources': sources,
    }
    validate(document, facts, expect_release=not synthetic)
    return document


def fields(record, required, optional=''):
    required, optional = set(required.split()), set(optional.split())
    require(type(record) is dict and required <= record.keys() <= required | optional,
            f'Expected fields {sorted(required)} with optional {sorted(optional)}')
    require(all(value is not None for value in record.values()), 'Unavailable fields must be absent')


def strings(*values):
    require(all(isinstance(value, str) and value.strip() for value in values), 'Expected nonempty text')


def url(value):
    strings(value)
    parsed = urlsplit(value)
    require(parsed.scheme in {'http', 'https'} and bool(parsed.hostname), 'Expected an HTTP source URL')


def iso_day(value):
    strings(value)
    day = date.fromisoformat(value)
    require(day.isoformat() == value, 'Expected a YYYY-MM-DD date')
    return day


def count(number, minimum=0):
    require(type(number) is int and number >= minimum, 'Invalid count')


def numeric(value, lower=-np.inf, upper=np.inf):
    require(type(value) in (int, float) and np.isfinite(value) and lower <= value <= upper, 'Invalid figure')


def validate_estimate(record, lower, upper):
    fields(record, 'value low high')
    for key in ('low', 'value', 'high'):
        numeric(record[key], lower, upper)
    require(record['low'] <= record['value'] <= record['high'], 'Estimate is outside its range')


def validate_checks(checks, expected, *, passing):
    for check in checks:
        fields(check, 'id name status summary values')
        strings(check['id'], check['name'], check['summary'])
        require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', check['id']) is not None, 'Invalid check id')
        require(check['status'] in {'pass', 'fail', 'review'}, 'Unknown check status')
        for value in check['values']:
            fields(value, 'label value', 'limit')
            strings(*value.values())
    check_ids(checks, expected, passing=passing)


def validate_table(table, roster):
    require(table.get('status') in {'verified', 'withheld'}, 'Unknown final table status')
    if table['status'] == 'withheld':
        fields(table, 'status reason')
        strings(table['reason'])
        return
    fields(table, 'status rows source notes')
    fields(table['source'], 'name url')
    strings(*table['source'].values(), *table['notes'])
    url(table['source']['url'])
    require(len(table['rows']) == len(roster) == len({row['club'] for row in table['rows']})
            and {row['club'] for row in table['rows']} == roster, 'Final table roster differs')
    for position, row in enumerate(table['rows'], start=1):
        fields(row, 'position club played won drawn lost goalsFor goalsAgainst adjustment points')
        for key in TABLE_STATS:
            count(row[key])
        count(row['position'], 1)
        require(type(row['adjustment']) is int and type(row['points']) is int, 'Invalid table points')
        require(row['position'] == position and row['played'] == len(roster) * 2 - 2
                and row['played'] == row['won'] + row['drawn'] + row['lost']
                and row['points'] == 3 * row['won'] + row['drawn'] + row['adjustment'], 'Inconsistent table row')
    totals = {key: sum(row[key] for row in table['rows']) for key in TABLE_STATS}
    require(totals['won'] == totals['lost'] and totals['drawn'] % 2 == 0
            and totals['goalsFor'] == totals['goalsAgainst'], 'Inconsistent table totals')


def validate_evidence(evidence, size, starting, cutoff):
    fields(evidence, 'domestic window direct opponents outside', 'largest')
    domestic, direct = evidence['domestic'], evidence['direct']
    fields(domestic, 'expected used notes')
    fields(evidence['window'], 'from to')
    require(evidence['window'] == {'from': '2020/21', 'to': '2024/25'}, 'Incorrect evidence window')
    count(domestic['expected'])
    count(domestic['used'])
    strings(*domestic['notes'])
    require(domestic['expected'] == size * (size - 1) == domestic['used'] + len(domestic['notes']),
            'Inconsistent domestic fixture counts')
    count(evidence['outside'])
    fields(direct, 'matches ownClubs', 'latest')
    count(direct['matches'])
    count(direct['ownClubs'])
    total = 0
    for row in evidence['opponents']:
        fields(row, 'name division uefa cup')
        count(row['uefa'])
        count(row['cup'])
        require(row['uefa'] + row['cup'] > 0, 'A listed opponent has no direct matches')
        total += row['uefa'] + row['cup']
    require(total == direct['matches'] and direct['ownClubs'] <= total, 'Inconsistent direct matches')
    if total:
        require(direct['ownClubs'] > 0 and 'latest' in direct and 'largest' in evidence, 'Incomplete direct evidence')
        require(starting <= iso_day(direct['latest']) <= cutoff, 'Latest direct link is outside the fit window')
        largest = evidence['largest']
        fields(largest, 'clubs matches share')
        count(largest['matches'], 1)
        numeric(largest['share'], 0, 1)
        strings(*largest['clubs'])
        others = direct['ownClubs'] - len(largest['clubs'])
        remaining = total - largest['matches'] * len(largest['clubs'])
        require(0 < len(largest['clubs']) <= direct['ownClubs']
                and len(set(largest['clubs'])) == len(largest['clubs'])
                and others <= remaining <= others * (largest['matches'] - 1)
                and largest['share'] == largest['matches'] / total, 'Inconsistent largest-club evidence')
    else:
        require('latest' not in direct and 'largest' not in evidence, 'Direct evidence has no matches')


def validate_accuracy(accuracy, facts):
    fields(accuracy, 'seasons scores differences calibration limits')
    fields(accuracy['limits'], '', 'uefa third cup')
    for limit in accuracy['limits'].values():
        numeric(limit, 0)
    require(accuracy['seasons'] == SEASONS, 'Incorrect forecast origins')
    actual = Counter(row['group'] for row in accuracy['scores'])
    require(actual == Counter(SCORE_GROUPS), 'Missing or repeated log-loss groups')
    scores = {}
    for row in accuracy['scores']:
        fields(row, 'group matches', 'model elo baseRates note')
        count(row['matches'])
        if 'note' in row:
            strings(row['note'])
        if row['group'] in SCORE_GROUPS[-2:]:
            strings(row.get('note'))
        if row['matches']:
            for key in ('model', 'elo', 'baseRates'):
                numeric(row.get(key), 0)
        else:
            require(row['group'] in SCORE_GROUPS[-2:] and not {'model', 'elo', 'baseRates'} & row.keys(),
                    'An empty score group has fake or required figures')
        scores[row['group']] = row
    cross, uefa, cup, *_ = (scores[group] for group in SCORE_GROUPS)
    require(cross['matches'] == uefa['matches'] + cup['matches'], 'Cross-division forecast counts do not sum')
    require(cup['matches'] == sum(scores[group]['matches'] for group in SCORE_GROUPS[-2:]),
            'Second-tier cup counts do not sum to the cup sample')
    for key in ('model', 'elo', 'baseRates'):
        mean = (uefa[key] * uefa['matches'] + cup[key] * cup['matches']) / cross['matches']
        require(np.isclose(cross[key], mean, atol=1e-12, rtol=0), 'Cross-division forecast losses do not pool by match')
    require(Counter(row['against'] for row in accuracy['differences']) == Counter(('Elo', 'Base rates')),
            'Missing or repeated forecast benchmarks')
    for row in accuracy['differences']:
        fields(row, 'against value byMatch byPairSeason')
        numeric(row['value'])
        benchmark = 'elo' if row['against'] == 'Elo' else 'baseRates'
        require(np.isclose(row['value'], cross['model'] - cross[benchmark], atol=1e-12, rtol=0),
                'Forecast difference disagrees with the losses')
        for key in ('byMatch', 'byPairSeason'):
            bounds = row[key]
            fields(bounds, 'low high')
            numeric(bounds['low'])
            numeric(bounds['high'], bounds['low'])
    mandatory = {('third', third) for third in THIRDS}
    mandatory.update(('uefa' if values[2] == 1 else 'cup', name) for name, values in facts['divisions'].items())
    groups = Counter((row['kind'], row['group']) for row in accuracy['calibration'])
    require(groups.keys() == mandatory and all(n == 1 for n in groups.values()), 'Incorrect calibration groups')
    for row in accuracy['calibration']:
        fields(row, 'group kind results', 'observed expected standardized reason')
        require(row['kind'] in {'uefa', 'third', 'cup'}, 'Unknown calibration family')
        strings(row['group'])
        count(row['results'])
        if row['results']:
            numeric(row.get('observed'), 0, 1)
            numeric(row.get('expected'), 0, 1)
        else:
            require(not {'observed', 'expected', 'standardized'} & row.keys(), 'Empty calibration group has figures')
        if 'standardized' in row:
            numeric(row['standardized'])
            require('reason' not in row, 'Tested calibration row has a reason for omission')
        else:
            strings(row.get('reason'))


def shown(check, value, limit):
    row, = check['values'] if len(check['values']) == 1 else [{}]
    require((row.get('value'), row.get('limit')) == (value, limit), f"{check['id']} does not show the figures it tested")


def validate_gates(document, facts):
    """Require every passing forecast check and every placement to agree with the published figures."""
    checks = {check['id']: check for check in document['checks']}
    differences = {row['against']: row['value'] for row in document['accuracy']['differences']}
    require(differences['Elo'] <= 0 and differences['Base rates'] < 0, 'Log loss does not meet the release rule')
    for name, key, limit in (('Elo', 'log-loss-elo', 'At most 0'), ('Base rates', 'log-loss-base-rates', 'Below 0')):
        shown(checks[key], f'{differences[name]:.6f}', limit)
    limits = document['accuracy']['limits']
    residuals = {(row['kind'], row['group']): row.get('standardized') for row in document['accuracy']['calibration']}
    for kind, key in (('uefa', 'calibration-uefa'), ('third', 'calibration-thirds')):
        family = [value for (family, _), value in residuals.items() if family == kind]
        require(None not in family, f'{key} has an untested group')
        worst = max(map(abs, family))
        require(kind in limits and worst <= limits[kind], f'{key} exceeds its limit or has none')
        shown(checks[key], f'{worst:.4f}', f'At most {limits[kind]:.4f}')
    for division in document['divisions']:
        reason = division_state(division['checks'], division['evidence']['direct']['matches'])
        require((division['state'] == 'placed') == (reason is None) and division.get('reason') == reason,
                f"{division['name']} state disagrees with its checks")
        for check in division['checks']:
            if check['id'] != 'calibration-cup':
                continue
            residual = residuals['cup', division['name']]
            passed = residual is not None and 'cup' in limits and abs(residual) <= limits['cup']
            require((check['status'] == 'pass') == passed, f"{division['name']} cup check disagrees with its residual or limit")
            if residual is not None and 'cup' in limits:
                shown(check, f'{residual:.4f}', f"Absolute value at most {limits['cup']:.4f}")
            else:
                require(not check['values'], f"{division['name']} shows figures for an untested cup check")


def validate(document, facts, *, expect_release=False):
    fields(document, 'version kind season inputsFrom cutoff computedOn model divisions pairs checks accuracy sources')
    require(type(document['version']) is int and document['version'] == 1 and document['season'] == '2024/25',
            'Unknown export version or season')
    kind = document['kind']
    require(kind in {'release', 'example'} and (not expect_release or kind == 'release'), 'Expected a checked release')
    starting, cutoff, computed = (iso_day(document[field]) for field in ('inputsFrom', 'cutoff', 'computedOn'))
    require(starting <= cutoff <= computed, 'Export dates are in the wrong order')
    model = document['model']
    fields(model, 'commit inputManifest draws')
    count(model['draws'], 1)
    strings(model['commit'], model['inputManifest'])
    release = kind == 'release'
    if release:
        validate_gates(document, facts)
        require(re.fullmatch('[0-9a-f]{40}', model['commit']) is not None and model['inputManifest'] == HISTORY_MANIFEST,
                'Release provenance is invalid')
    validate_checks(document['checks'], RELEASE_CHECKS, passing=release)
    expected = facts['divisions']
    divisions = document['divisions']
    require([row['name'] for row in divisions] == sorted(expected, key=alphabetical), 'Incorrect division roster or order')
    placed = {row['id'] for row in divisions if row['state'] == 'placed'}
    clubs_seen = set()
    names_seen = set()
    all_opponents = {}
    for row in divisions:
        state = row['state']
        require(state in {'placed', 'domestic', 'not_rated'}, 'Unknown division state')
        extra = ('rank figures' if state == 'placed' else 'reason figures' if state == 'domestic' else 'reason')
        fields(row, f'id name country tier state clubs evidence checks finalTable {extra}')
        identifier, country, tier, size, *_ = expected[row['name']]
        require((row['id'], row['country'], row['tier']) == (identifier, country, tier), 'Division identity differs')
        validate_checks(row['checks'], division_check_ids(tier), passing=release and state == 'placed')
        validate_evidence(row['evidence'], size, starting, cutoff)
        opponents = row['evidence']['opponents']
        require([op['name'] for op in opponents] == sorted({op['name'] for op in opponents}, key=alphabetical),
                'Incorrect opponent roster or order')
        for opponent in opponents:
            other = opponent['name']
            require(other in expected and other != row['name'] and expected[other][0] == opponent['division'],
                    'Incorrect opponent identity')
            all_opponents[identifier, opponent['division']] = (opponent['uefa'], opponent['cup'])
        if state == 'placed':
            require(row['evidence']['direct']['matches'] > 0, 'Placed division has no direct match')
            rank = row['rank']
            fields(rank, 'best worst of')
            for value in rank.values():
                count(value, 1)
            require(1 <= rank['best'] <= rank['worst'] <= rank['of'] == len(placed), 'Invalid rank range')
        else:
            strings(row['reason'])
        roster = {club['id'] for club in row['clubs']}
        names = [club['name'] for club in row['clubs']]
        require(len(roster) == len(names) == len(set(names)) == size and names == sorted(names, key=alphabetical),
                'Incorrect club roster or order')
        require(not (clubs_seen & roster or names_seen & set(names)), 'Club names or ids are not unique')
        clubs_seen.update(roster)
        names_seen.update(names)
        rated = state != 'not_rated'
        minimum = -1 if state == 'domestic' else 0
        for club in row['clubs']:
            fields(club, 'id name newcomer estimate' if rated else 'id name newcomer')
            strings(club['name'])
            require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', club['id']) is not None, 'Invalid club id')
            require(type(club['newcomer']) is bool, 'Invalid club newcomer flag')
            if rated:
                validate_estimate(club['estimate'], minimum, 1)
        if rated:
            stats = row['figures']
            required = 'scale thirds top middle bottom spread'
            fields(stats, required + (' whole median' if state == 'placed' else ''))
            require(stats['scale'] == ('shared' if state == 'placed' else 'own'), 'Invalid scale')
            thirds = stats['thirds']
            fields(thirds, 'top middle bottom')
            third = size // 3
            require(thirds == {'top': third, 'middle': size - 2 * third, 'bottom': third}, 'Invalid third sizes')
            for key in stats.keys() - {'scale', 'thirds'}:
                validate_estimate(stats[key], 0 if key == 'spread' else minimum, 1)
        validate_table(row['finalTable'], roster)
    require(all(all_opponents.get((b, a)) == value for (a, b), value in all_opponents.items()),
            'Opponent match counts disagree between divisions')
    expected_pairs = set(combinations(sorted(row[0] for row in expected.values()), 2))
    actual_pairs = [(pair['a'], pair['b']) for pair in document['pairs']]
    require(len(actual_pairs) == len(expected_pairs) and set(actual_pairs) == expected_pairs, 'Pairs are missing or repeated')
    for pair in document['pairs']:
        if not {pair['a'], pair['b']} <= placed:
            fields(pair, 'a b status')
            require(pair['status'] == 'withheld', 'A pair involving an unplaced division must be withheld')
            continue
        fields(pair, 'a b status gap aAhead bAhead')
        validate_estimate(pair['gap'], -1, 1)
        a, b = pair['aAhead'], pair['bAhead']
        numeric(a, 0, 1)
        numeric(b, 0, 1)
        require(a + b <= 1 + 1e-12 and pair['status'] == pair_status(a, b), 'Invalid pair probabilities or decision')
    validate_accuracy(document['accuracy'], facts)
    require(document['sources'], 'Source credits are empty')
    for source in document['sources']:
        fields(source, 'name url credit use', 'licence licenceUrl')
        strings(*source.values())
        require(('licence' in source) == ('licenceUrl' in source), 'Licence credit is incomplete')
        url(source['url'])
        if 'licenceUrl' in source:
            url(source['licenceUrl'])


def checked_summary(identifier, name, record, summary, label, value_key, limit, digits):
    value = record[value_key]
    values = []
    if value is not None and limit is not None:
        values.append({'label': label, 'value': f'{value:.{digits}f}', 'limit': limit})
    elif record.get('reason'):
        summary += f" {record['reason'].rstrip('.').capitalize()}."
    return {'id': identifier, 'name': name, 'status': record['status'], 'summary': summary, 'values': values}


def known_answer_check(root, divisions, *, synthetic):
    if synthetic:
        return {'id': 'known-answers', 'name': 'Known-answer simulations', 'status': 'review',
                'summary': 'This example uses invented outcomes.', 'values': []}
    from .fits import known_answers

    results, _ = known_answers(root, divisions)
    values = [{'label': scenario, 'value': f"Passed, {result['worlds']} simulated worlds"} for scenario, result in results.items()]
    return {'id': 'known-answers', 'name': 'Known-answer simulations', 'status': 'pass',
            'summary': 'The model cleared the registered checks in three simulations with known strengths.', 'values': values}


def adapt_forecast(report, commit):
    checks = []
    for suffix, name, limit in (('elo', 'Elo', 'At most 0'), ('base-rates', 'base rates', 'Below 0')):
        identifier = f'log-loss-{suffix}'
        checks.append(checked_summary(identifier, f'Log loss versus {name}', report['checks'][identifier],
                                      'This compares mean log loss across all cross-division matches.',
                                      'Model minus benchmark', 'value', limit, 6))
    for suffix, name in (('uefa', 'UEFA calibration'), ('thirds', 'League thirds calibration')):
        identifier = f'calibration-{suffix}'
        record = report['checks'][identifier]
        limit = None if record['limit'] is None else f"At most {record['limit']:.4f}"
        checks.append(checked_summary(identifier, name, record,
                                      'The largest absolute residual is compared with the simulated family limit.',
                                      'Largest absolute residual', 'observedMax', limit, 4))
    cup = {}
    for name, record in report['cupChecks'].items():
        limit = None if record['limit'] is None else f"Absolute value at most {record['limit']:.4f}"
        cup[name] = [checked_summary('calibration-cup', 'Cup calibration', record,
                                      'The residual is compared with the simulated limit for the two second tiers.',
                                      'Standardized residual', 'standardized', limit, 4)]
    calibration = []
    for row in report['calibration']:
        record = {key: row[key] for key in ('group', 'kind', 'results', 'observed', 'expected', 'standardized')
                  if row[key] is not None}
        if 'standardized' not in record:
            record['reason'] = row['reason']
        calibration.append(record)
    cup_limits = {record['limit'] for record in report['cupChecks'].values()}
    require(len(cup_limits) == 1, 'The second tiers have different cup limits')
    limits = {'uefa': report['checks']['calibration-uefa']['limit'], 'third': report['checks']['calibration-thirds']['limit'],
              'cup': cup_limits.pop()}
    scores = [{key: value for key, value in row.items() if value is not None} for row in report['scores']]
    return {'metadata': {'synthetic': report['synthetic'], 'commit': commit, 'inputManifest': HISTORY_MANIFEST,
                         'status': 'pass' if report['releaseDecisions'] else 'fail'},
            'checks': checks, 'divisionChecks': cup,
            'accuracy': {'seasons': report['seasons'], 'scores': scores, 'differences': report['differences'],
                         'calibration': calibration,
                         'limits': {kind: limit for kind, limit in limits.items() if limit is not None}}}


def read_forecast(path, commit, *, synthetic, known_answers, completion):
    from . import forecast
    from .fits import load_fit

    root = path.parent
    report = read_json(path)
    require(path.name == 'results.json' and read_json(root / 'results.sha256.json') == {path.name: digest(path)},
            'Forecast score report failed its checksum')
    require(report['releaseDecisions'] is True and report['synthetic'] is synthetic, 'Wrong forecast scope')
    locked = root / 'locked'
    seal = read_json(locked / 'seal.json')
    origins = forecast.PRIMARY_ORIGINS
    require(seal['synthetic'] is synthetic and seal['origins'] == list(origins)
            and report['forecastSeal'] == digest(locked / 'seal.json'), 'Forecast lock differs from the score report')
    names = [f'{origin}/{name}' for origin in origins for name in (*forecast.LOCKED_ORIGIN, 'innovation-streams.json')]
    forecast.verify(locked, seal['files'], [*names, 'reference.npz', 'limits.json', 'streams.json'])
    require(seal['prepared'] == digest(root / 'prepared.json'), 'Forecast lock differs from the prepared bundles')
    forecast.verify_prepared(root, origins, ('training', 'schedule', 'scores'), synthetic=synthetic)
    for origin in origins:
        origin_path = root / str(origin)
        details = read_json(locked / str(origin) / 'details.json')
        fit = details['fit']
        training = read_json(origin_path / 'training-manifest.json')
        archive = origin_path / 'fit.npz'
        saved, _ = load_fit(archive)
        require(fit['synthetic'] is synthetic and fit['source']['commit'] == commit
                and (synthetic or fit['source']['working_tree_clean'] is True)
                and fit['final_season'] == origin - 1 and fit['input_manifest'] == digest(origin_path / 'training-manifest.json')
                and fit['seed'] == forecast.scoring.seed_words(1, origin, 'forecast')
                and training['synthetic'] is synthetic and training['input_source']['history'] == HISTORY_MANIFEST
                and saved['identity'] == fit and fit.get('known_answers') == known_answers
                and (synthetic or training['placement_clearance'] == completion)
                and details['fitLock'] == {'archive': digest(archive), 'train': fit['input_manifest']},
                f'Forecast fit provenance differs for {origin}')
        schedule = read_json(origin_path / 'schedule-manifest.json')
        require(details['origin'] == origin and schedule['synthetic'] is synthetic
                and schedule['input_source']['history'] == HISTORY_MANIFEST
                and details['schedule'] == digest(origin_path / 'schedule-manifest.json')
                and schedule['files']['targets.json'] == digest(locked / str(origin) / 'targets.json'),
                f'Forecast schedule provenance differs for {origin}')
        forecast.verify(origin_path, schedule['files'], ('targets.json', 'july.json'))
    audit_forecast(root, report, origins, synthetic=synthetic)
    return adapt_forecast(report, commit)


def read_placement(root, commit, fixtures, membership, facts, evidence, known_check, *, synthetic, known_answers):
    from . import placement
    from .fits import load_fit, read_metadata, seed_words
    from .strength import Network

    run = placement.finished_run(root)
    placement.verify_review(root)
    require(run['synthetic'] is synthetic and run['source']['commit'] == commit and run['input_manifest'] == HISTORY_MANIFEST
            and run.get('known_answers') == known_answers
            and (synthetic or run['source']['working_tree_clean'] is True), 'Placement run provenance differs')
    history = tuple(sorted(fixtures, key=placement.fixture_key))
    main = tuple(match for match in history if match.phase == 'main')
    extended = tuple(match for match in history if match.phase == 'main' or match.season == SEASON)
    names = sorted(facts['divisions'])
    ledger = read_json(root / 'cut-ledger.json')
    encoded = json.dumps(ledger, sort_keys=True).encode()
    require(sha256(encoded).hexdigest() == run['cut_ledger_sha256'], 'Placement schedule ledger failed its checksum')
    schedule, masks = placement.cut_ledger(main, names)
    schedule['qualifying_added'] = [placement.fixture_key(match) for match in extended if match.phase == 'qualifying']
    require(json.dumps(schedule, sort_keys=True) == json.dumps(ledger, sort_keys=True),
            'Placement cut ledger does not match the frozen schedule')
    plan = placement.fit_plan(names, ledger['cuts'])
    planned = {fit.key: fit for fit in plan}
    require(run['fit_order'] == [asdict(fit) for fit in plan] and len(run['selected']) == len(set(run['selected']))
            and set(run['selected']) <= planned.keys() and '1-full' in run['selected'], 'Invalid placement fit plan')
    if not synthetic:
        require(set(run['selected']) == planned.keys(), 'Incomplete placement fit plan')
    membership_hash = sha256(json.dumps(sorted(membership.items())).encode()).hexdigest()
    main_hash, extended_hash = (sha256(json.dumps([asdict(match) for match in sample], default=str).encode()).hexdigest()
                                for sample in (main, extended))
    main_network, extended_network = (Network(sample, membership, SEASON) for sample in (main, extended))
    primary_fit = root / '1-full.npz'
    with np.load(primary_fit, allow_pickle=False) as archive:
        mode = archive['map_center'].tolist()
    for key in run['selected']:
        saved = read_metadata(root / f'{key}.npz')
        identity = saved['identity']
        fit = planned[key]
        mask = masks.get(fit.stream)
        network = extended_network if fit.stream == 'qualifiers' else main_network
        settings = {
            'seed': seed_words(fit.purpose, SEASON, fit.stream), 'stream': fit.stream, 'final_season': SEASON,
            'fixtures_sha256': extended_hash if fit.stream == 'qualifiers' else main_hash,
            'membership_sha256': membership_hash, 'state_keys': [list(key) for key in network.index],
            'divisions': list(network.divisions), 'rosters': {name: list(clubs) for name, clubs in network.rosters.items()},
            'keep_sha256': sha256(mask.tobytes()).hexdigest() if mask is not None else None,
            'fixed_coordinates': mode if fit.purpose == 7 else None,
            'shifts': {fit.division: fit.sign * placement.STARTING_SHIFT / placement.ELO_UNIT} if fit.division else {},
        }
        require((saved['status'] == 'pass' or fit.report_only) and identity['synthetic'] is synthetic
                and identity['source'] == run['source'] and identity.get('known_answers') == run.get('known_answers')
                and identity['input_manifest'] == HISTORY_MANIFEST
                and identity['seed'] == run['seed_registry'][key]
                and all(identity[field] == value for field, value in settings.items()),
                f'{key} placement fit is failed or mismatched')
    full, _ = load_fit(primary_fit)
    decisions = {}
    draws = {}
    with np.load(root / 'release-draws.npz', allow_pickle=False) as archive:
        meta = json.loads(archive['metadata'].item())
        require(meta['source_fit_sha256'] == digest(primary_fit) and meta['commit'] == commit and meta['input_manifest'] == HISTORY_MANIFEST
                and meta['synthetic'] is synthetic and meta['season'] == '2024/25' and meta['computed_on'] == full['computed_on']
                and meta['inputs_from'] == min(match.day for match in main).isoformat()
                and meta['cutoff'] == max(match.day for match in main).isoformat()
                and set(meta['divisions']) == set(names), 'Release draw provenance differs from the primary fit')
        indices = np.arange(placement.DRAWS_PER_CHAIN)[::placement.KEEP_EVERY]
        require(np.array_equal(archive['chain'], np.repeat(np.arange(placement.CHAINS), len(indices)))
                and np.array_equal(archive['draw'], np.tile(indices, placement.CHAINS))
                and meta['draws'] == placement.CHAINS * len(indices), 'Release draws are not aligned with the registered chains')
        for name in names:
            identifier = facts['divisions'][name][0]
            clubs = [club['key'] for club in meta['divisions'][name]['clubs']]
            require(clubs == full['identity']['rosters'][name], f'{name} draw columns differ from the primary fit roster')
            draws[name] = (clubs, archive[f'shared__{identifier}__clubs'], archive[f'own__{identifier}__clubs'])
            decision = read_json(root / 'divisions' / identifier / 'decisions.json')
            require(decision['synthetic'] is synthetic and decision['division'] == name
                    and (synthetic or not decision['unavailable_fits']), f'{name} placement checks are incomplete')
            verify_placement_evidence(evidence[name], decision['evidence'], facts)
            decisions[name] = decision
    results = placement.read_results(root, [planned[key] for key in run['selected']], names)
    computed = placement.division_decisions(ledger, plan, results, synthetic=synthetic)
    require(computed == decisions, 'Placement decisions do not reproduce from the saved fit archives')
    audit_placement(primary_fit, main, membership, draws)
    metadata = {'synthetic': synthetic, 'status': full['status'], 'commit': commit, 'inputManifest': HISTORY_MANIFEST,
                'draws': meta['draws'], 'computedOn': meta['computed_on']}
    return {'metadata': metadata, 'checks': [known_check],
            'divisionChecks': {name: decision['checks'] for name, decision in decisions.items()}, 'draws': draws}


def verify_placement_evidence(evidence, placement, facts):
    direct = placement['direct'].copy()
    direct['ownClubs'] = len(direct['ownClubs'])
    require(direct == evidence['direct'] and placement['outside'] == evidence['outside']
            and placement['opponents'] == evidence['opponents'], 'Placement evidence disagrees with the schedule')
    if direct['matches']:
        largest = placement['largest'].copy()
        largest['clubs'] = sorted([facts['clubs'][club] for club in largest['clubs']], key=alphabetical)
        require(largest == evidence['largest'], 'Most-linked clubs disagree with the schedule')


def audit_forecast(root, report, origins, *, synthetic):
    from . import forecast, scoring

    locked = root / 'locked'
    cohorts = {}
    moments = []
    for origin in origins:
        folder = locked / str(origin)
        targets = forecast.decode_fixtures(read_json(folder / 'targets.json'))
        details = read_json(folder / 'details.json')
        outcomes = forecast.outcomes_for(root, origin, targets, details['schedule'], synthetic)
        thirds = {club: value['third'] for club, value in read_json(folder / 'thirds.json').items()}
        home, away = scoring.group_endpoints(targets, thirds)
        draw_logs = np.load(folder / 'draw-logs.npy', mmap_mode='r', allow_pickle=False)
        with np.load(folder / 'predictions.npz', allow_pickle=False) as archive:
            logs = archive['logs']
            require(np.array_equal(home, archive['home']) and np.array_equal(away, archive['away']),
                    f'{origin} calibration endpoints differ from the frozen thirds')
        # Sum probabilities here rather than using the scorer's log-sum-exp implementation.
        probabilities = np.exp(draw_logs)
        mixture = probabilities.mean(axis=0)
        forecast_log = np.log(mixture / mixture.sum(axis=1, keepdims=True))
        require(np.allclose(logs[:, 0], forecast_log, atol=1e-12, rtol=0), f'{origin} probabilities disagree with forecast draws')
        means, variance = scoring.group_moments(probabilities, home, away)
        counts = home.sum(axis=0) + away.sum(axis=0)
        mean = means.mean(axis=0)
        fixed = np.all(home == away, axis=0)
        mean[fixed] = away.sum(axis=0)[fixed]
        simulated = scoring.simulate_shares(probabilities, home, away, scoring.rng(5, origin, 'draw-selection'),
                                            scoring.rng(5, origin, 'categorical-outcomes'), scoring.REFERENCES)
        saved = np.load(folder / 'reference-sums.npy', allow_pickle=False)
        require(np.array_equal(saved, simulated), f'{origin} simulated calibration sums differ')
        moments.append((mean, variance, counts, simulated))
        cohorts[origin] = (targets, outcomes, logs, home, away, mean, variance)
        del probabilities
    mean, variance, counts, simulated = (sum(column) for column in zip(*moments, strict=True))
    maxima = scoring.reference_maxima(simulated, mean, variance, counts)
    recomputed = forecast.evaluate(locked, cohorts, mean, variance, maxima)
    for field in ('seasons', 'scores', 'differences', 'calibration', 'checks', 'cupChecks'):
        require(report[field] == recomputed[field], f'Forecast {field} cannot be reproduced from saved draws and scores')


def audit_placement(fit, fixtures, membership, draws):
    from . import placement
    from .strength import Network
    from scipy.special import expit

    network = Network(fixtures, membership, SEASON)
    with np.load(fit, allow_pickle=False) as archive:
        states = archive['chain_states'][:, ::placement.KEEP_EVERY].reshape(-1, len(network.index))
    ratings = network.roster_draws(states)
    for name, (clubs, shared, own) in draws.items():
        require(list(network.rosters[name]) == clubs, f'{name} raw fit club indices differ')
        country = clubs[0].split(':')[0]
        for scale, groups, venue, saved in (('shared', ratings, 'UEFA', shared), ('own', {name: ratings[name]}, country, own)):
            home = states[:, network.index['home', venue]]
            threshold = states[:, network.index['threshold', venue]]
            calculated = np.zeros_like(saved)
            for opponent, opponents in groups.items():
                gap = ratings[name][:, :, None] - opponents[:, None, :]
                h, t = home[:, None, None], threshold[:, None, None]
                share = (expit(gap + h - t) + expit(gap - h - t) + expit(gap + h + t) + expit(gap - h + t)) / 4
                size = opponents.shape[1]
                if name == opponent:
                    diagonal = np.arange(size)
                    share[:, diagonal, diagonal] = 0
                    size -= 1
                calculated += share.sum(axis=2) / (size * len(groups))
            if scale == 'own':
                calculated -= np.median(calculated, axis=1, keepdims=True)
            require(np.allclose(calculated, saved, atol=1e-13, rtol=0), f'{name} {scale} shares do not reproduce')


def compare_numbers(actual, expected, path):
    require(type(actual) is type(expected), f'{path} changed type')
    if isinstance(expected, dict):
        require(actual.keys() == expected.keys(), f'{path} changed fields')
        for key in expected:
            compare_numbers(actual[key], expected[key], f'{path}.{key}')
    elif isinstance(expected, list):
        require(len(actual) == len(expected), f'{path} changed length')
        for index, (left, right) in enumerate(zip(actual, expected, strict=True)):
            compare_numbers(left, right, f'{path}[{index}]')
    elif isinstance(expected, float):
        require(np.isclose(actual, expected, atol=1e-13, rtol=0), f'{path} differs from its recalculation')
    else:
        require(actual == expected, f'{path} differs from its recalculation')


def audit_figures(document, draws):
    def interval(values):
        values = list(map(float, values))
        percentiles = quantiles(values, n=20, method='inclusive') if len(values) > 1 else values * 19
        return {'value': median(values), 'low': percentiles[0], 'high': percentiles[-1]}

    placed = {}
    for division in document['divisions']:
        clubs, shared, own = draws[division['name']]
        if division['state'] == 'not_rated':
            continue
        is_placed = division['state'] == 'placed'
        matrix = shared if is_placed else own
        columns = {club_id(club): series for club, series in zip(clubs, matrix.T, strict=True)}
        for club in division['clubs']:
            compare_numbers(club['estimate'], interval(columns[club['id']]), club['id'])
        roster = len(clubs)
        third = roster // 3
        contest = defaultdict(list)
        for draw in matrix.tolist():
            ordered = sorted(draw)
            contest['top'].append(fsum(ordered[-third:]) / third)
            contest['middle'].append(fsum(ordered[third:-third]) / (roster - 2 * third))
            contest['bottom'].append(fsum(ordered[:third]) / third)
            contest['spread'].append(ordered[-1] - ordered[0])
            if is_placed:
                contest['median'].append(median(ordered))
        if is_placed:
            contest['whole'] = matrix.mean(axis=1).tolist()
        for field, values in contest.items():
            compare_numbers(division['figures'][field], interval(values), f"{division['id']} {field}")
        if is_placed:
            placed[division['id']] = contest['whole']
    for division in document['divisions']:
        name = division['id']
        if name in placed:
            rank = sorted(1 + sum(other[draw] > value for other in placed.values()) for draw, value in enumerate(placed[name]))
            expected = {'best': rank[ceil(0.05 * len(rank)) - 1], 'worst': rank[ceil(0.95 * len(rank)) - 1], 'of': len(placed)}
            compare_numbers(division['rank'], expected, f'{name} ranks')
    for row in document['pairs']:
        if row['a'] in placed and row['b'] in placed:
            differences = [a - b for a, b in zip(placed[row['a']], placed[row['b']], strict=True)]
            for key, sign in (('aAhead', 1), ('bAhead', -1)):
                compare_numbers(row[key], sum(sign * gap > 0 for gap in differences) / len(differences), key)
            compare_numbers(row['gap'], interval(differences), 'pair gap')


def source_credit(name, url, credit, use, licence=None, licence_url=None):
    record = {'name': name, 'url': url, 'credit': credit, 'use': use}
    if licence:
        record.update(licence=licence, licenceUrl=licence_url)
    return record


def credits(manifest, facts, tables, forecast_root):
    upstream = {(path.split('/')[0], row['commit']) for path, row in manifest['upstream_sources'].items()}
    sources = []
    for repo, revision in sorted(upstream):
        use = {
            'champions-league': 'European regulation results. Matched team identities and verified phases, venues and exceptions.',
            'deutschland': 'German league results. Mapped teams to season rosters and excluded awards from the model.',
            'england': 'English league and cup results. Mapped team identities and selected cross-tier ties.',
            'espana': 'Spanish league and cup results. Mapped team identities and selected cross-tier ties.',
            'europe': 'French, Dutch and Portuguese league results. Mapped team identities and checked corrections and completion dates.',
            'italy': 'Italian league results. Mapped teams to season rosters and checked completion dates.',
        }[repo]
        sources.append(source_credit(f'OpenFootball {repo}', f'https://github.com/openfootball/{repo}/tree/{revision}',
                                     'OpenFootball contributors.', use, 'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/'))
    require('football_charts_v2026_10_sha256' in manifest, 'Football Charts provenance is missing from the manifest')
    sources.extend(source_credit(*row) for row in facts['sources'] if row[0] != 'AC Milan season archive'
                   or tables['Serie A']['status'] == 'verified')
    for row in manifest['corrections']['exclusions'] + manifest['corrections']['dates']:
        if 'marca.com' in row['evidence']:
            sources.append(source_credit('Marca', row['evidence'], 'Marca.', 'Checked a Spanish league awards or date correction.'))
    for name, table in tables.items():
        if table['status'] == 'verified':
            citation = table['source']
            sources.append(source_credit(citation['name'], citation['url'], f"{citation['name']}.",
                                         f'Checked the calculated final table for {name}.'))
        if name in facts['rules']:
            sources.append(source_credit(f'{name} competition rules', facts['rules'][name], f'{name}.',
                                         'Regular-season table tiebreak rules.'))
    for name, *_, url in facts['awards']:
        sources.append(source_credit(f'{name} result ruling', url, f'{name} organizer.',
                                     'Checked an official table result excluded from the model.'))
    for name, adjustments in facts['adjustments'].items():
        for _, _, _, url in adjustments:
            sources.append(source_credit(f'{name} points ruling', url, 'EFL.', 'Checked the points deduction in the final table.'))
    july_links = defaultdict(set)
    for row in read_json(forecast_root / '2024' / 'july.json'):
        url = row['source']
        domain = urlsplit(url).netloc.removeprefix('www.')
        publisher = facts['julyPublishers'][domain]
        july_links[publisher].add(url)
    for name, urls in sorted(july_links.items()):
        sources.append(source_credit(name, min(urls), f'{name}.', 'Dated club membership evidence for the July forecast rosters.'))
    return sources


def build_from_files(args, *, audit):
    from .fits import KNOWN_ANSWERS

    facts = read_json(FACTS_PATH)
    known = known_answer_check(KNOWN_ANSWERS, sorted(facts['divisions']), synthetic=args.synthetic)
    known_answers = None
    if not args.synthetic:
        from .fits import provenance

        current = json.loads(json.dumps(provenance(synthetic=False)))
        require(current['source']['commit'] == args.commit, 'Export requires the registered clean checkout')
        known_answers = current['known_answers']
    fixtures, membership, facts, evidence, manifest = historical_context()
    placement = read_placement(args.placement, args.commit, fixtures, membership, facts, evidence, known,
                               synthetic=args.synthetic, known_answers=known_answers)
    forecast = read_forecast(args.forecast, args.commit, synthetic=args.synthetic, known_answers=known_answers,
                             completion=digest(args.placement / 'complete.json'))
    check_ids(placement['checks'] + forecast['checks'], RELEASE_CHECKS, passing=not args.synthetic)
    if args.synthetic:
        tables = {division: {'status': 'withheld', 'reason': 'This example uses invented match outcomes.'}
                  for division in facts['divisions']}
        sources = [source_credit('OpenFootball fixture network', 'https://github.com/openfootball', 'OpenFootball contributors.',
                                 'Example schedule and club rosters. The model outcomes are invented.')]
    else:
        tables = real_tables(membership, facts, args.references)
        sources = credits(manifest, facts, tables, args.forecast.parent)
    document = assemble(args.commit, placement, forecast, fixtures, membership, facts, evidence, tables, sources,
                        synthetic=args.synthetic)
    audit_figures(document, placement['draws'])
    if audit:
        saved = read_json(args.output)
        validate(saved, facts, expect_release=not args.synthetic)
        compare_numbers(saved, document, 'export')
    else:
        temporary = args.output.with_suffix(args.output.suffix + '.partial')
        write_json(temporary, document)
        temporary.replace(args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('evidence', help='Verify and print the release evidence without opening score columns')
    validation = commands.add_parser('validate', help='Check a finished JSON file without rerunning its calculations')
    validation.add_argument('output', type=Path)
    validation.add_argument('--real', action='store_true', help='Require a checked release')
    for command in ('build', 'audit'):
        sub = commands.add_parser(command)
        sub.add_argument('placement', type=Path)
        sub.add_argument('forecast', type=Path, help='The primary forecast results.json')
        sub.add_argument('commit')
        sub.add_argument('output', type=Path)
        sub.add_argument('--references', type=Path, default=REFERENCE_PATH)
        mode = sub.add_mutually_exclusive_group(required=True)
        mode.add_argument('--real', action='store_true', help='Use only after authorization')
        mode.add_argument('--synthetic', action='store_true', help='Output or audit an example using invented outcomes')
    args = parser.parse_args()
    try:
        if args.command == 'evidence':
            print(json.dumps(historical_context()[3], ensure_ascii=False, indent=2))
        elif args.command == 'validate':
            validate(read_json(args.output), read_json(FACTS_PATH), expect_release=args.real)
        else:
            build_from_files(args, audit=args.command == 'audit')
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f'Export refused: {error}\n')


if __name__ == '__main__':
    main()
