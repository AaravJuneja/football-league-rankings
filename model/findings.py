"""Write the public record of a run that failed a release-wide check, without any strength estimate."""

import argparse
from itertools import combinations
import json
from pathlib import Path

from model import export
from model.export import require


REASON = 'The forecasts failed one of our publication checks, so we publish no estimate for any league.'


def validate(document, facts):
    require(document['kind'] == 'findings', 'Expected the findings of a failed run')
    export.validate({**document, 'kind': 'example'}, facts)
    require(all(row['state'] == 'not_rated' and row['reason'] == REASON for row in document['divisions'])
            and all(pair['status'] == 'withheld' for pair in document['pairs']), 'Findings must not place a division')
    checks = {check['id']: check['status'] for check in document['checks']}
    require('fail' in checks.values(), 'Every release-wide check passed. Build a release instead')
    differences = {row['against']: row['value'] for row in document['accuracy']['differences']}
    results = {'log-loss-elo': differences['Elo'] <= 0, 'log-loss-base-rates': differences['Base rates'] < 0}
    for kind, key in (('uefa', 'calibration-uefa'), ('third', 'calibration-thirds')):
        rows = [row['standardized'] for row in document['accuracy']['calibration'] if row['kind'] == kind]
        results[key] = max(map(abs, rows)) <= document['accuracy']['limits'][kind]
    for key, passed in results.items():
        require(checks[key] == ('pass' if passed else 'fail'), f'{key} disagrees with the published figures')


def build(args):
    from model.fits import KNOWN_ANSWERS, provenance

    current = json.loads(json.dumps(provenance(synthetic=False)))
    commit, answers = current['source']['commit'], current['known_answers']
    fixtures, membership, facts, evidence, manifest = export.historical_context()
    known = export.known_answer_check(KNOWN_ANSWERS, sorted(facts['divisions']), synthetic=False)
    placement = export.read_placement(args.placement, commit, fixtures, membership, facts, evidence, known,
                                      synthetic=False, known_answers=answers)
    forecast = export.read_forecast(args.forecast, commit, synthetic=False, known_answers=answers,
                                    completion=export.digest(args.placement / 'complete.json'))
    # Links may be repaired after the run. Everything else must match the facts it used.
    citations = export.read_json(Path(__file__).with_name('release_facts.json'))
    links = {'sources': None, 'rules': None}
    require({**citations, **links} == {**facts, **links}, 'The facts differ from the run in more than their source links')
    tables = export.real_tables(membership, facts, args.references)
    previous = {club for season, club in membership if season == export.SEASON - 1}
    divisions = []
    for name in sorted(facts['divisions'], key=export.alphabetical):
        identifier, country, tier, *_ = facts['divisions'][name]
        clubs = [{'id': export.club_id(club), 'name': facts['clubs'][club], 'newcomer': club not in previous}
                 for club in export.rosters_for(membership, export.SEASON)[name]]
        divisions.append({
            'id': identifier, 'name': name, 'country': country, 'tier': tier, 'state': 'not_rated', 'reason': REASON,
            'clubs': sorted(clubs, key=lambda club: export.alphabetical(club['name'])), 'evidence': evidence[name],
            'checks': placement['divisionChecks'][name] + forecast['divisionChecks'].get(name, []),
            'finalTable': tables[name],
        })
    days = [match.day for match in fixtures if match.phase == 'main']
    metadata = placement['metadata']
    document = {
        'version': 1, 'kind': 'findings', 'season': '2024/25',
        'inputsFrom': min(days).isoformat(), 'cutoff': max(days).isoformat(), 'computedOn': metadata['computedOn'],
        'model': {'commit': commit, 'inputManifest': metadata['inputManifest'], 'draws': metadata['draws']},
        'divisions': divisions,
        'pairs': [{'a': a, 'b': b, 'status': 'withheld'}
                  for a, b in combinations(sorted(row['id'] for row in divisions), 2)],
        'checks': placement['checks'] + forecast['checks'], 'accuracy': forecast['accuracy'],
        'sources': export.credits(manifest, citations, tables, args.forecast.parent),
    }
    validate(document, facts)
    return document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('placement', type=Path)
    parser.add_argument('forecast', type=Path, help='The primary forecast results.json')
    parser.add_argument('output', type=Path)
    parser.add_argument('--references', type=Path, default=export.REFERENCE_PATH)
    args = parser.parse_args()
    try:
        export.write_json(args.output, build(args))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f'Findings refused: {error}\n')


if __name__ == '__main__':
    main()
