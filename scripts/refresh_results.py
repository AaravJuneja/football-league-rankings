"""Refresh the separate public OpenLigaDB match snapshots."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API = 'https://api.openligadb.de'
LICENSE = 'https://opendatacommons.org/licenses/odbl/1-0/'
REPOSITORY = 'https://github.com/AaravJuneja/football-league-rankings'
REPORT = f'{REPOSITORY}/issues/new?template=report-a-problem.yml'
SEASON = 2026
SEASON_DIR = f'{SEASON}-{(SEASON + 1) % 100:02}'
SEASON_LABEL = SEASON_DIR.replace('-', '/')
# Shortcut, display name, league or league-phase rounds, fixtures per round.
COMPETITIONS = (
    ('pl', 'Premier League', 38, 10),
    ('bl1', 'Bundesliga', 34, 9),
    ('ere', 'Eredivisie', 34, 9),
    ('ucl', 'Champions League (league phase)', 8, 18),
    ('uel2026', 'Europa League (league phase)', 8, 18),
    ('uecl2026', 'Conference League (league phase)', 6, 18),
)
MATCHDAY = re.compile(r'(\d+)\.\s*Spieltag')


def fetch(path):
    request = Request(f'{API}/{path}', headers={
        'Accept': 'application/json',
        'User-Agent': f'FootballLeagueRankings (+{REPOSITORY}/issues)',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            if attempt == 2 or (error.code != 429 and error.code < 500):
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(15 * 2**attempt)


def normalize_match(match):
    match_id = match['matchID']
    kickoff = datetime.fromisoformat(match['matchDateTimeUTC'])
    if (kickoff.utcoffset() != timedelta(0)
            or not date(SEASON, 7, 1) <= kickoff.date() < date(SEASON + 1, 7, 1)):
        raise ValueError(f'Match {match_id} has an invalid UTC kickoff')
    teams = [match[f'team{i}'] for i in (1, 2)]
    if (teams[0]['teamId'] == teams[1]['teamId']
            or any(type(team['teamId']) is not int or team['teamId'] <= 0 or not team['teamName'] for team in teams)):
        raise ValueError(f'Match {match_id} has invalid teams')
    finished = match['matchIsFinished']
    if type(finished) is not bool:
        raise ValueError(f'Match {match_id} has an invalid finish flag')
    scores = set()
    if finished:
        scores = {(result['pointsTeam1'], result['pointsTeam2']) for result in match['matchResults'] or []
                  if result['resultTypeKind'] == 'After90Minutes'}
    if any(type(goal) is not int or goal < 0 for score in scores for goal in score):
        raise ValueError(f'Match {match_id} has an invalid score')
    return {
        'id': match_id,
        'round': match['group']['groupOrderID'],
        'kickoff_utc': kickoff.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'home': {'id': teams[0]['teamId'], 'name': teams[0]['teamName']},
        'away': {'id': teams[1]['teamId'], 'name': teams[1]['teamName']},
        'source_finished': finished,
        'score_90': next(iter(scores)) if len(scores) == 1 else None,
        'score_issue': ('conflicting' if scores else 'missing') if finished and len(scores) != 1 else None,
    }


def read_rounds(rows, shortcut, expected_rounds):
    matches = []
    revisions = {}
    for row in rows:
        group = row['group']
        label = MATCHDAY.fullmatch(group['groupName'] or '')
        if not label or not 1 <= int(label[1]) <= expected_rounds:
            continue
        number = int(label[1])
        if group['groupOrderID'] != number or (row['leagueShortcut'], row['leagueSeason']) != (shortcut, SEASON):
            raise ValueError(f'{shortcut}: unexpected competition, season or round')
        changed = row['lastUpdateDateTime']
        if number not in revisions or datetime.fromisoformat(changed) > datetime.fromisoformat(revisions[number]):
            revisions[number] = changed
        matches.append(normalize_match(row))
    return matches, revisions


def refresh_competition(folder, competition, today):
    shortcut, name, rounds, per_round = competition
    source = f'getmatchdata/{shortcut}/{SEASON}'
    path = folder / f'{shortcut}.json'
    if path.exists():
        previous = json.loads(path.read_text(encoding='utf-8'))
        revisions = {int(key): value for key, value in previous['round_revisions'].items()}
        matches = previous['matches']
        # Poll active matchdays and rotate through the rest to pick up older corrections.
        nearby = {row['round'] for row in matches
                  if abs((datetime.fromisoformat(row['kickoff_utc']).date() - today).days) <= 2}
        to_check = nearby | {(today.toordinal() % rounds) + 1}
        for number in sorted(to_check):
            changed = fetch(f'getlastchangedate/{shortcut}/{SEASON}/{number}')
            if datetime.fromisoformat(changed) == datetime.fromisoformat(revisions[number]):
                continue
            updated, updates = read_rounds(fetch(f'{source}/{number}'), shortcut, rounds)
            if len(updated) != per_round or updates.keys() != {number}:
                raise ValueError(f'{shortcut}: unexpected fixtures for round {number}')
            matches = [row for row in matches if row['round'] != number] + updated
            revisions[number] = updates[number]
    else:
        matches, revisions = read_rounds(fetch(source), shortcut, rounds)
    if (Counter(row['round'] for row in matches) != {number: per_round for number in range(1, rounds + 1)}
            or len({row['id'] for row in matches}) != len(matches)):
        raise ValueError(f'{shortcut}: incomplete schedule or duplicate match IDs')
    return path, {
        'season': SEASON_LABEL,
        'competition': name,
        'source': f'{API}/{source}',
        'attribution': 'Data from OpenLigaDB (www.openligadb.de), licensed under ODbL 1.0',
        'license': LICENSE,
        'round_revisions': dict(sorted(revisions.items())),
        'matches': sorted(matches, key=lambda row: (row['kickoff_utc'], row['id'])),
    }


def describe(snapshots):
    lines = [
        f'# Live football results: {SEASON_LABEL}', '',
        f'[OpenLigaDB](https://www.openligadb.de) community data, licensed under [ODbL 1.0]({LICENSE}).',
        'GitHub Actions checks for updates daily. These snapshots have not been reconciled for rankings.',
        f'[Report a problem]({REPORT}) · [View refresh runs]({REPOSITORY}/actions/workflows/refresh-results.yml)', '',
        '| Competition | Fixtures | With a 90-minute score | Flagged | Latest scored fixture (UTC) |',
        '| --- | ---: | ---: | ---: | --- |',
    ]
    for path, snapshot in snapshots:
        rows = snapshot['matches']
        scored = [row['kickoff_utc'][:10] for row in rows if row['score_90'] is not None]
        flagged = sum(row['score_issue'] is not None for row in rows)
        lines.append(f'| [{snapshot["competition"]}](openligadb/{SEASON_DIR}/{path.name}) | {len(rows)} | {len(scored)} | '
                     f'{flagged} | {max(scored, default="Pending")} |')
    lines.extend(('', 'A flagged match is marked finished upstream but has conflicting or missing 90-minute scores.',
                  'Dates and home/away sides are source designations. The feed includes neither venue verification nor club crests.'))
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    folder = args.destination / 'openligadb' / SEASON_DIR
    today = datetime.now(timezone.utc).date()
    snapshots = [refresh_competition(folder, competition, today) for competition in COMPETITIONS]
    folder.mkdir(parents=True, exist_ok=True)
    for path, snapshot in snapshots:
        path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    readme = describe(snapshots)
    (args.destination / 'README.md').write_text(readme, encoding='utf-8')
    if summary := os.getenv('GITHUB_STEP_SUMMARY'):
        branch = f'{REPOSITORY}/blob/live-results'
        with Path(summary).open('a', encoding='utf-8') as stream:
            stream.write(readme.replace('](openligadb/', f']({branch}/openligadb/'))


if __name__ == '__main__':
    main()
