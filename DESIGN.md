# Design and brand brief

**Status:** The 26 December 2026 frontend uses Kickoff. The first release scope and Kickoff specifications below supersede the earlier visual proposals in this brief. The research record stays in [FINDINGS.md](FINDINGS.md), [METHODOLOGY.md](METHODOLOGY.md), [RANKING-SYSTEMS.md](RANKING-SYSTEMS.md), [DATA.md](DATA.md), and [HOSTING.md](HOSTING.md); [PLAN.md](PLAN.md) carries the decisions into the research sequence.

**Kickoff.** The opening artwork moves with the scroll. In Switch play the ball crosses the lettering, passes through all nine scarves and lands on a line like the range marker in the comparison. Home and away gives each division a distinct scarf. Off the ball introduces the method, Over the wall the forecast checks, World in motion the data and Through the middle the collection. Readers can jump directly to the text. The tables stay still and the six individual prints retain their play controls. See [site assets](site/ASSETS.md#kickoff) for the artwork and type.

### Kickoff specifications

- **Type and colour.** Barlow Condensed Black for headlines and estimates, DM Sans for reading and tables. Cream `#fff6da` paper, ink `#161334`, cobalt `#2618ec` for the range, orange `#ff5118` for the estimate. Each scarf follows the alphabetical roster independently of the ranking. The same pattern identifies the division in the opening, on the index and in pair comparisons.
- **Reading the chart.** Keep the scale visible as the rows scroll. The index zooms in around 50% to fit the widest interval. Placed profiles use 0% to 100% for both group and club estimates. A domestic profile centres on its own median in percentage points. Every mark has a written value and range.
- **Navigation.** The opening links directly to the content. On league pages readers can jump to comparisons, evidence and standings. Returning to all divisions highlights the division they came from. On phones, the final table puts club and points above the match record. Only the observed standings show numbered rows.

The preview uses invented examples. Figures from ClubElo in the earlier research sketches are labelled as references. No project ranking exists yet.

## 1. What the product is

**Subject.** The playing strength of entire senior men's domestic leagues, measured across every club in the league, with history going as far back as the checked results support.

**Audience.** Football readers who already argue about league strength (fans, writers, analysts, scouts) and want something more defensible than a coefficient table or a top-five comparison. The secondary audience is the technically curious reader who opens the method and the data.

**Primary job.** Answer "how strong is this league, top to bottom, and how sure can anyone be?" in one view, and make the second half of that question as visible as the first.

**What makes it different.** [Opta](RANKING-SYSTEMS.md#opta-power-rankings) already ranks leagues worldwide from whole rosters. [Beaumont and Betalzer](RANKING-SYSTEMS.md#lessons-from-newer-systems) already show uncertainty, and Betalzer ranks some leagues only within themselves when links are weak. None of those ideas is unique here. Whole Table brings together:

1. every club in every league, checked against the official roster and counted equally, so a strong top cannot stand in for a weak bottom;
2. a public account of the matches behind each position, and what happens when the biggest link is removed ([METHODOLOGY.md, how leagues are connected](METHODOLOGY.md#how-leagues-are-connected));
3. a domestic profile for small and lower-tier leagues that cannot be placed.

The design exists to make points 2 and 3 feel like features rather than apologies.

### First release scope

The first release is an **experimental comparison of the nine audited European divisions** ([PLAN.md](PLAN.md#first-release)). It uses this brief with a smaller surface:

- **One comparison, one region.** Show a single European register with ranges, and give all nine divisions equal prominence. Add a domestic section only if a division is withheld from the comparison, with the reason. Leave out the worldwide register.
- **"Experimental" sits beside the title,** with one sentence: "These estimates are still being tested, and the ranges show how uncertain they are."
- **Uncertainty is explained in words.** When neither league comes out ahead in at least 95.5% of model draws, write "The results do not separate these leagues." That does not mean they are equal. Overlapping ranges do not decide it, so never derive this from the chart. Do not number the rows.
- **Rank ranges name their scope,** such as "3rd to 6th of the 9 divisions compared". The count drops if a division is withheld.
- **Each league page** has the whole table, thirds, the matches the comparison rests on, and its observed final table where that table has been verified.
- **Observed and estimated figures are labelled in words,** such as "Estimate" and "Final table".
- **Works without JavaScript.** The chart, its table and every explanation are in the page itself.
- **Invented data until release.** Design with fictional clubs and leagues, marked as an example on the page, so that a screenshot cannot pass for a finding.
- **Title:** Whole Table. The illustrated title gives way to a text heading.
- **Left for later:** head-to-head views, reordering by thirds, and season-by-season history.

## 2. Working identity

### Public title: Whole Table

Whole Table describes what the comparison includes: clubs from the top to the bottom of each league. Pair the title with a description of league strength so it is clear that the main view compares leagues, rather than showing ordinary standings.

### Earlier working name: Soundings

A sounding is a measured depth at one point. Charts print soundings only where someone has actually measured, date the surveys, grade their reliability, and leave unsurveyed water visibly blank rather than guessing.

That maps onto this project unusually closely:

- **Depth** is the product's central claim: league strength across the whole roster, not the top of the table.
- **Measured where measured** is the evidence rule: positions exist only where cross-league results exist.
- **Dated surveys** match the observation dates, archived versus reconstructed snapshots, and series breaks the research insists on.
- **Unsurveyed is a state, not a value**, which is exactly the distinction PLAN.md's first gate asks for: insufficient evidence must never read as a low rank.

The project already uses "anchoring" for external links. That overlap helps the vocabulary but is a trap for imagery; see the restraint rules in section 6.

The chart design keeps these ideas. Whole Table is the public title because it is easier to understand without the nautical reference.

### Alternatives considered

| Name | Strength | Why it is not the lead |
| --- | --- | --- |
| **On the Level** | Honesty plus the pyramid sense of "level". | An idiom first and a name second; reads as a column title. |
| **Common Ground** | Literal: leagues compared through shared opponents. | Very generic and heavily used; weak recall. |
| **Depth Chart** | Depth plus chart. | Owned by American football roster vocabulary. |

### Positioning and core copy

- **Strapline:** Whole-league strength, measured as far as the results reach.
- **One sentence:** Whole Table compares men's domestic football leagues with equal weight for every club and shows where the results support a comparison.
- **Homepage introduction:** A league is as strong as its whole table. We rate every club from confirmed results, then place leagues against each other only as far as match results connect them, directly or through other leagues. Where the connection is too thin, we say so instead of guessing.
- **Why positions move slowly:** Matches between clubs from different leagues say most about how leagues compare. Domestic results mainly change the picture inside a league.

The last line answers a real expectation gap. Domestic results can shift a league's estimate a little when the model is refitted, but most of the evidence about its level comes from matches against other leagues. A reader who expects a "live" league table may see little movement between continental matchdays unless the product explains why.

### Interface vocabulary

The chart uses the visual conventions of a survey. Interface copy stays plain.

| Concept | Interface wording | Never write |
| --- | --- | --- |
| Placed against leagues in other regions | **Placed worldwide** | "Global rank" for a league without one |
| Placed only within a confederation | **Placed in Asia** (or the region's name) | A worldwide ordinal |
| Internal spread only | **Domestic profile** | "Unranked", "Bottom", "N/A" |
| Too little usable domestic evidence | **Not rated for 2025/26** | "0", a dash, or an empty rank cell |
| Season still being played | **2026/27 so far** with the as-of date | A finished-looking profile with no date |
| Position uncertainty | **5th to 9th** | A single ordinal when the range spans more than one place |
| Neither league ahead in 95.5% of draws | **The results do not separate these leagues** | "Joint 5th", or an order implied by row numbers |
| Method still being tested | **Experimental** | "Beta", or no label |
| Roster not yet fully rated | **Position withheld until every club has enough rated matches. {n} clubs need more match evidence.** | "Whole table" for a partial roster |
| Refresh | **Updated after confirmed results** | "Live" (reserved unless in-play ratings ever ship) |
| Third-party ratings | **ClubElo rating (reference)** | Anything that merges it with project estimates |
| Rating calculated later from dated inputs | **Reconstructed** | Presenting it as what was published at the time |

State sentences, written once and reused everywhere:

- **Placed worldwide.** Match results connect this league to leagues in other regions, directly or through other leagues, strongly enough to place it.
- **Placed in {region}.** Match results connect it to other leagues in {region}, but the links beyond {region} are too thin for a worldwide position.
- **Domestic profile.** Its results show how its clubs compare with each other. The match results connecting it to other leagues are too thin to place it.
- **Not rated for {season} as of {date}.** Followed by exactly one reason:
  - {missing} of {played} played fixtures have no confirmed result.
  - {n} of {clubs} clubs have too few rated matches.
  - The season's club list is not confirmed.

An in-progress season adds one line under its state sentence: **{season} so far: {played} of {scheduled} fixtures played.** While most of a league's clubs are rated mainly from earlier seasons, it adds: **Early-season estimates lean on last season's results.** "Too thin" and "too few" are set by the thresholds in [PLAN.md section 3](PLAN.md#3-audit-external-links-and-compare-methods); the copy never states a number the method has not fixed.

Empty and error states give direction in the product's voice: "No confirmed results since 3 May. The next fixture is 10 May." Errors do not apologize.

## 3. Information hierarchy

### What every league-season must carry

This is the **evidence ledger**. It is the contract between method and design: a candidate method that cannot fill it cannot be published, whatever its forecast scores. PLAN.md section 3 adopts it as a required output.

| Group | Fields |
| --- | --- |
| Identity | Competition, tier, group or conference if split, season label, calendar type, roster basis (completed-season membership, or current membership on the as-of date), observation cutoff or as-of date. |
| Season status | Completed, in progress, or truncated; played versus scheduled fixtures; share of each club's rated matches that come from earlier seasons or another division; clubs new to the data. |
| State | Placed worldwide, placed in a region, domestic profile, or not rated. Region name where relevant; for not rated, the single reason. |
| Position | Rank range among the divisions shown on that scale, with their number, never a bare ordinal; the estimated gap to named neighbours. |
| Whole table | Whole-roster estimate with interval; top, middle, and bottom thirds; median; spread; every club's estimate with interval. |
| Domestic evidence | Scored versus expected fixtures (versus played fixtures for a season in progress); awarded, abandoned, and corrected results; playoff and regular-season denominators kept apart. |
| Connections | Direct matches against other leagues in the rating window; leagues reached only through intermediate leagues and the number of steps; cross-tier cup matches; promotion and relegation continuity, recorded separately; number of distinct opponent leagues and of own clubs involved; share of the match links from the single largest contributing club; date of the latest match link; how far the rank range moves when the largest bridge club or tournament is removed or the starting ratings shift. |
| Provenance | Sources, source vintage, archived or reconstructed, model and input versions. |
| Freshness | Latest confirmed result included, latest rating revision, and the reason for the most recent movement: a match, a correction, a membership change, another league's result, or a method revision. |
| History | Comparison panel, roster-size changes, adjacent-season comparison for continuing clubs where supported, and gaps from changes in sources, formats, methods, or the match network. |

Which fields each state shows when the roster has enough evidence. "Own scale" means relative to the league's own median, with no axis shared with any other league. "Withheld" means the method may compute it internally, but it is never published for that state. The [in-progress roster rule](#seasons-in-progress) can also withhold figures within a state.

| Group | Placed worldwide | Placed in a region | Domestic profile | Not rated |
| --- | --- | --- | --- | --- |
| Identity, season status, provenance, freshness | Shown | Shown | Shown | Shown |
| State | Shown | Shown, with region | Shown | Shown, with reason |
| Position | Worldwide rank range and gaps | Regional rank range and gaps | Withheld | Withheld |
| Whole table | Common scale | Regional scale | Own scale | Withheld |
| Domestic evidence | Shown | Shown | Shown | Shown; it usually explains the state |
| Connections | Shown in full | Shown in full, plus what is missing for a worldwide position | Whatever links exist, framed as "what would place it" | Shown if any exist |
| History | Where history exists | Where history exists | Where history exists | Status and gaps |

### What counts as a connection

The [comparison network](METHODOLOGY.md#how-leagues-are-connected) has several kinds of link, and they are not equal.

- **Direct match links:** official competitive matches between clubs from the two leagues, including continental, intercontinental, cross-border, and cross-tier cup matches.
- **Indirect match links:** chains of such matches through other leagues. They count toward placement. The ledger reports how many steps they take and how concentrated they are, because a long or single-club chain is where a sparse link can dominate the error.
- **Promotion and relegation continuity:** a club carrying its rating from one division to another. The rating model may use it, since a club's rating follows the club, but it cannot place a division on its own: squads change between seasons. A division whose only links are clubs changing tier gets a domestic profile.
- **Not connections:** friendlies, national-team results, player moves, valuations, and finances. They may be studied as features under [METHODOLOGY.md](METHODOLOGY.md#candidate-methods), not used as links for placement.

For the first release, a placed division needs direct matches against other divisions, and indirect links only add evidence. How thin is too thin beyond that is a threshold for the method evaluation. The policy fixed here is only which kinds of evidence can meet it: match links, direct or indirect.

### Seasons in progress

Ratings are continuous through a season, so a league's profile is published from the first round rather than waiting for the season to end. Each published view has one as-of date. A league that is mid-season, between seasons, or missing rounds on that date says so in its season status. Completed seasons use the completed-season roster at the observation cutoff and become the history.

- A club rated mainly from earlier seasons or another division is drawn with its wider interval, and the whole-table interval widens with it.
- A club with too few rated matches of its own (a threshold for section 3) is drawn as an open tick with no estimate. Until every eligible club has enough, the whole-table estimate, thirds, median, and position are withheld. The page may show a qualified figure labelled "Rated clubs only ({k} of {n})", never drawn on a shared scale or ranked. The last completed season's position belongs to a different roster and stays in history.
- Missing results count against the fixtures played so far, not the full schedule. Results that are missing at the end of a completed season stay visible in the ledger and, above a threshold, make that season not rated.

**Thirds, not a fixed top ten.** A fixed count covers different shares of leagues of different sizes ([METHODOLOGY.md](METHODOLOGY.md#what-a-league-rating-should-mean)). The top, middle, and bottom are the top, middle, and bottom thirds of the season's clubs by estimate; when a roster does not divide by three, the remainder goes to the middle third. This is a presentation rule and can change if the method evaluation shows a better summary.

### Reading order

1. **Name, season, state sentence.** Before any number, the reader learns what kind of claim the page makes.
2. **The whole table.** Every club drawn on one line, with the thirds bracketed.
3. **Position** as a range, only if the state allows one.
4. **Evidence ledger,** summarized in one plain sentence first, the table second.
5. **History.** Every season the checked data supports, with the first season stated and breaks drawn as gaps.
6. **Sources and how to dispute** a result, identity, or position.

### The index: three registers, one scale

There is no single list from 1 to N. The index is a chart with three registers.

- **Worldwide.** Leagues placed on the common scale. Each row is a strip of club ticks on the shared horizontal axis, a whole-table marker with its interval, and a rank range in the left margin.
- **Regional.** One block per region, each with its own axis labelled with the region. A regional axis does not align with the worldwide one, and the drawing makes that obvious: it is offset and shorter, and its numbers are relative to the region.
- **Domestic profiles.** An alphabetical register by country and tier. Each league gets a small strip centred on its own median with no shared axis numbers. Where the common axis would be, the row shows a hatched band: there is no common scale here.
- **Not rated** sits in a short closing list naming what is missing.

Leagues awaiting a fully rated roster sit in a closing group within their register. They show open ticks for the clubs without estimates and omit the whole-table marker and position range.

Sorting never mixes registers. A domestic profile is never drawn below the last placed league, because position on the page would then read as strength.

**Ordering control.** "Order by: whole table, top third, middle third, bottom third". Re-ordering is the product's one animated moment: rows slide to their new positions over about 400 ms so the reader sees which leagues swap when the measure changes. The research shows this happens in practice (Brazil and the Netherlands reverse between Opta's all-club and top-ten summaries; Italy has more strong clubs than Spain despite a lower median; see [FINDINGS.md section G](FINDINGS.md#g-major-league-comparisons)). With reduced motion the rows swap instantly and the changed ranges are briefly outlined.

### Head-to-head comparisons

These are late-stage features (see [PLAN.md section 5](PLAN.md#5-late-stage-head-to-head-comparisons)). Both **club versus club** and **league versus league** have two separate blocks:

- **Matches played:** recorded results, shown only from sources the project may display. The block states its coverage ("Meetings in our records since {date}"). Where no displayable source covers the pairing, it says "No match list available for these clubs" rather than implying they never met.
- **Estimate as of {date}:** model output. Shown only where the evidence puts both sides on one scale.

**Dates.** Every comparison uses one as-of date for both sides.
- **Current:** the latest published date available for both sides.
- **Historical snapshot:** both sides at the same earlier date. It is shown only if ratings for both are published for that date and both were on a shared scale then. It carries that date, each side's season status, and any source or model break near it.
- **Not offered:** comparisons across different dates, such as 2018/19 Club A against 2024/25 Club B, or a league's 2016/17 table against another's 2025/26. The scale is not stable across seasons and source breaks, so the two sides cannot share one.

**When an estimate is shown.** Both sides must be on a shared scale:

| Both sides are | Estimate |
| --- | --- |
| In the same division | Shown |
| In divisions that are both placed worldwide | Shown |
| In divisions that are both placed in the same region | Shown |
| Any other combination: different regions with no worldwide placement, a domestic profile against another league, or anything not rated | Withheld, with this sentence: "No estimate across these leagues. The results connecting {league A} and {league B} are too thin to put them on one scale." |
| Either side includes a club without enough rated matches | Withheld for that club, or for that league's whole roster |

**Club versus club.**

- **Matches played** lists competitive meetings through the as-of date in records the project may display. Each has its date, competition, round, and venue, and the 90-minute result first; extra time and kicks are noted after it. The summary counts 90-minute wins, draws, and losses and says how many meetings that is.
- **Estimate as of {date}** gives win, draw, and loss probabilities at 90 minutes as italic ranges. It defaults to a neutral ground, with a switch for either club's home. It also shows each club's season status, plus one sentence on the connection, such as "Their leagues met in [n] matches in 2025/26."
- **Never shown:** predicted scorelines, odds, or betting language.

**League versus league.**

- **Estimate as of {date}** draws both whole tables on the shared axis, one above the other, with their thirds. It then gives:
  - italic interval differences for the whole table, the median, and each third;
  - the full-roster expected result: expected points per match for league A if every club of A played every club of B home and away, at 90 minutes.
- **Matches played** shows matches between the two leagues' clubs in the rating window, from displayable records. It gives the 90-minute record, the number of clubs involved on each side, the largest single club's share, and the latest date. It also notes that these matches involve qualifiers and cup entrants, mostly from the upper part of each league, so they are not a whole-roster result.
- **Without a shared scale,** show each available domestic profile around its own median. Keep the axes separate and give the reason the estimate is withheld. Matches played still appear where displayable records exist.
- **History** is a series of historical snapshots. Each season compares both leagues at the same observation date for that season, and only where both shared a scale then. Other seasons are gaps, and source breaks are drawn as in the history strip.

## 4. Layout examples

These wireframes show structure. Where a value would be a project estimate it is written as a placeholder (`[est]`, `[range]`). The only numbers are cited reference values, labelled with their source.

### Index, desktop

```text
Whole Table                                 Leagues   Method   Data   Disputes

A league is as strong as its whole table. We rate every club from confirmed
results, then place leagues only as far as match results connect them.

Order by  (whole table) top third  middle third  bottom third
Season    (2026/27 so far, as of [date])  completed seasons v

PLACED WORLDWIDE                                   common scale, weaker  >  stronger
[range]  League A   |  ı ıı ı|ı ıı ı ı|ıı ı  ı   |  [====o====]
[range]  League B   |    ı ı ıı|ı ıı ıı|ı ı ı    |      [===o===]
[range]  League C   |ı   ıı ı ı|ı ı ıı |ı ı  ı   |    [=====o=====]

PLACED IN ASIA                     Asia scale only, not comparable with the above
   [range]  League D        ı ı ıı|ı ıı ı|ı ı ı    [==o==]

DOMESTIC PROFILES                  each drawn around its own median, no common scale
   League E (Country, tier 1)    ı ı|ıı ı ı|ı ı     ////////////////////////////
   League F (Country, tier 2)   ı  ı|ı ıı ı|ı  ı    ////////////////////////////

NOT RATED FOR 2026/27 AS OF [DATE]
   League G: [missing] of [played] played fixtures have no confirmed result.
```

Register headings stay in sentence case in the build; the capitals above are a wireframe convention only. `ı` marks a club, `|` brackets the thirds, `o` is the whole-table estimate, `=` its interval, `/` the no-common-scale hatch. A row whose league is between seasons or missing rounds on the as-of date carries its season status after the name.

### League-season page, desktop

The reference block uses ClubElo's 1 June 2025 snapshot exactly as summarized in [FINDINGS.md section F](FINDINGS.md#f-la-liga-case-study), which notes that these are calculations from the snapshot currently served, not a preserved copy of what visitors saw then. Project fields are placeholders.

```text
La Liga 2024/25                                    Tier 1, Spain, 20 clubs
Completed-season roster, observed 1 June 2025

[State sentence from section 2, chosen by the evidence]

The whole table
  weaker <-------------------------------------------------------> stronger
  ı ı  ı|ı ı ı ıı ı ı|ı ı ı ı ı  ı ı    ı ı
  bottom third        middle third         top third
  Whole table [est] ([interval])   Median [est]   Spread [est]

Position          [range] among [scope]
Evidence          380 of 380 fixtures confirmed.
Connections       [n] direct matches against [k] other leagues; [j] more
                  leagues reached through others. [share]% of match links
                  from one club. Latest [date].

Reference only: ClubElo ratings, separate from Whole Table estimates
                  Highest   Median    Mean of lowest three   Lowest
  La Liga         2,000     1,746.0   1,639.3                1,579
  Premier League  2,002     1,825.5   1,657.3                1,626
  Source: FINDINGS.md section F, from clubelo.com/2025-06-01.
```

The 380 of 380 count is OpenFootball's 2024/25 Spain file as recorded in [DATA.md](DATA.md#competition-season-checks). Whether ClubElo figures may appear on a public page at all is a rights question (section 7); in the build the reference block is a link-out until that is settled.

### History strip with a source break

ClubElo reference gaps, Premier League minus La Liga, Elo points, from [RANKING-SYSTEMS.md](RANKING-SYSTEMS.md#premier-league-versus-la-liga-ten-completed-seasons-in-clubelo). The first eight seasons come from a pinned third-party archive of ClubElo ratings; the last two from the currently served ClubElo site. The research found the two vintages disagree for the same date (La Liga mean 1,694.8 versus 1,771.4 on 1 June 2025), so the series is broken between 2023/24 and 2024/25 and the strip must not join them.

```text
Reference only: ClubElo ratings, Premier League minus La Liga
             16/17  17/18  18/19  19/20  20/21  21/22  22/23  23/24  ║  24/25  25/26
Whole mean   -26.1  -15.4  +31.2  +14.5  +57.5  +47.3  +90.3  +50.6  ║  +60.3  +74.7
Median       -43.5  -43.3  +13.7  +18.2  +66.0  +69.9 +119.4  +65.4  ║  +79.5  +91.0
Bottom three -10.6  +26.7  -29.4  -17.7  +18.4   +3.1  +47.9   +3.3  ║  +18.0  +28.3
             archive of ClubElo ratings (pinned)                     ║  clubelo.com, served now
                                                     source break: not a continuous measurement
```

In the build the break is a real gap in any line or dot plot, with the magenta break mark and a one-line note. Snapshot dates that differ from 1 June (1 August 2020; 15 June 2023) are marked on their columns.

For Whole Table's history, name the leagues compared and describe movement relative to that panel. Mark size and format changes, label truncated seasons, and show the continuing-club change beside the actual-roster change when both are supported, with the number of clubs compared. The [history checks](METHODOLOGY.md#historical-comparisons) govern when the series can be joined across seasons.

### Domestic profile page

```text
[League], [season]                                    Tier 1, [country], [n] clubs

Domestic profile. Its results show how its clubs compare with each other.
The match results connecting it to other leagues are too thin to place it.

The whole table, around its own median
  ı   ı  ı|ı  ı ı ı|ı ı    ı
  [unit]: expected result against the league's median club

What would place it
  [n] direct matches against other leagues in the window, [share]% of them
  involving [club]. Latest [date]. How placement is decided: see Method.
```

The "what would place it" block turns the missing position into information. Bhutan is the kind of case it is for: the research records one AFC Challenge League draw, Paro 3-3 Abdysh-Ata ([METHODOLOGY.md](METHODOLOGY.md#how-leagues-are-connected)). Whether Bhutan ends up domestic or regional is for the pilot to decide, not this brief.

### Head to head, desktop

Placeholders only.

```text
Club A  v  Club B                                   As of [date]
[League], placed worldwide           [League], placed worldwide

Matches played                       [n] meetings since [first date in data]
  [date]  [competition, round]  at [venue]    [x-y] at 90 min ([note])
  At 90 minutes: Club A [w] wins, [d] draws, Club B [l] wins

Estimate as of [date]                ground: (neutral)  Club A  Club B
  Club A win [range]   Draw [range]   Club B win [range]
  Their leagues met in [n] matches in [season].
```

```text
League A  v  League B                               As of [date]
weaker <-------------------------------------------------------> stronger
League A   ı ı ı|ı ıı ı ı ı|ı ı ı ı  ı
League B       ı ı ı|ı ı ı ıı|ı ı ı   ı ı
Whole table [diff]   Median [diff]   Thirds [diff] [diff] [diff]
Full roster: League A expects [pts] points per match against League B

Matches played   [n] in [window]: League A [w]-[d]-[l] at 90 minutes.
                 [k] and [j] clubs involved; [share]% from one club.
                 Mostly qualifiers and cup entrants, not whole rosters.
```

### Mobile

```text
Whole Table                     Menu
Order by  whole table  v

Placed worldwide
[range]  League A
|ı ıı ı|ı ıı ı ı|ıı ı ı|  [==o==]
[range]  League B
|  ı ı ıı|ı ıı ıı|ı ı  |   [=o=]

Domestic profiles
League E (Country, tier 1)
 ı ı|ıı ı ı|ı ı   //////
```

Strips stay horizontal at full width; names move above them. The rank range stays in the left margin as the row's first reading.

## 5. Visual direction

### Concept: a survey chart for football

Borrow hydrographic chart conventions (measured marks, dated surveys, confidence grading, hatched unsurveyed areas, magenta overprint for things a navigator must read), and none of the nautical imagery. The subject stays football: the drawn object is always a league's clubs.

### Colour

| Token | Hex | Role | Contrast on paper |
| --- | --- | --- | --- |
| `paper` | `#F6F7F4` | Background. A cool chart white, deliberately not cream. | |
| `ink` | `#1C2733` | Text, axes, interval end caps. Printing ink blue-black. | 14.1:1 |
| `sounding` | `#2C6481` | Club ticks and project estimates; links. | 6.0:1 |
| `band` | `#CFE1E7` | Interval fills. Always paired with ink end caps, which carry the meaning (11.2:1 against the band). | 1.25:1, decorative fill only |
| `overprint` | `#A3176E` | Chart magenta. Only for things the reader must not miss: series breaks, reconstructed values, withheld positions, assumptions, corrections. | 6.7:1 |
| `reference` | `#68717C` | Third-party benchmark values and secondary text. Never placed on `band` (3.7:1). | 4.6:1 |

The hatch is `ink` at 30% in 45-degree lines, 6 px apart. Colour never carries a state alone: each state also has a word, and the no-scale state has the hatch.

Dark scheme, following the system setting: `paper #17212B`, `ink #E4E9EC` (13.3:1), `sounding #86B9D0` (7.7:1), `band #2A4352`, `overprint #E58BC0` (6.8:1), `reference #9BA5AF` (6.5:1). It is a night chart, not an acid-on-black theme; it has no other accent.

### Type

- **Source Serif 4** (SIL OFL) for text and all numbers. Optical sizes cover captions to headings; tabular lining figures in every column of numbers.
- **Archivo** (SIL OFL), variable width, for league names and the wordmark only, at about width 72 and weight 650 in title case. It brings the narrow, signboard energy of a stadium fascia without the overused sports condensed faces.
- No monospace anywhere, including data labels.

**Italic supports the word "estimate".** Visible labels carry the distinction between estimated and observed figures. Ratings, gaps, intervals, and ranges are set in italic; counts and dates (fixtures, matches, clubs) are roman. A serif's true italic is far more distinct from its roman than a sans oblique, which is the practical reason for the serif. Third-party estimates are italic in `reference` grey. The rule is explained once in a legend under the first chart and in the method page, and the distinction is also exposed in accessible names ("estimated 1,746", "380 fixtures").

Scale (px, from the classical sequence): 14 captions and axis labels, 16 table text, 18 body on 28 line height, 21 lead, 24 section heads, 36 page titles, 60 the league name on its page. Measure up to 68 characters. Body text is left aligned and ragged right; numbers align right in their columns; the shared axis is the alignment spine of the index.

### Marks and wordmark

- A club is a vertical tick, 1.5 px by 14 px. Hover or focus labels it with the club name and its italic estimate.
- An interval is a `band` bar with `ink` end caps; the estimate is a 7 px `ink` dot.
- Set the plain Whole Table title in Archivo. Reserve the ticks and hatching for the data.

### Restraint rules

1. The bold element is the index chart and its registers. Everything else is quiet: no cards, no shadows, no gradients, no decorative rules. Groups are separated by space and by the axis, not by boxes or hairlines.
2. Magenta is rationed. If more than three overprint marks are on one screen, the evidence summary should say so in words instead.
3. One animation (the re-order). Expanding a ledger row or opening a club list uses a short height transition that shows what changed; nothing animates on load.
4. Headings in sentence case; no eyebrows above headings; no labels built from dot-joined fragments; no arrows appended to links.
5. Keyboard focus is a 2 px `sounding` outline offset by 2 px. Every chart has a short written summary and an equivalent table on the same page, available without hover, colour or JavaScript.

## 6. Self-critique and revisions

First pass, and what changed:

- **The first instinct was a broadsheet league table**: serif, dense columns, hairline rules. That is a common generated look, and worse, a table invites a 1-to-N reading that the evidence cannot support. Revised to a plotted canvas where the axis itself encodes what is comparable.
- **Pitch green was the obvious accent.** It says "football" and nothing else. Revised to chart magenta, which carries a meaning (read this note) instead of a mood.
- **A dark "floodlit" theme** was considered as the primary look; it is a default for sports data. Kept only as a dark scheme that follows the reader's setting.
- **Nautical decoration** (depth contours behind the chart, a compass-rose mark) was in an early sketch. Removed: the metaphor would become kitsch and would pull the subject away from football. Only the conventions survive.
- **Removed one accessory:** Archivo was going to set table headers as well. It now sets league names and the wordmark only.

Remaining risks:

- **The title can suggest ordinary standings.** Keep the league-strength strapline with it on the first screen.
- **Strips get crowded** for very large or grouped divisions (the 2025 Série D listed 64 clubs across eight groups in [DATA.md](DATA.md#competition-season-checks)). Grouped divisions get one strip per group under a shared bracket, profiled at the level the evidence supports.
- **Three registers are harder to share** than one list. That is the cost of honesty and the central tension in section 8.
- **Serif data can read academic.** The Archivo league names and the chart canvas have to carry the football energy; if they do not, the type pairing is the first thing to revisit.

## 7. Project decisions recorded with this brief

Decision ownership for the project direction now sits with the design and direction lead. These decisions are reversible; each lists what would reopen it. They do not authorize contact with providers, purchases, or billing. Building and deployment follow the [corrected plan](PLAN.md#path-correction-22-december-2026), one requested step at a time.

| Decision | Settled now | Reopen if |
| --- | --- | --- |
| Public title | Whole Table, paired with a league-strength description. | Readers confuse it with ordinary standings. |
| No single global list | The index has worldwide, regional, and domestic registers plus a not-rated list. No bare ordinals; ranks are ranges. | Never as a default; an ordinal may appear only when the range is one place. |
| Publication states | Placed worldwide, placed in a region, domestic profile, not rated. Thresholds are set by the method evaluation, not here. | Pilot shows a needed fifth state. |
| Regions | Confederations by default. AFC East and West, or other subdivisions, only if the comparison network says so. | Network audit. |
| Prior-only positions | A position that would rest on priors (valuations, finances, reputation) rather than matches is withheld, not published as assumed. | Evaluation shows a prior adds information and readers can tell it apart. |
| Headline | Whole-roster summary, every eligible club weighted equally; thirds and median shown beside it. Lead calculation: [expected result against a common opponent pool](METHODOLOGY.md#from-club-strengths-to-a-league-comparison). | Method evaluation. |
| First release | Experimental European comparison with ranges; observed tables as supporting pages. See [first release scope](#first-release-scope). | The release checks fail, or the ranges are too wide to say anything useful. |
| Connections | Placement rests on match links, direct or through other leagues. Promotion and relegation continuity may inform ratings but cannot place a division alone. Friendlies, national teams, player moves, valuations, and finances are not links. See [what counts as a connection](#what-counts-as-a-connection). | A new pre-registered test using different evidence or a different model. |
| Seasons in progress | Profiles publish from the first round with an as-of date, season status, and wider intervals for clubs rated mainly from earlier seasons. Clubs without enough rated matches withhold the whole-table estimate and position; a labelled rated-clubs-only figure may be shown. See [seasons in progress](#seasons-in-progress). | Early-season estimates prove too unstable to publish. Delay the current-season view until a threshold of rounds is reached and keep the last completed season in history. |
| History window | As far back as each league's checked data supports, with no fixed first season. The ten most recent completed seasons come first. Histories can start in different years, with gaps shown. | Source coverage. |
| Freshness | Updated after confirmed results; no in-play ratings in the first release; the word "live" is not used. The latency target waits for measurement. | In-play becomes a funded, evidenced workstream. |
| Corrections | Link to the [public problem report](https://github.com/AaravJuneja/whole-table/issues/new?template=report-a-problem.yml) from the site and source notes. Submitting needs a GitHub account. Readers can report fixture, club, methodology and site problems. | The owner changes the reporting channel. |
| Data for the pilot | Openly licensed and public-domain inputs only, worked offline. Provider outreach waits until the pilot shows which gaps matter. | Pilot shows open data cannot support the panel. |
| Third-party ratings | Used for local validation and cited in research. Not republished in the product without explicit rights; link out instead. | Written permission. |
| Use | Noncommercial first release: no ads, paid tier, or sponsorship. This keeps the narrower data terms and free hosts in reach. | A deliberate later decision with a rights review. |
| Publication architecture | Fit offline, publish precomputed static files; Cloudflare Workers static files are the [first choice](HOSTING.md#direction-for-the-first-release). | Capacity sizing fails for the cadence. |
| Head-to-head views | Late-stage club versus club and league versus league views. Matches played are shown from displayable records, with their coverage, and kept apart from estimates. Estimates appear only when both sides share a scale and every club involved has enough rated matches. One as-of date per comparison: current or a shared historical snapshot, never mismatched dates. No scorelines or odds. See [head-to-head comparisons](#head-to-head-comparisons). | The chosen method cannot produce calibrated pairwise probabilities, or users need a comparison the rules forbid and evidence supports it. |

Still pending evidence: eligible competition list, thresholds for each state (connection strength, missing results, clubs new to the data), final confirmation of the headline calculation and its display unit (the lead choice is expected points share against a common opponent pool rather than raw rating points, because displayed scales shift with transformations; see [RANKING-SYSTEMS.md, Opta](RANKING-SYSTEMS.md#opta-power-rankings)), latency target, provider, host, and licences for code and published data. Share-alike inputs such as the CC BY-SA Argentina data in [DATA.md](DATA.md#open-data-repositories) may constrain the licence of derived data and must be resolved before any public data release.

## 8. The central tension

People share league rankings because they are a list with a number one. This project's evidence says a single worldwide list is not defensible for most leagues, and that even well-linked leagues should usually get ranges. The design resolves this by making the shareable object the **chart** rather than the list: a picture of every club in every placed league, with the scale visibly ending. If the pilot shows almost nothing outside Europe and the Americas can be placed worldwide, the product leads with regional charts and the worldwide register becomes a smaller, honest section. That outcome is acceptable; filling the gap with priors is not.

A second, smaller tension follows from it: "regularly updated" sounds like movement, but league positions may barely move between continental matchdays. The copy in section 2 and the "reason for the most recent movement" field are there so a quiet week reads as correct rather than stale.

## 9. What design needs next from research

1. Pilot evidence ledgers for the panel in [PLAN.md](PLAN.md#direction-decided-14-december-2026), filled from real data, including at least one league in each state.
2. The rank-range and interval outputs of the lead model, so the chart can be checked at real widths and overlaps. The [first approximation](EXPERIMENTS.md#how-wide-are-the-ranges) could not separate about half of all pairs, so design for wide, overlapping bands and many unresolved comparisons.
3. A count of clubs per strip across the panel, to settle grouped-division drawing.

The first release does not wait for the full panel. Its design starts from invented data that covers a placed division, a withheld division, an unseparated pair and long club names, then switches to the checked export. See the [to-do list](PLAN.md#to-do-from-26-december-2026).
