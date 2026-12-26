// All names, results, checks and estimates are invented. No model runs here.
const panel = [
  ['aster', 'Aster League', 'Asterune', 18, .561, 1, 4],
  ['bells', 'Bellflower Division', 'Belloria', 20, .492, 2, 7],
  ['cloud', 'Cloudberry League', 'Nimboria', 20, .475, 3, 8],
  ['dusk', 'Duskvale First', 'Duskvale', 22, .523, 1, 6],
  ['feather', 'Featherlight League of the Thousand Floating Meadows', 'Plumerelle', 18, .509, 3, 6],
  ['glass', 'Glasswing Division', 'Glassaria', 20, .432, 5, 8],
  ['moon', 'Moonpetal League', 'Lunoria', 18, .539, 1, 5],
  ['stars', 'Starfruit Second', 'Glassaria', 20, .465, 3, 8],
  ['twilight', 'Twilight Second', 'Duskvale', 24, 0],
] as const;
const towns = 'Amberbell Bluepear Cloudsong Dewfall Everfox Firlight Glowstem Honeyfog Icebud Junemist Kitehill Lanternseed Mosswind Nightjar Opalroot Pixievale Quartzleaf Rainplum Starfinch Thistlenook Umbersky Violetbrook Wispwood Yarrowbelle'.split(' ');
const teams = 'Comets Kites Moons Spires Sprites Sparrows Lanterns Whistles Owls'.split(' ');
const visitors = ['Ámberbell Comets', 'Bluepear Association of Clockmakers, Stargazers and the Hidden Valley of Singing Lanterns Football Club',
  'Čloudsong Comets', 'Dewfałl Comets', 'Evérfox Comets', 'Firlight Comets', 'Glöwstem Comets', 'Honeyfog Comets',
  'Icebud Comets', 'June Mişt Comets', 'Kitehill Comets', 'Lãnternseed Comets'];
const estimate = (value: number, width: number) => ({value, low: value - width, high: value + width});
const source = {name: 'Example results book', url: 'https://example.org/'};
const pass = (id: string, name: string) => ({id, name, status: 'pass', summary: 'The example meets the test limit.', values: []});

export function example() {
  const divisions = panel.map(([id, name, country, n, centre, best, worst], i) => {
    const own = id === 'twilight';
    const size = Math.floor(n / 3);
    const clubs = towns.slice(0, n).map((town, j) => {
      const x = ((j * 7 + i) % n) / (n - 1) - .5;
      return {id: `${id}-${town.toLowerCase()}`, newcomer: j === 2,
        name: (i === 0 && visitors[j]) || `${town} ${teams[i]}`,
        estimate: estimate(centre + x * (.32 + .19*x*x + .06*Math.sin(i)) + .013*Math.sin(j*3), .08 + .01*(j%4))};
    });
    const rows = clubs.map(({id: club}, j) => {
      const won = 2*(n-j-1) - +(j !== n-1), lost = 2*j - +(j !== 0);
      const drawn = 2*(n-1) - won - lost;
      const adjustment = i === 0 && j === 4 ? -7 : 0;
      return {club, played: 2*(n-1), won, drawn, lost, goalsFor: won*2+drawn, goalsAgainst: lost*2+drawn,
        adjustment, points: won*3+drawn+adjustment};
    }).sort((a,b) => b.points - a.points).map((row, j) => ({...row, position: j+1}));
    const opponents = panel.flatMap(([division, name], j) => {
      if (j === i) return [];
      if (i === 8 || j === 8) return i+j === 11 ? [{division, name, cup: 3, uefa: 0}] : [];
      if (i === 7 || j === 7) return i+j === 12 ? [{division, name, cup: 34, uefa: 0}] : [];
      return [{division, name, cup: 0, uefa: 4 + (i+j)%6}];
    });
    const matches = opponents.reduce((total, o) => total + o.cup + o.uefa, 0);
    const largest = own ? 3 : 12;
    const missing = i === 1 ? 1 : 0;
    const tier = i >= 7 ? 2 : 1;
    return {id, name, country, tier, clubs,
      ...(own ? {state: 'domestic', reason: 'Only one club played another division. Without that club, no matches connect the two tiers.'}
        : {state: 'placed', rank: {best, worst, of: 8}}),
      figures: {scale: own ? 'own' : 'shared', thirds: {top: size, middle: n-2*size, bottom: size},
        ...(!own && {whole: estimate(centre, [.046, .071, .057, .064, .053, .061, .051, .075][i]), median: estimate(centre-.006, .063)}),
        top: estimate(centre+.12, .07), bottom: estimate(centre-.12, .075), middle: estimate(centre, .061),
        spread: estimate(.37+.06*Math.sin(i), .074)},
      evidence: {domestic: {expected: n*(n-1), used: n*(n-1)-missing, notes: missing ? ['One match was awarded without play.'] : []},
        window: {from: '2020/21', to: '2024/25'}, direct: {matches, ownClubs: own ? 1 : 7, latest: own ? '2025-01-20' : '2025-04-09'},
        opponents, outside: tier === 2 ? 0 : 17+i, largest: {clubs: [clubs[0].name], matches: largest, share: largest/matches}},
      checks: [pass('starting-strength', 'Changing the starting strength'), pass('direct-links', 'Matches against other divisions'),
        {id: 'link-removal', name: 'Removing links', status: own ? 'review' : 'pass',
          summary: own ? 'No cup matches remain after removing one club.' : 'The estimate stays within the limit.',
          values: [{label: 'Most connected club', value: `${largest + (tier === 1 ? 3 : 0)} matches removed`},
            {label: 'Domestic cups', value: '37 matches removed'}, {label: 'Example UEFA competition', value: '204 matches removed'}]},
        ...(tier === 2 ? [{...pass('calibration-cup', 'Cup forecasts'),
          ...(own && {status: 'review', summary: 'Too few cup matches to test.'})}] : [])],
      finalTable: i === 1 ? {status: 'withheld', reason: 'The organiser has yet to confirm the awarded result.'} :
        {status: 'verified', rows, source, notes: i === 0 ? ['Evérfox Comets lost seven points for fielding an ineligible player.'] : []}};
  });
  const pairs = panel.flatMap(([a,,,,x], i) => panel.slice(i+1).map(([b,,,,y]) => {
    if (b === 'twilight') return {a, b, status: 'withheld'};
    const delta = x-y;
    const aAhead = Math.round(4000/(1+Math.exp(-delta*39)))/4000;
    return {a, b, bAhead: 1-aAhead, status: aAhead >= .955 ? 'a_stronger' : aAhead <= .045 ? 'b_stronger' : 'not_separated',
      gap: estimate(delta, .075), aAhead};
  }));
  return {version: 1, kind: 'example', season: '2024/25', inputsFrom: '2020-08-01', cutoff: '2025-05-31', computedOn: '2026-12-20',
    model: {commit: 'example-revision', inputManifest: 'example-inputs', draws: 4000}, divisions, pairs,
    checks: [pass('known-answers', 'Tests with known strengths'), pass('log-loss-elo', 'Forecast scores against Elo'),
      pass('log-loss-base-rates', 'Forecast scores against base rates'), pass('calibration-uefa', 'UEFA forecasts'),
      pass('calibration-thirds', 'Forecasts by third')],
    accuracy: {seasons: ['2022/23','2023/24','2024/25'],
      scores: ['All cross-division matches', 'UEFA matches', 'Domestic cup matches', 'League matches', 'Starfruit Second cups', 'Twilight Second cups'].map((group, i) =>
        ({group, matches: [240, 222, 18, 9170, 16, 2][i], model: .98, elo: .99, baseRates: 1.04,
          ...(i > 3 && {note: 'This score does not decide placement.'})})),
      differences: ['Elo', 'Base rates'].map((against, i) => ({against, value: [-.01, -.06][i],
        byMatch: {low: -.092, high: .012}, byPairSeason: {low: -.11, high: .032}})),
      calibration: [
        ...panel.slice(0, 7).map(([, group,,, centre], i) => ({kind: 'uefa', group, results: 60 + 3*i,
          observed: centre + [-.023, .031, .008, -.012, .044, -.019, .015][i], expected: centre,
          standardized: [-.26, .58, .14, -.21, .83, -.35, .27][i]})),
        ...['top', 'middle', 'bottom'].map((group, i) => ({kind: 'third', group, results: 6110 + 40*i,
          observed: [.624, .497, .379][i], expected: [.618, .501, .381][i], standardized: [.71, -.44, -.29][i]})),
        {kind: 'cup', group: 'Starfruit Second', results: 16, observed: .375, expected: .402, standardized: -.24},
        {kind: 'cup', group: 'Twilight Second', results: 2, observed: .5, expected: .523, reason: 'Too few cup matches to test.'},
      ],
      limits: {uefa: 2.6, third: 2.3, cup: 2.2}},
    sources: [{...source, credit: 'Whole Table invented every name and figure in this example.', use: 'Illustration only.'}]};
}

if (import.meta.main) console.log(JSON.stringify(example(), null, 2));
