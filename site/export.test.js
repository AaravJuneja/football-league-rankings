import {test, expect} from 'bun:test';
import {mkdtempSync, writeFileSync, rmSync, existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {load} from './src/export.ts';
import {example} from './example.ts';

const release = () => ({...example(), kind: 'release'});

test('fixture round trips, including domestic profile, withheld table and deduction', () => {
  const input = JSON.parse(JSON.stringify(example()));
  const {divisions, pairs} = load(input, 'example');
  expect(input).toEqual(example());
  expect(divisions.filter(d => d.state === 'domestic')).toHaveLength(1);
  expect(divisions.some(d => d.finalTable.status === 'withheld')).toBeTrue();
  expect(divisions.some(d => d.finalTable.rows?.some(r => r.adjustment < 0))).toBeTrue();
  expect(pairs.filter(p => p.status === 'withheld')).toHaveLength(8);
  expect(pairs.filter(p => p.status === 'not_separated')).toHaveLength(23);
  expect(pairs.some(p => p.status === 'a_stronger' &&
    divisions.find(d => d.id === p.a).figures.whole.low < divisions.find(d => d.id === p.b).figures.whole.high)).toBeTrue();
  expect(() => load(release(), 'release')).not.toThrow();
});

test('not rated, without a shared estimate, rank, or match links', () => {
  const data = release();
  const d = data.divisions.at(-1);
  d.state = 'not_rated';
  d.reason = 'The list of clubs is not confirmed.';
  delete d.figures;
  for (const club of d.clubs) delete club.estimate;
  const other = data.divisions.find(x => x.id === d.evidence.opponents[0].division).evidence;
  other.opponents = other.opponents.filter(o => o.division !== d.id);
  other.direct.matches -= d.evidence.direct.matches;
  other.largest.share = other.largest.matches / other.direct.matches;
  d.evidence.direct = {matches: 0, ownClubs: 0};
  d.evidence.opponents = [];
  delete d.evidence.largest;
  expect(() => load(data, 'release')).not.toThrow();
  d.clubs[0].estimate = data.divisions[0].clubs[0].estimate;
  expect(() => load(data, 'release')).toThrow();
});

test('zero matches require a reason and forbid all calibration figures', () => {
  const data = release();
  const row = data.accuracy.calibration.at(-1);
  row.results = 0;
  delete row.observed;
  delete row.expected;
  expect(load(data, 'release').accuracy.calibration.at(-1)).toEqual(row);
  for (const field of ['observed', 'expected', 'standardized']) {
    row[field] = 0;
    expect(() => load(data, 'release')).toThrow();
    delete row[field];
  }
  delete row.reason;
  expect(() => load(data, 'release')).toThrow();
});

test('inclusive threshold and tied draws for either direction', () => {
  const data = release();
  const p = data.pairs[0];
  Object.assign(p, {aAhead: .955, bAhead: .044, status: 'a_stronger'});
  expect(() => load(data, 'release')).not.toThrow();
  Object.assign(p, {aAhead: .044, bAhead: .955, status: 'b_stronger'});
  expect(() => load(data, 'release')).not.toThrow();
  Object.assign(p, {aAhead: .044, bAhead: .95475, status: 'not_separated'});
  expect(() => load(data, 'release')).not.toThrow();
});

for (const [name, change] of Object.entries({
  'wrong version': d => d.version++,
  'extra field': d => d.divisions[0].clubs[0].estimate.rank = 1,
  'unknown state': d => d.divisions[0].state = 'ranked',
  'unsafe source': d => d.sources[0].url = 'javascript:alert(0)',
  'not a date': d => d.cutoff = '2025-02-30',
  'invalid chronology': d => d.computedOn = '2023-01-01',
  'wrong order': d => d.divisions.reverse(),
  'duplicate club': d => d.divisions[0].clubs[1].id = d.divisions[0].clubs[0].id,
  'missing pair': d => d.pairs.pop(),
  'duplicate pair': d => d.pairs[1] = d.pairs[0],
  'unknown ID': d => d.pairs[0].a = 'absent',
  'reversed IDs': d => [d.pairs[0].a, d.pairs[0].b] = [d.pairs[0].b, d.pairs[0].a],
  'missing bAhead': d => delete d.pairs[0].bAhead,
  'both ahead': d => d.pairs[0].bAhead = .8,
  'wrong verdict': d => d.pairs[0].status = 'b_stronger',
  'withheld number': d => d.pairs.at(-1).bAhead = 0,
  'domestic pair': d => Object.assign(d.pairs.at(-1), {...d.pairs[0], a:'stars', b:'twilight'}),
  'rank missing': d => delete d.divisions[0].rank,
  'rank scope': d => d.divisions[0].rank.of = 9,
  'rank endpoints': d => d.divisions[0].rank.best = 7,
  'domestic rank': d => d.divisions.at(-1).rank = d.divisions[0].rank,
  'domestic whole': d => d.divisions.at(-1).figures.whole = d.divisions[0].figures.whole,
  'wrong scale': d => d.divisions[0].figures.scale = 'own',
  'wrong thirds': d => d.divisions[0].figures.thirds.middle++,
  'invalid interval': d => d.divisions[0].figures.whole.low = .95,
  'wrong match count': d => d.divisions[0].evidence.direct.matches++,
  'missing note': d => d.divisions[1].evidence.domestic.notes.pop(),
  'missing link check': d => d.divisions[0].checks.pop(),
  'wrong share': d => d.divisions[0].evidence.largest.share = .95,
  'missing residual reason': d => delete d.accuracy.calibration.at(-1).reason,
  'positive results without observed share': d => delete d.accuracy.calibration[1].observed,
  'positive results without expected share': d => delete d.accuracy.calibration[0].expected,
  'residual with reason': d => d.accuracy.calibration.at(-1).standardized = 0,
  'missing score': d => d.accuracy.scores.pop(),
  'residual above its exact limit': d => d.accuracy.calibration[0].standardized = 2.600001,
  'untested third': d => {delete d.accuracy.calibration[8].standardized; d.accuracy.calibration[8].reason = 'No variance.';},
  'missing UEFA row': d => d.accuracy.calibration.shift(),
  'untested cup row of a placed division': d => {delete d.accuracy.calibration.at(-2).standardized; d.accuracy.calibration.at(-2).reason = 'No variance.';},
  'tested family without a limit': d => delete d.accuracy.limits.third,
  'wrong points': d => d.divisions[0].finalTable.rows[0].points++,
  'unbalanced goals': d => d.divisions[0].finalTable.rows[0].goalsFor++,
  'wrong games played': d => d.divisions[0].finalTable.rows[0].played++,
  'duplicate position': d => d.divisions[0].finalTable.rows[1].position = 1,
  'partial table': d => d.divisions[0].finalTable.rows.pop(),
})) test(`reject ${name}`, () => {
  const data = release();
  change(data);
  expect(() => load(data, 'release')).toThrow();
});

for (const [name, change, message] of [
  ['invented data', d => d.kind = 'example', 'Expected release data'],
  ['missing global', d => d.checks.pop(), 'Missing Release check'],
  ['repeated global', d => d.checks.push(d.checks[0]), 'Duplicate Release check'],
  ['failed global', d => d.checks[0].status = 'fail', 'known-answers: fail'],
  ['global under review', d => d.checks[1].status = 'review', 'log-loss-elo: review'],
  ['missing second tier', d => d.divisions[7].checks.pop(), 'Missing stars check calibration-cup'],
  ['repeated division', d => d.divisions[0].checks.push(d.divisions[0].checks[1]), 'Duplicate aster check'],
  ['failed division', d => d.divisions[0].checks[1].status = 'fail', 'direct-links: fail'],
  ['division under review', d => d.divisions[7].checks.at(-1).status = 'review', 'calibration-cup: review'],
]) test(`release command refuses ${name} before building`, () => {
  const cwd = mkdtempSync(join(tmpdir(), 'whole-table-'));
  try {
    const data = release();
    change(data);
    writeFileSync(join(cwd, 'test.json'), JSON.stringify(data));
    const result = spawnSync('node', [join(import.meta.dir, 'build.ts'), 'release', 'test.json'], {cwd, encoding: 'utf8'});
    expect(result.status).toBe(1);
    expect(result.stderr).toContain(message);
    expect(existsSync(join(cwd, 'dist'))).toBeFalse();
  } finally {
    rmSync(cwd, {recursive: true});
  }
});

const findings = () => {
  const data = {...example(), kind: 'findings'};
  const names = {'known-answers': 'Known-answer simulations', 'log-loss-elo': 'Log loss versus Elo', 'log-loss-base-rates': 'Log loss versus base rates',
    'calibration-uefa': 'UEFA calibration', 'calibration-thirds': 'League thirds calibration', 'starting-strength': 'Starting strength',
    'direct-links': 'Direct links', 'link-removal': 'Link removal', 'calibration-cup': 'Cup calibration'};
  for (const d of data.divisions) {
    for (const key of ['figures', 'rank']) delete d[key];
    Object.assign(d, {state: 'not_rated', reason: 'The forecasts failed a check.'});
    for (const club of d.clubs) delete club.estimate;
  }
  data.pairs = data.pairs.map(({a, b}) => ({a, b, status: 'withheld'}));
  const {calibration, differences} = data.accuracy;
  for (const [i, value] of [.98 - .99, .98 - 1.04].entries()) differences[i].value = value;
  calibration.find(r => r.group === 'top').standardized = 2.31;
  delete calibration.at(-1).reason;
  calibration.at(-1).standardized = .1;
  const show = (check, status, value, limit) => Object.assign(check, {status, values: [{label: 'Result', value, limit}]});
  const [, elo, base, uefa, thirds] = data.checks;
  show(elo, 'pass', '-0.010000', 'At most 0');
  show(base, 'pass', '-0.060000', 'Below 0');
  show(uefa, 'pass', '0.8300', 'At most 2.6000');
  show(thirds, 'fail', '2.3100', 'At most 2.3000');
  show(data.divisions[7].checks.at(-1), 'pass', '-0.2400', 'Absolute value at most 2.2000');
  show(data.divisions[8].checks.at(-1), 'pass', '0.1000', 'Absolute value at most 2.2000');
  for (const c of [...data.checks, ...data.divisions.flatMap(d => d.checks)]) c.name = names[c.id];
  return data;
};

test('findings report a failed check without placing a division', () => {
  expect(() => load(findings(), 'findings')).not.toThrow();
  expect(() => load(findings(), 'release')).toThrow('Expected release data');
  expect(() => load({...findings(), kind: 'release'}, 'release')).toThrow('calibration-thirds: fail');
});

const third = d => d.accuracy.calibration.find(r => r.group === 'top');
for (const [name, change, message] of [
  ['every check passing', d => {third(d).standardized = 1; Object.assign(d.checks[4], {status: 'pass', values: [{label: 'Result', value: '1.0000', limit: 'At most 2.3000'}]});}, 'No failed check'],
  ['a failure its figures do not show', d => third(d).standardized = 1, 'calibration-thirds disagrees'],
  ['a hidden failure', d => d.accuracy.calibration[0].standardized = -2.7, 'calibration-uefa disagrees'],
  ['a failure marked as under review', d => d.checks[4].status = 'review', 'calibration-thirds disagrees'],
  ['an unregistered check', d => d.checks.push({...d.checks[4], id: 'other'}), 'Unexpected Release check other'],
  ['an unregistered division check', d => d.divisions[0].checks.push({...d.checks[4], id: 'other'}), 'Unexpected aster check other'],
  ['a renamed failure', d => d.checks[4].name = 'UEFA calibration', 'calibration-thirds has the wrong name'],
  ['swapped figures', d => [d.checks[3].values, d.checks[4].values] = [d.checks[4].values, d.checks[3].values], 'disagrees'],
  ['a passing cup check marked as failed', d => d.divisions[8].checks.at(-1).status = 'fail', 'calibration-cup disagrees'],
  ['a missing pooled score', d => d.accuracy.scores[0].group = 'All matches', 'Missing All cross-division matches'],
  ['a pooled score that does not add up', d => d.accuracy.scores[0].model = 1, 'score does not add up'],
  ['a difference the scores do not show', d => d.accuracy.differences[0].value = -.02, 'Elo difference disagrees'],
  ['failed simulations', d => d.checks[0].status = 'review', 'known-answers did not pass'],
  ['a placed division', d => d.divisions[0] = {...example().divisions[0], rank: {best: 1, worst: 1, of: 1}}, 'must not place'],
  ['a club estimate', d => d.divisions[0].clubs[0].estimate = {value: .5, low: .4, high: .6}, 'estimate'],
]) test(`findings refuse ${name}`, () => {
  const data = findings();
  change(data);
  expect(() => load(data, 'findings')).toThrow(message);
});

test('the pooled score is found by name, not position', () => {
  const data = findings();
  data.accuracy.scores.reverse();
  expect(() => load(data, 'findings')).not.toThrow();
});
