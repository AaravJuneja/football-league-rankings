"""Run the registered placement checks and save aligned release draws."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import ctypes
from dataclasses import asdict, dataclass
import fcntl
from hashlib import file_digest, sha256
import json
from multiprocessing import get_context, parent_process
import os
from pathlib import Path
import re
import signal

os.environ['OPENBLAS_NUM_THREADS'] = '3'

import numpy as np

from model import fits, native
from model.inputs import CONTINENTAL, CROSS_TIER, HISTORY_MANIFEST, HISTORY_PATH, load_history, read_csv, verify_manifest
from model.sampler import CHAINS, DRAWS_PER_CHAIN, KEEP_EVERY, THREADS, SamplerFitError
from model.simulate import simulate_truth, write_atomically
from model.strength import ELO_UNIT, Network
from model.summary import whole_rosters


FINAL_SEASON = 2024
STARTING_SHIFT = 200
STARTING_LIMIT = 25
INVESTIGATE_LIMIT = 2
REMOVAL_LIMIT = 3
UNDEFINED_LIMIT = 10
PAIR_LIMIT = 0.955
CUT_LEDGER_SHA256 = 'f5c37299d5ecde117662ea508159a26a56099c3e123315db3618f4744e3d1d5f'
BATCH_SIZE = 100
COUNTRIES = {'ENG': 'England', 'ESP': 'Spain', 'FRA': 'France', 'GER': 'Germany',
             'ITA': 'Italy', 'NED': 'Netherlands', 'POR': 'Portugal'}


def slug(label):
    return re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')


def fixture_key(match):
    day, competition, home, away = match.key
    return (day.isoformat(), competition, home, away)


def direct_link(match):
    return (match.phase == 'main' and match.competition in (CONTINENTAL | CROSS_TIER)
            and bool(match.home_division and match.away_division and match.home_division != match.away_division))


def outside_link(match):
    return (match.phase == 'main' and match.competition in CONTINENTAL
            and bool(match.home_division) != bool(match.away_division))


def evidence(fixtures, divisions):
    own_clubs = {division: Counter() for division in divisions}
    opponents = {division: defaultdict(Counter) for division in divisions}
    latest, outside = {}, Counter()
    for match in fixtures:
        sides = ((match.home_division, match.home, match.away_division), (match.away_division, match.away, match.home_division))
        if direct_link(match):
            kind = 'uefa' if match.competition in CONTINENTAL else 'cup'
            for division, club, opponent in sides:
                own_clubs[division][club] += 1
                opponents[division][opponent][kind] += 1
                latest[division] = max(match.day, latest.get(division, match.day))
        elif outside_link(match):
            outside[match.home_division or match.away_division] += 1
    reports = {}
    for division in divisions:
        counts = own_clubs[division]
        count = sum(counts.values())
        reports[division] = {
            'direct': {'matches': count, 'ownClubs': sorted(counts)},
            'club_counts': dict(sorted(counts.items())),
            'opponents': [{'name': other, 'division': slug(other), 'uefa': types['uefa'], 'cup': types['cup']}
                          for other, types in sorted(opponents[division].items())],
            'outside': outside[division],
        }
        if count:
            maximum = max(counts.values())
            reports[division]['direct']['latest'] = latest[division].isoformat()
            reports[division]['largest'] = {'clubs': sorted(club for club in counts if counts[club] == maximum),
                                            'matches': maximum, 'share': maximum / count}
    return reports


def ledger_hash(ledger):
    return sha256(json.dumps(ledger, sort_keys=True).encode()).hexdigest()


def components(reports):
    neighbours = {division: {row['name'] for row in report['opponents']} for division, report in reports.items()}
    remaining = set(neighbours)
    result = []
    while remaining:
        group, pending = set(), {min(remaining)}
        while pending:
            node = pending.pop()
            group.add(node)
            pending.update(neighbours[node] - group)
        result.append(sorted(group))
        remaining -= group
    return result


def club_cut(match, division, clubs):
    return (direct_link(match) or outside_link(match)) and (
        (match.home_division == division and match.home in clubs)
        or (match.away_division == division and match.away in clubs)
    )


def cut_ledger(fixtures, divisions):
    reports = evidence(fixtures, divisions)
    cuts, masks = {}, {}

    def add_cut(name, label, remove, **fields):
        removed = np.array([remove(match) for match in fixtures], dtype=bool)
        keys = [fixture_key(match) for match, drop in zip(fixtures, removed, strict=True) if drop]
        kept = (match for match, drop in zip(fixtures, removed, strict=True) if not drop)
        reduced = evidence(kept, divisions)
        masks[name] = ~removed
        cuts[name] = {'label': label, 'dropped_matches': len(keys), 'removed_keys': keys,
                      'by_competition': dict(sorted(Counter(key[1] for key in keys).items())),
                      'direct_after_cut': {division: row['direct'] for division, row in reduced.items()},
                      'components': components(reduced), **fields}

    for division in divisions:
        clubs = set(reports[division].get('largest', {}).get('clubs', []))
        add_cut(f'cut:club:{slug(division)}', f'{division} most linked clubs',
                lambda match: club_cut(match, division, clubs), tied_clubs=sorted(clubs))
    for competition in sorted(CONTINENTAL):
        add_cut(f'cut:competition:{slug(competition)}', competition,
                lambda match: match.phase == 'main' and match.competition == competition)
    add_cut('all-cups', 'All domestic cups', lambda match: match.competition in CROSS_TIER)
    return {'divisions': reports, 'components': components(reports), 'cuts': cuts}, masks


@dataclass(frozen=True, slots=True)
class Fit:
    purpose: int
    stream: str
    division: str | None = None
    sign: int = 0

    @property
    def key(self):
        return f'{self.purpose}-{self.stream.replace(":", "-").replace("+", "plus")}'

    @property
    def report_only(self):
        return self.purpose == 8 and self.division is None


def fit_plan(divisions, cuts):
    shifts = [Fit(8, f'shift:{slug(division)}:{sign:+d}', division, sign)
              for division in divisions for sign in (-1, 1)]
    deletions = [stream for stream in cuts if stream != 'all-cups']
    return (
        Fit(1, 'full'), Fit(7, 'full'), *shifts,
        *(Fit(purpose, stream) for purpose in (7, 8) for stream in deletions),
        Fit(8, 'all-cups'), Fit(8, 'qualifiers'),
    )


def selected_fits(plan, divisions, synthetic):
    """Return every planned fit, or the rehearsal's reduced set."""
    if not synthetic:
        return plan
    streams = ('full', f'cut:club:{slug(divisions[0])}', 'all-cups', 'qualifiers')
    return tuple(fit for fit in plan if fit.division == divisions[0] or fit.stream in streams)


def relative_means(roster_means):
    count = roster_means.shape[-1]
    weights = np.full((count, count), -1 / (count - 1))
    np.fill_diagonal(weights, 1)
    return roster_means @ weights


def batch_mcse(values):
    if values.shape != (CHAINS, DRAWS_PER_CHAIN):
        raise ValueError('Placement Monte Carlo errors require every unthinned draw')
    batches = values.reshape(-1, BATCH_SIZE).mean(axis=1)
    return float(batches.std(ddof=1) / np.sqrt(len(batches)))


def statistics(values):
    if not np.isfinite(values).all():
        raise ValueError('Placement statistics require finite draws')
    mean = float(values.mean())
    return {'mean': mean, 'variance': float(values.var(ddof=1)),
            'interval90': np.quantile(values, (0.05, 0.95), method='linear').tolist(),
            'mean_mcse': batch_mcse(values), 'variance_mcse': batch_mcse((values - mean)**2)}


def valid_moments(moments):
    numbers = [moments[key] for key in ('mean', 'variance', 'mean_mcse', 'variance_mcse')]
    return bool(np.isfinite(numbers).all() and moments['variance'] > 0 and min(moments['mean_mcse'], moments['variance_mcse']) >= 0)


def raw_comparison(full, reduced):
    if not valid_moments(full) or not valid_moments(reduced):
        raise ValueError('Placement comparisons require finite moments, positive variances and valid Monte Carlo errors')
    delta = reduced['mean'] - full['mean']
    error = float(np.hypot(full['mean_mcse'], reduced['mean_mcse']))
    return {'full': full, 'reduced': reduced, 'delta': delta, 'delta_mcse': error}


def absolute_bounds(delta, error):
    return max(0., abs(delta) - 2 * error), abs(delta) + 2 * error


def bounded_status(low, high, limit):
    if high <= limit:
        return 'pass'
    return 'fail' if low > limit else 'review'


def starting_check(full, shifted):
    result = raw_comparison(full, shifted)
    low, high = absolute_bounds(result['delta'], result['delta_mcse'])
    return {**result, 'limit': STARTING_LIMIT, 'absolute_bounds': [low, high],
            'status': bounded_status(low, high, STARTING_LIMIT)}


def removal_check(full, reduced):
    result = raw_comparison(full, reduced)
    difference = reduced['variance'] - full['variance']
    error = float(np.hypot(full['variance_mcse'], reduced['variance_mcse']))
    low, high = absolute_bounds(result['delta'], result['delta_mcse'])
    numbers = {**result, 'variance_difference': difference, 'variance_difference_mcse': error,
               'full_sd': float(np.sqrt(full['variance'])), 'absolute_shift_bounds': [low, high]}
    if difference <= 2 * error:
        return {**numbers, 'normalization': 'undefined', 'fallback_limit': UNDEFINED_LIMIT,
                'status': 'pass' if high <= UNDEFINED_LIMIT else 'review'}
    z = result['delta'] / np.sqrt(difference)
    smallest = low / np.sqrt(difference + 2 * error)
    largest = high / np.sqrt(difference - 2 * error)
    return {**numbers, 'normalization': 'defined', 'standardized_shift': z,
            'absolute_standardized_bounds': [smallest, largest],
            'investigate': bool(abs(z) > INVESTIGATE_LIMIT), 'investigate_limit': INVESTIGATE_LIMIT,
            'limit': REMOVAL_LIMIT, 'status': bounded_status(smallest, largest, REMOVAL_LIMIT)}


def estimate(values):
    low, median, high = np.quantile(values, (0.05, 0.5, 0.95), method='linear')
    return {'value': float(median), 'low': float(low), 'high': float(high)}


def joint_comparisons(whole, placed):
    """Calculate all pairs and placed rank ranges from aligned whole-roster draws, keyed by division ID."""
    placed = set(placed)
    if placed - whole.keys():
        raise ValueError('Placed divisions must be in the fixed opponent pool')
    whole = {division: np.asarray(draws) for division, draws in sorted(whole.items())}
    if (not whole or len({draws.shape for draws in whole.values()}) != 1
            or any(draws.ndim != 1 or not draws.size or not np.isfinite(draws).all() for draws in whole.values())):
        raise ValueError('Whole-roster draws must be finite and aligned')
    ranks, pairs = {}, []
    for i, (a, draws_a) in enumerate(whole.items()):
        if a in placed:
            draw_ranks = 1 + np.sum([whole[b] > draws_a for b in sorted(placed)], axis=0)
            best, worst = np.quantile(draw_ranks, (0.05, 0.95), method='inverted_cdf')
            ranks[a] = {'best': int(best), 'worst': int(worst), 'of': len(placed)}
        for b in list(whole)[i + 1:]:
            if a not in placed or b not in placed:
                pairs.append({'a': a, 'b': b, 'status': 'withheld'})
                continue
            gap = draws_a - whole[b]
            ahead, behind = float((gap > 0).mean()), float((gap < 0).mean())
            status = 'a_stronger' if ahead >= PAIR_LIMIT else 'b_stronger' if behind >= PAIR_LIMIT else 'not_separated'
            pairs.append({'a': a, 'b': b, 'status': status, 'gap': estimate(gap), 'aAhead': ahead, 'bAhead': behind})
    return {'rank': ranks, 'pairs': pairs}


def release_arrays(network, states):
    rosters = network.roster_draws(states)
    index = network.index
    home, threshold = (states[:, index[term, 'UEFA']] for term in ('home', 'threshold'))
    european = {division: ratings + np.column_stack([
        states[:, index['europe', club]] if ('europe', club) in index else np.zeros(len(states))
        for club in network.rosters[division]
    ]) for division, ratings in rosters.items()}
    arrays = {'roster_means_elo': np.column_stack([ratings.mean(axis=1) for ratings in rosters.values()]) * ELO_UNIT}
    for name, summaries in (
            ('shared', whole_rosters(rosters, home, threshold)),
            ('neutral', whole_rosters(rosters, 0., threshold)),
            ('with_uefa', whole_rosters(european, home, threshold))):
        for division, figure in summaries.items():
            key = f'{name}__{slug(division)}'
            for field in ('clubs', 'whole', 'top', 'middle', 'bottom', 'median'):
                arrays[f'{key}__{field}'] = getattr(figure, field)
            arrays[f'{key}__spread'] = np.ptp(figure.clubs, axis=1)
    for division, ratings in rosters.items():
        country, = {club.split(':')[0] for club in network.rosters[division]}
        figure = whole_rosters({division: ratings}, states[:, index['home', country]],
                               states[:, index['threshold', country]])[division]
        key = f'own__{slug(division)}'
        arrays[f'{key}__clubs'] = figure.clubs - figure.median[:, None]
        for field in ('top', 'middle', 'bottom'):
            arrays[f'{key}__{field}'] = getattr(figure, field) - figure.median
        arrays[f'{key}__spread'] = np.ptp(figure.clubs, axis=1)
    return arrays


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def json_file(path, content):
    write_atomically(path, json.dumps(content, indent=2, allow_nan=False) + '\n')


def read_results(output, plan, divisions):
    results = {}
    for fit in plan:
        path = output / f'{fit.key}.npz'
        if not path.exists():
            continue
        if fits.read_metadata(path)['status'] != 'pass':
            results[fit] = {'status': 'review', 'reason': 'Fit failed diagnostics', 'file': path.name}
            continue
        metadata, arrays = fits.load_fit(path)
        if metadata['identity']['divisions'] != list(divisions):
            raise ValueError(f'Fit draws have a different division order: {path}')
        headline = arrays['headline']
        relative = relative_means(arrays['roster_means'])
        results[fit] = {'status': 'pass', 'file': path.name, 'divisions': {
            division: {**statistics(relative[:, :, i]), 'headline': estimate(headline[:, ::KEEP_EVERY, i])}
            for i, division in enumerate(divisions)
        }}
    return results


def worst_status(statuses):
    return max(statuses, key=('pass', 'review', 'fail').index)


def comparison(results, baseline, fit, division, calculate):
    missing = {item.key: results.get(item, {}).get('reason', 'Fit missing')
               for item in (baseline, fit) if results.get(item, {}).get('status') != 'pass'}
    if missing:
        return {'status': 'review', 'unavailable': missing}
    return calculate(results[baseline]['divisions'][division], results[fit]['divisions'][division])


def division_decisions(ledger, plan, results, *, synthetic):
    decisions = {}
    joint, fixed = Fit(1, 'full'), Fit(7, 'full')
    for division, evidence_row in ledger['divisions'].items():
        starts, removals, sensitivities, other_starts = [], [], [], []
        for fit in plan:
            if fit.division is not None:
                if fit.division == division:
                    starts.append({'fit': fit.key, 'prior_shift': fit.sign * STARTING_SHIFT,
                                   **comparison(results, joint, fit, division, starting_check)})
                else:
                    other_starts.append({'fit': fit.key, 'prior_shift': fit.sign * STARTING_SHIFT,
                                         **comparison(results, joint, fit, division, raw_comparison)})
            elif fit.stream != 'full':
                cut = ledger['cuts'].get(fit.stream, {})
                fields = {'fit': fit.key, 'label': cut.get('label', '2024/25 qualifying')}
                if cut:
                    fields['dropped_matches'] = cut['dropped_matches']
                if fit.purpose == 7:
                    removals.append({**fields, **comparison(results, fixed, fit, division, removal_check)})
                else:
                    sensitivities.append({**fields, **comparison(results, joint, fit, division, raw_comparison)})
        matches = evidence_row['direct']['matches']
        checks = [
            {'id': 'starting-strength', 'name': 'Starting strength',
             'status': worst_status([entry['status'] for entry in starts]),
             'summary': 'Both starting shifts must leave at most 25 Elo-equivalent points.',
             'values': [{'label': f"{entry['prior_shift']:+d} points",
                         'value': f"{entry['delta']:+.2f} points" if 'delta' in entry else 'Unavailable',
                         'limit': '25 points'} for entry in starts]},
            {'id': 'direct-links', 'name': 'Direct links',
             'status': 'pass' if matches else 'fail',
             'summary': 'At least one eligible match against another division is required.',
             'values': [{'label': 'Direct matches', 'value': str(matches), 'limit': 'At least 1'}]},
            {'id': 'link-removal', 'name': 'Link removal',
             'status': worst_status([entry['status'] for entry in removals]),
             'summary': ('All 12 cuts are assessed for this division. '
                         'Investigate defined shifts above 2 in absolute value.'),
             'values': [removal_value(entry) for entry in removals]},
        ]
        unavailable = [fit for fit in plan if results.get(fit, {}).get('status') != 'pass']
        status = worst_status([check['status'] for check in checks])
        decisions[division] = {'division': division, 'id': slug(division), 'synthetic': synthetic, 'status': status,
                               'evidence': evidence_row, 'checks': checks, 'starting_shifts': starts,
                               'other_starting_shifts': other_starts, 'removals': removals,
                               'sensitivities': sensitivities,
                               'investigate': [entry['fit'] for entry in removals if entry.get('investigate')],
                               'unavailable_fits': [fit.key for fit in unavailable if not fit.report_only],
                               'unavailable_sensitivities': [fit.key for fit in unavailable if fit.report_only]}
    return decisions


def removal_value(entry):
    label = f"{entry['label']} ({entry['dropped_matches']} matches dropped)"
    if 'delta' not in entry:
        return {'label': label, 'value': 'Unavailable'}
    if entry['normalization'] == 'undefined':
        return {'label': label, 'value': f"{entry['delta']:+.2f} points, no measurable loss of precision",
                'limit': f'{UNDEFINED_LIMIT} points including twice the simulation error'}
    return {'label': label, 'value': f"{entry['delta']:+.2f} points, {entry['standardized_shift']:+.2f} standardized",
            'limit': f'{REMOVAL_LIMIT} standardized'}


def real_outcomes(fixtures):
    selected = {fixture_key(match) for match in fixtures}
    outcomes = {}
    for row in read_csv(HISTORY_PATH / 'fixtures.csv'):
        key = tuple(row[field] for field in ('date', 'competition', 'home', 'away'))
        if key not in selected or key in outcomes:
            raise ValueError('Outcome rows do not join one to one with the frozen schedule')
        home, away = (int(row[field]) for field in ('home_goals', 'away_goals'))
        if min(home, away) < 0:
            raise ValueError('Outcomes require nonnegative regulation goals')
        outcomes[key] = 0 if home > away else 1 if home == away else 2
    if selected != outcomes.keys():
        raise ValueError('The outcome file does not cover the frozen schedule')
    return np.asarray([outcomes[fixture_key(match)] for match in fixtures], dtype=np.int32)


def release_metadata(network, ledger):
    verify_manifest(HISTORY_PATH, HISTORY_MANIFEST, 'outputs', ('excluded.csv', 'rosters.csv'))
    labels = {(int(row['season']), row['club']): row['label'] for row in read_csv(HISTORY_PATH / 'rosters.csv')}
    club_labels = {club: label for (_, club), label in sorted(labels.items())}
    excluded = defaultdict(list)
    for row in read_csv(HISTORY_PATH / 'excluded.csv'):
        if int(row['season']) == FINAL_SEASON and row['competition'] in network.divisions:
            home, away = (labels.get((FINAL_SEASON, row[side]), row[side]) for side in ('home', 'away'))
            excluded[row['competition']].append(f"{row['date']}: {home} versus {away} ({row['exclusion']}).")
    domestic = Counter(match.competition for match in network.fixtures if match.season == FINAL_SEASON)
    reports = {}
    for division, roster in network.rosters.items():
        size = len(roster)
        third = size // 3
        country, = {club.split(':')[0] for club in roster}
        notes = sorted(excluded[division])
        if domestic[division] + len(notes) != size * (size - 1):
            raise ValueError(f'The domestic schedule and exclusions do not reconcile for {division}')
        row = ledger['divisions'][division]
        direct = {**row['direct'], 'ownClubs': len(row['direct']['ownClubs'])}
        evidence_row = {'direct': direct, 'opponents': row['opponents'], 'outside': row['outside']}
        if 'largest' in row:
            largest = row['largest']
            evidence_row['largest'] = {**largest, 'clubs': sorted(club_labels[club] for club in largest['clubs'])}
        reports[division] = {
            'id': slug(division), 'name': division, 'country': COUNTRIES[country],
            'tier': 2 if division in {'Championship', 'Segunda'} else 1,
            'thirds': {'top': third, 'middle': size - 2 * third, 'bottom': third},
            'clubs': [{'id': slug(club), 'name': labels[FINAL_SEASON, club], 'key': club,
                       'newcomer': (FINAL_SEASON - 1, club) not in network.membership} for club in roster],
            'evidence': {**evidence_row, 'domestic': {
                'expected': size * (size - 1), 'used': domestic[division], 'notes': notes,
            }, 'window': {'from': '2020/21', 'to': '2024/25'}},
        }
    return reports


def write_release(output, network, metadata, ledger):
    fit_path = output / '1-full.npz'
    fit_metadata, arrays = fits.load_fit(fit_path)
    if fit_metadata['identity']['state_keys'] != [list(key) for key in network.index]:
        raise ValueError('The full fit has a different state order')
    states = arrays['chain_states'][:, ::KEEP_EVERY].reshape(-1, len(network.index))
    draw_positions = np.arange(DRAWS_PER_CHAIN)[::KEEP_EVERY]
    fits.save_archive(output / 'release-draws.npz', {
        'synthetic': metadata['synthetic'], 'season': '2024/25', 'draws': len(states),
        'division_order': network.divisions, 'divisions': release_metadata(network, ledger),
        'source_fit_sha256': digest(fit_path), 'input_manifest': HISTORY_MANIFEST,
        'commit': metadata['source']['commit'], 'computed_on': fit_metadata['computed_on'],
        'inputs_from': min(match.day for match in network.fixtures).isoformat(),
        'cutoff': max(match.day for match in network.fixtures).isoformat(),
    }, chain=np.repeat(np.arange(CHAINS), len(draw_positions)), draw=np.tile(draw_positions, CHAINS),
        **release_arrays(network, states))


def worker_parent_guard():
    if ctypes.CDLL(None).prctl(1, signal.SIGKILL):
        raise OSError('Could not tie the fit worker to its parent')
    if os.getppid() != parent_process().pid:
        os._exit(1)


def execute_fit(fit, worker, inputs, output, synthetic):
    primary, extended, main_outcomes, extended_outcomes, membership, masks = inputs
    fixtures, outcomes = (extended, extended_outcomes) if fit.stream == 'qualifiers' else (primary, main_outcomes)
    coordinates = None
    if fit.purpose == 7:
        coordinates = fits.load_fit(output / '1-full.npz')[1]['map_center']
    return fits.run_fit(fixtures, outcomes, membership, FINAL_SEASON, output=output / f'{fit.key}.npz',
                        input_manifest=HISTORY_MANIFEST, purpose=fit.purpose, stream=fit.stream,
                        synthetic=synthetic, worker=worker, keep=masks.get(fit.stream), fixed_coordinates=coordinates,
                        shifts={fit.division: fit.sign * STARTING_SHIFT / ELO_UNIT} if fit.division else None)


def run_schedule(output, history, membership, ledger, masks, plan, *, synthetic, resume, workers):
    primary = tuple(match for match in history if match.phase == 'main')
    extended = tuple(match for match in history if match.phase == 'main' or match.season == FINAL_SEASON)
    network = Network(primary, membership, FINAL_SEASON)
    selected = selected_fits(plan, network.divisions, synthetic)
    start = fits.provenance(synthetic=synthetic)
    start.update({'input_manifest': HISTORY_MANIFEST, 'fit_order': [asdict(fit) for fit in plan],
                  'selected': [fit.key for fit in selected], 'seed_registry': {
                      fit.key: fits.seed_words(fit.purpose, FINAL_SEASON, fit.stream) for fit in plan
                  }, 'cut_ledger_sha256': ledger_hash(ledger)})
    if not synthetic and start['cut_ledger_sha256'] != CUT_LEDGER_SHA256:
        raise ValueError('The schedule cuts differ from the reviewed ledger')
    if synthetic:
        start['seed_registry']['truth'] = fits.seed_words(6, FINAL_SEASON, 'placement-truth')
    if resume:
        if json.loads((output / 'run.json').read_text()) != start or json.loads((output / 'cut-ledger.json').read_text()) != json.loads(json.dumps(ledger)):
            raise ValueError('The saved run has a different source, input ledger, environment or fit plan')
    else:
        json_file(output / 'run.json', start)
        json_file(output / 'cut-ledger.json', ledger)

    if synthetic:
        rng = np.random.default_rng(fits.seed_sequence(6, FINAL_SEASON, 'placement-truth'))
        _, _, generated = simulate_truth(Network(extended, membership, FINAL_SEASON), 'S0', rng)
        labels = dict(zip(map(fixture_key, extended), generated, strict=True))
    else:
        labels = dict(zip(map(fixture_key, history), real_outcomes(history), strict=True))
    main_outcomes, extended_outcomes = (np.asarray([labels[fixture_key(match)] for match in group])
                                        for group in (primary, extended))
    inputs = primary, extended, main_outcomes, extended_outcomes, membership, masks
    completion = output / 'complete.json'
    completion.unlink(missing_ok=True)

    def settle(fit, finish):
        # A failed fit is final. It stops the run unless the registration only reports it.
        try:
            finish()
        except SamplerFitError:
            if not fit.report_only:
                raise

    for fit in selected:
        if (output / f'{fit.key}.npz').exists():
            settle(fit, lambda: execute_fit(fit, 0, inputs, output, synthetic))
    pending = [fit for fit in selected if not (output / f'{fit.key}.npz').exists()]
    if pending:
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context('spawn'), max_tasks_per_child=1,
                                 initializer=worker_parent_guard) as pool:
            if pending[0] == Fit(1, 'full'):
                pool.submit(execute_fit, pending.pop(0), 0, inputs, output, synthetic).result()
            for start_index in range(0, len(pending), workers):
                group = pending[start_index:start_index + workers]
                jobs = [(fit, pool.submit(execute_fit, fit, worker, inputs, output, synthetic))
                        for worker, fit in enumerate(group)]
                for fit, job in jobs:
                    settle(fit, job.result)
    decisions = division_decisions(ledger, plan, read_results(output, selected, network.divisions), synthetic=synthetic)
    for division, decision in decisions.items():
        directory = output / 'divisions' / slug(division)
        directory.mkdir(parents=True, exist_ok=True)
        json_file(directory / 'decisions.json', decision)
    write_release(output, network, start, ledger)
    json_file(completion, completed_files(output))


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def completed_files(output):
    """Hash every file a finished run must have. An interrupted run has no such record."""
    names = ['run.json', 'cut-ledger.json', 'release-draws.npz', *(f'{key}.npz' for key in read_json(output / 'run.json')['selected']),
             *(f'divisions/{slug(name)}/decisions.json' for name in read_json(output / 'cut-ledger.json')['divisions'])]
    return {name: digest(output / name) for name in names}


def finished_run(output):
    """Return the run record after checking it against the registered plan and every saved fit."""
    run, ledger = read_json(output / 'run.json'), read_json(output / 'cut-ledger.json')
    if ledger_hash(ledger) != run['cut_ledger_sha256'] or not (run['synthetic'] or run['cut_ledger_sha256'] == CUT_LEDGER_SHA256):
        raise ValueError('The placement run has a different cut ledger')
    divisions = tuple(sorted(ledger['divisions']))
    plan = fit_plan(divisions, ledger['cuts'])
    selected = selected_fits(plan, divisions, run['synthetic'])
    if run['fit_order'] != [asdict(fit) for fit in plan] or run['selected'] != [fit.key for fit in selected]:
        raise ValueError('The placement run does not cover the registered fit plan')
    if read_json(output / 'complete.json') != completed_files(output):
        raise ValueError('Placement files differ from the completed run')
    for fit in selected:
        saved = fits.read_metadata(output / f'{fit.key}.npz')
        identity = saved['identity']
        if (not (saved['status'] == 'pass' or saved['status'] == 'fail' and fit.report_only)
                or identity['seed'] != fits.seed_words(fit.purpose, FINAL_SEASON, fit.stream)
                or any(identity.get(key) != run.get(key) for key in ('synthetic', 'source', 'known_answers'))):
            raise ValueError(f'The completed run has a failed or mismatched fit: {fit.key}')
    return run


def clear_forecasts(output, destination):
    """Let forecasts start after a finished run. The record names that run and holds none of its results."""
    run = finished_run(output)
    current = json.loads(json.dumps(fits.provenance(synthetic=run['synthetic'])))
    if any(run.get(key) != value for key, value in current.items()):
        raise ValueError('The placement run has a different source, environment or known-answer run')
    json_file(destination, {'synthetic': run['synthetic'], 'source': run['source'], 'known_answers': run.get('known_answers'),
                            'completion': str((output / 'complete.json').resolve()),
                            'complete_sha256': digest(output / 'complete.json')})


def review_record(output):
    """List every removal that needs a written finding, and every undefined one that clears the 10-point rule."""
    run = finished_run(output)
    findings, cleared = [], []
    for name in read_json(output / 'cut-ledger.json')['divisions']:
        decision = read_json(output / 'divisions' / slug(name) / 'decisions.json')
        refits = {entry['label']: entry.get('delta') for entry in decision['sensitivities']}
        available = [entry for entry in decision['removals'] if 'delta' in entry]
        for entry in available:
            others = [other['delta'] for other in available if other is not entry]
            row = {'division': name, 'cut': entry['fit'], 'label': entry['label'], 'dropped_matches': entry['dropped_matches'],
                   'status': entry['status'], 'delta': entry['delta'], 'delta_mcse': entry['delta_mcse'],
                   'full_interval90': entry['full']['interval90'], 'reduced_interval90': entry['reduced']['interval90'],
                   'refitted_delta': refits[entry['label']],
                   'other_cuts_same_direction': sum(delta * entry['delta'] > 0 for delta in others), 'other_cuts': len(others)}
            if entry['normalization'] == 'defined':
                row['standardized_shift'] = entry['standardized_shift']
            if entry.get('investigate') or entry['status'] != 'pass':
                findings.append({**row, 'finding': ''})
            elif entry['normalization'] == 'undefined':
                cleared.append(row)
    return {'source': run['source'], 'complete_sha256': digest(output / 'complete.json'),
            'cut_ledger_sha256': run['cut_ledger_sha256'], 'findings': findings, 'cleared_by_raw_shift': cleared}


def verify_review(output):
    """Require the written review to match the finished run and to settle every listed removal."""
    review, expected = read_json(output / 'review.json'), json.loads(json.dumps(review_record(output)))
    written = [entry.pop('finding', '') for entry in review['findings']]
    for entry in expected['findings']:
        entry.pop('finding')
    if review != expected:
        raise ValueError('The placement review differs from the finished run')
    if not all(isinstance(finding, str) and finding.strip() for finding in written):
        raise ValueError('Every listed removal needs a written finding')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--synthetic', action='store_true', help='Fit a reduced set on invented outcomes')
    mode.add_argument('--real', action='store_true', help='Run only after authorization')
    mode.add_argument('--ledger-only', action='store_true', help='Write schedule cuts without opening outcome columns')
    mode.add_argument('--review', action='store_true', help='List the removals of a finished run that need a written finding')
    mode.add_argument('--clear', type=Path, metavar='FILE', help='Let real forecasts start after a finished run')
    parser.add_argument('--workers', type=int, choices=(1, 2), default=1)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if args.resume and not (args.synthetic or args.real):
        parser.error('--resume is only for fits')
    if args.review:
        if (args.output / 'review.json').exists():
            parser.error('This run already has a review')
        json_file(args.output / 'review.json', review_record(args.output))
        return
    if args.clear:
        clear_forecasts(args.output, args.clear)
        return
    if args.synthetic and ('synthetic' not in args.output.name.lower() or args.workers != 1):
        parser.error('Synthetic fits require one worker and an output directory named with synthetic')
    if args.real:
        fits.provenance(synthetic=False)  # refuse before reading any input
    if not args.ledger_only:
        groups = native.cache_groups()
        if len(groups) < args.workers or any(len(group) < THREADS for group in groups[:args.workers]):
            parser.error(f'Each worker requires a separate cache group with {THREADS} physical cores')
    history, membership = load_history()
    history = tuple(sorted(history, key=fixture_key))
    primary = tuple(match for match in history if match.phase == 'main')
    divisions = tuple(sorted(set(membership.values())))
    if len(primary) != 19381 or len(divisions) != 9:
        raise ValueError('Placement requires the corrected five-season primary fixtures and all nine divisions')
    ledger, masks = cut_ledger(primary, divisions)
    ledger['qualifying_added'] = [fixture_key(match) for match in history
                                  if match.phase == 'qualifying' and match.season == FINAL_SEASON]
    if not args.resume:
        args.output.mkdir(parents=True)
    if args.ledger_only:
        json_file(args.output / 'cut-ledger.json', ledger)
        print(ledger_hash(ledger))
        return
    with (args.output / 'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_schedule(args.output, history, membership, ledger, masks, fit_plan(divisions, ledger['cuts']),
                     synthetic=args.synthetic, resume=args.resume, workers=args.workers)


if __name__ == '__main__':
    main()
