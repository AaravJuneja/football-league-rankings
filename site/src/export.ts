import { z } from 'zod';

const object = z.strictObject;
const id = z.string().regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/);
const text = z.string().regex(/\S/);
const url = z.url({protocol: /^https?$/});
const date = z.iso.date();
const season = z.string().regex(/^\d{4}\/\d{2}$/).refine(s => (+s.slice(0, 4) + 1) % 100 === +s.slice(5));
const count = z.int().nonnegative();
const positive = z.int().positive();
const share = z.number().min(0).max(1);
const difference = z.number().min(-1).max(1);
const interval = object({low: z.number(), high: z.number()}).refine(x => x.low <= x.high);
function estimate(n: z.ZodNumber) {
  return object({value: n, low: n, high: n}).refine(x => x.low <= x.value && x.value <= x.high, 'Invalid estimate range');
}
const absolute = estimate(share);
const relative = estimate(difference);
const thirds = object({top: positive, middle: positive, bottom: positive});
const identity = {id, name: text};
const citation = {name: text, url};
const checks = z.array(object({
  ...identity, status: z.enum(['pass', 'fail', 'review']), summary: text,
  values: z.array(object({label: text, value: text, limit: text.optional()})),
})).min(1);
const evidence = object({
  domestic: object({expected: count, used: count, notes: z.array(text)}),
  window: object({from: season, to: season}),
  direct: object({matches: count, ownClubs: count, latest: date.optional()}),
  opponents: z.array(object({name: text, division: id, uefa: count, cup: count})),
  outside: count,
  largest: object({clubs: z.array(text).min(1), matches: positive, share}).optional(),
});
const finalTable = z.discriminatedUnion('status', [
  object({status: z.literal('withheld'), reason: text}),
  object({status: z.literal('verified'), source: object(citation), notes: z.array(text),
    rows: z.array(object({position: positive, club: id, played: count, won: count, drawn: count,
      lost: count, goalsFor: count, goalsAgainst: count, adjustment: z.int(), points: z.int()}))}),
]);
const club = {...identity, newcomer: z.boolean()};
const common = {...identity, country: text, tier: positive, evidence, finalTable, checks};
const division = z.discriminatedUnion('state', [
  object({...common, state: z.literal('placed'), reason: text.optional(),
    rank: object({best: positive, worst: positive, of: positive}),
    figures: object({scale: z.literal('shared'), whole: absolute, median: absolute, spread: absolute,
      top: absolute, middle: absolute, bottom: absolute, thirds}),
    clubs: z.array(object({...club, estimate: absolute})).min(3)}),
  object({...common, state: z.literal('domestic'), reason: text,
    figures: object({scale: z.literal('own'), spread: absolute, top: relative, middle: relative, bottom: relative, thirds}),
    clubs: z.array(object({...club, estimate: relative})).min(3)}),
  object({...common, state: z.literal('not_rated'), reason: text, clubs: z.array(object(club))}),
]);
const pair = z.discriminatedUnion('status', [
  object({a: id, b: id, status: z.literal('withheld')}),
  object({a: id, b: id, status: z.enum(['a_stronger', 'b_stronger', 'not_separated']), gap: relative, aAhead: share, bAhead: share}),
]);
const loss = z.number().nonnegative();
const group = {group: text, kind: z.enum(['uefa', 'third', 'cup'])};
const measured = {...group, results: positive, observed: share, expected: share};
const calibration = z.union([
  object({...group, results: z.literal(0), reason: text}),
  object({...measured, reason: text}),
  object({...measured, standardized: z.number()}),
]);
const accuracy = object({
  seasons: z.tuple([z.literal('2022/23'), z.literal('2023/24'), z.literal('2024/25')]),
  scores: z.array(object({group: text, matches: positive, model: loss, elo: loss, baseRates: loss, note: text.optional()})).length(6),
  differences: z.array(object({against: text, value: z.number(), byMatch: interval, byPairSeason: interval})).length(2),
  calibration: z.array(calibration).min(1),
  limits: object({uefa: loss.optional(), third: loss.optional(), cup: loss.optional()}),
});
const schema = object({
  version: z.literal(1), kind: z.enum(['example', 'release', 'findings']), season: z.literal('2024/25'),
  inputsFrom: date, cutoff: date, computedOn: date,
  model: object({commit: text, inputManifest: text, draws: positive}),
  divisions: z.array(division).length(9), pairs: z.array(pair).length(36), checks, accuracy,
  sources: z.array(object({...citation, credit: text, use: text, licence: text.optional(), licenceUrl: url.optional()})
    .refine(s => Boolean(s.licence) === Boolean(s.licenceUrl), 'Incomplete licence')).min(1),
});

export type Export = z.infer<typeof schema>;
export type Division = Export['divisions'][number];
export type Rated = Exclude<Division, {state: 'not_rated'}>;
export type Placed = Extract<Division, {state: 'placed'}>;
export type Estimate = z.infer<typeof absolute>;

function requireValid(ok: unknown, message: string): asserts ok {
  if (!ok) throw new Error(message);
}

function unique(values: string[], label: string) {
  requireValid(new Set(values).size === values.length, `Duplicate ${label}`);
}

function alphabetical(list: {name: string}[], label: string) {
  const collator = new Intl.Collator('en', {sensitivity: 'base'});
  requireValid(list.every(({name}, i) => !i || collator.compare(list[i-1].name, name) <= 0), `${label} must be alphabetical`);
}

function validateTable({id, finalTable, clubs, evidence}: Division) {
  if (finalTable.status === 'withheld') return;
  const {rows} = finalTable;
  unique(rows.map(r => r.club), `${id} final table club`);
  requireValid(rows.length === clubs.length, `${id}: incomplete final table`);
  for (const [i, row] of rows.entries()) {
    requireValid(row.position === i + 1 && clubs.some(c => c.id === row.club), `${id}: invalid position or club`);
    requireValid(row.played === row.won + row.drawn + row.lost &&
      row.points === 3 * row.won + row.drawn + row.adjustment, `${id}: invalid record for ${row.club}`);
  }
  const sum = (key: 'won'|'lost'|'drawn'|'played'|'goalsFor'|'goalsAgainst') => rows.reduce((s, r) => s + r[key], 0);
  requireValid(sum('won') === sum('lost') && sum('drawn') % 2 === 0 && sum('goalsFor') === sum('goalsAgainst') &&
    sum('played') === 2 * evidence.domestic.expected, `${id}: final table totals disagree`);
}

function validateEvidence(d: Division, data: Export) {
  const {window, domestic, direct, largest, opponents} = d.evidence;
  const fail = `${d.id}: inconsistent match evidence`;
  requireValid(window.from <= window.to && window.to <= data.season && domestic.used + domestic.notes.length === domestic.expected, fail);
  unique(opponents.map(o => o.division), `${d.id} opponent`);
  for (const o of opponents) {
    const other = data.divisions.find(x => x.id === o.division);
    requireValid(other && other !== d && other.name === o.name && o.uefa + o.cup > 0, fail);
    const reverse = other.evidence.opponents.find(x => x.division === d.id);
    requireValid(reverse && reverse.cup === o.cup && reverse.uefa === o.uefa, fail);
  }
  requireValid(opponents.reduce((s, o) => s + o.uefa + o.cup, 0) === direct.matches, fail);
  if (!direct.matches) {
    requireValid(!direct.latest && !largest && !direct.ownClubs && d.state !== 'placed', fail);
    return;
  }
  requireValid(direct.latest && data.inputsFrom <= direct.latest && direct.latest <= data.cutoff && largest &&
    direct.ownClubs >= largest.clubs.length && direct.ownClubs <= direct.matches, fail);
  unique(largest.clubs, `${d.id} most-linked club`);
  const others = direct.ownClubs - largest.clubs.length;
  const remaining = direct.matches - largest.clubs.length * largest.matches;
  requireValid(remaining >= others && remaining <= others * (largest.matches - 1) &&
    Math.abs(largest.share - largest.matches / direct.matches) < 1e-10, fail);
}

export function load(raw: unknown, kind: Export['kind']): Export {
  const data = schema.parse(raw);
  requireValid(data.kind === kind, `Expected ${kind} data, received ${data.kind}`);
  requireValid(data.inputsFrom <= data.cutoff && data.cutoff <= data.computedOn, 'Invalid date order');
  function validateChecks(list: Export['checks'], scope: string, required: string[], mustPass: boolean) {
    unique(list.map(c => c.id), `${scope} check`);
    for (const id of required) requireValid(list.some(c => c.id === id), `Missing ${scope} check ${id}`);
    if (mustPass && kind === 'release') for (const c of list) {
      requireValid(c.status === 'pass', `${scope} check ${c.id}: ${c.status}`);
    }
  }
  validateChecks(data.checks, 'Release', ['known-answers', 'log-loss-elo', 'log-loss-base-rates', 'calibration-uefa', 'calibration-thirds'], true);
  const {divisions, pairs} = data;
  alphabetical(divisions, 'Divisions');
  unique(divisions.map(d => d.id), 'division');
  unique(divisions.flatMap(d => d.clubs.map(c => c.id)), 'club');
  const placed = divisions.filter(d => d.state === 'placed');
  for (const d of divisions) {
    alphabetical(d.clubs, d.id);
    const required = ['starting-strength', 'direct-links', 'link-removal'];
    if (d.tier === 2) required.push('calibration-cup');
    validateChecks(d.checks, d.id, required, d.state === 'placed');
    if (d.state === 'placed') {
      const {best, worst, of} = d.rank;
      requireValid(best <= worst && worst <= of && of === placed.length, `${d.id}: invalid rank`);
    }
    if (d.state !== 'not_rated') {
      const {top, middle, bottom} = d.figures.thirds;
      requireValid(top === Math.floor(d.clubs.length / 3) && bottom === top && top + middle + bottom === d.clubs.length,
        `${d.id}: incorrect thirds`);
    }
    validateTable(d);
    validateEvidence(d, data);
  }
  unique(pairs.map(p => `${p.a}/${p.b}`), 'pair');
  for (const p of pairs) {
    const a = divisions.find(d => d.id === p.a), b = divisions.find(d => d.id === p.b);
    requireValid(a && b && p.a < p.b, `Invalid pair ${p.a}/${p.b}`);
    requireValid((p.status === 'withheld') === (a.state !== 'placed' || b.state !== 'placed'), 'Pair disagrees with placement');
    if (p.status !== 'withheld') requireValid(p.aAhead + p.bAhead <= 1 + 1e-12 &&
      (p.status === 'a_stronger') === (p.aAhead >= .955) && (p.status === 'b_stronger') === (p.bAhead >= .955),
      'Pair disagrees with draw shares');
  }
  unique(data.accuracy.scores.map(s => s.group), 'forecast group');
  unique(data.accuracy.differences.map(d => d.against), 'benchmark');
  const {calibration, limits} = data.accuracy;
  if (kind !== 'example') {
    const expected = [...divisions.map(d => `${d.tier === 2 ? 'cup' : 'uefa'}/${d.name}`), 'third/top', 'third/middle', 'third/bottom'];
    requireValid(expected.sort().join() === calibration.map(r => `${r.kind}/${r.group}`).sort().join(), 'Incorrect calibration groups');
  }
  if (kind === 'findings') {
    const status = (id: string) => data.checks.find(c => c.id === id)!.status;
    requireValid(data.checks.some(c => c.status === 'fail'), 'No failed check: build a release');
    requireValid(divisions.every(d => d.state === 'not_rated'), 'Findings must not place a division');
    for (const [family, check] of [['uefa', 'calibration-uefa'], ['third', 'calibration-thirds']] as const) {
      const limit = limits[family];
      const within = limit !== undefined && calibration.every(r => r.kind !== family || ('standardized' in r && Math.abs(r.standardized) <= limit));
      requireValid(within === (status(check) === 'pass'), `${check} disagrees with its figures`);
    }
    for (const [against, check] of [['Elo', 'log-loss-elo'], ['Base rates', 'log-loss-base-rates']]) {
      const value = data.accuracy.differences.find(d => d.against === against)?.value;
      requireValid(value !== undefined && (value < 0 || (value === 0 && against === 'Elo')) === (status(check) === 'pass'),
        `${check} disagrees with its figures`);
    }
  }
  if (kind === 'release') {
    for (const row of calibration) {
      if (row.kind === 'cup' && !placed.some(d => d.name === row.group)) continue;
      const limit = limits[row.kind];
      requireValid('standardized' in row && limit !== undefined && Math.abs(row.standardized) <= limit,
        `${row.group}: ${row.kind} calibration is untested or exceeds its limit`);
    }
  }
  return data;
}
