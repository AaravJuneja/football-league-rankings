# Ranking methodology research

This document records options, tests, and, since 22 December 2026, a [lead model](#lead-model-and-challengers), a [ranked factor list](#factors-to-add-test-or-leave-out), a [headline calculation](#from-club-strengths-to-a-league-comparison), and [release checks](#release-checks). These are research choices that evidence can still overturn. The [European registration](EXPERIMENTS.md#european-model-preregistration) gives the exact model and checks for the experimental 2024/25 release and applies wherever this overview is less specific. See [FINDINGS.md](FINDINGS.md) for the dated comparisons and [PLAN.md](PLAN.md) for decision gates.

## What a league rating should mean

A headline comparison should cover all eligible clubs in a men's domestic league. One candidate is to compare how the full rosters would perform against a common reference opponent pool under standardized conditions. League performance in international cups, domestic competitive balance, and club finances answer related but distinct questions.

Test summaries derived from the full distribution, such as an all-club mean on a common scale or the outcomes of comparisons across the full rosters. Show the median, top and bottom segments, and spread alongside any headline position. A league may lead at one end and trail at the other. A fixed top ten covers different proportions of leagues of different sizes. State whose clubs count and as of what date: the completed roster, the incoming roster, and the roster at one point within a season can generate different league estimates even with the same club ratings. Report a division or regional group at the level its evidence supports.

## Existing ranking systems

See [RANKING-SYSTEMS.md](RANKING-SYSTEMS.md) for the source-by-source calculations, historical evidence, and reproducibility limits.

| System | What it measures | Relevance and limit |
| --- | --- | --- |
| [UEFA](https://www.uefa.com/nationalassociations/uefarankings/country/) | Results and progression bonuses for selected Champions League, Europa League, and Conference League entrants, normalized by entrants; five seasons feed access decisions. | Strong check for European entrant strength. Does not observe unqualified clubs. |
| [AFC](https://assets.the-afc.com/downloads/miscellaneous-regulations/AFC-Club-Competitions---Entry-Regulations-%28Edition-2025%29Apr30upd.pdf) | Eight relevant seasons with recency weights, competition-tier adjustments, and East/West access rules. | Transparent relative entrant benchmark within its competition structure. The [2025/26 table](https://assets.the-afc.com/Ranking/2025-26/Men/AFC-Men%E2%80%99s-Club-Competitions-Rankings-2025-26.pdf) includes Saudi Arabia, Japan, and smaller associations. |
| [Concacaf](https://www.concacaf.com/news/concacaf-launches-new-ranking-system-for-region-s-clubs-and-leagues) | The league index uses international matches. The club index also uses domestic results and accounts for opponent and venue. | A useful distinction between a league entrant index and a domestic club rating. |
| [CONMEBOL](https://cdn.conmebol.com/wp-content/uploads/2025/12/CL-2026-Manual-de-Clubes-ESP-Jun.pdf) and [CAF](https://www.cafonline.com/news/egypt-s-al-ahly-top-list-of-caf-clubs-rankings-for-2025-ahead-of-interclub-draws-on-saturday) | CONMEBOL uses recent Libertadores/Sudamericana performance, historical results, and a domestic champion bonus. CAF publishes club seedings based on interclub performance. | Useful regional reference measures. Their points cannot be put on a global scale by a unit conversion. |
| [Opta Power Rankings](https://theanalyst.com/articles/power-rankings-your-club-ranked) | Daily hierarchical Elo at club, league, country, and continent levels. Opta's July 2026 methodology reports over 13,500 men's clubs and a men's ranking covering over 600 leagues in 190 countries. It publishes a goals/xG blend where xG exists and updates the highest boundary crossed in addition to the clubs. | Closest analogue for global scale and for summarizing whole rosters. Public methodology does not provide all inputs needed for independent reproduction. Data coverage in the ranking does not transfer to a feed subscription. |
| [ClubElo](https://clubelo.com/Ranking) and [Euro Club Index](https://www.euroclubindex.com/methodology/) | ClubElo publishes dated strength and match calculations with current results beyond Europe. ECI publishes a European top-flight method with recency and opponent adjustments. | Reference club distributions and compare changes. The [ClubElo CSV issue](https://github.com/probberechts/soccerdata/issues/977) documents reported access fragility, not a universal finding about availability. |
| [FootballDatabase](https://www.footballdatabase.com/methodology), [World Club Ratings](https://world-football-elo-ranking.com/methodology) | Documented competition weights and initial values, and an uncertainty-aware Glicko-2 replay, respectively. | Illustrate how explicit initial assumptions, match rules, and inactivity influence sparse sections of a ranking. |
| [FiveThirtyEight SPI](https://github.com/fivethirtyeight/data/tree/master/soccer-spi), [World Football Elo](https://eloratings.net/about) | Historical SPI attack, defence and forecasts; a separate national-team Elo. | Archive and methodology references. National-team results do not measure the domestic places where those players work. |
| [IFFHS (archived)](https://web.archive.org/web/20260120040227/https://iffhs.com/posts/4862), [Kickalgor](https://www.kickalgor.com/football-leagues/) | Dated league lists. Kickalgor publishes a performance, attraction, and reputability composite; IFFHS's precise current league formula was not verified. | Examples of differences in ranking objective and league inclusion. Do not use their ordering as training truth. |

## Research evidence

- [Hvattum and Arntzen](https://doi.org/10.1016/j.ijforecast.2009.10.002) study Elo for football forecasting. [Dixon and Coles](https://doi.org/10.1111/1467-9876.00065) modify score probabilities for low-scoring games, and [Koopman and Lit](https://doi.org/10.1111/rssa.12042) model strengths dynamically. These are sound candidates for comparison on the same evidence.
- [Ley, Van de Wiele and Van Eetvelde](https://arxiv.org/html/1705.09575#S4) compared ten models over 3,300 Premier League predictions: the best bivariate and independent Poisson scores were 0.1953 and 0.1954 on ranked probability score. Early rounds were excluded because promoted clubs had little information. Optimal recency differed from the national-team sample, so there is no basis to copy one half-life to every league.
- [Glickman](https://www.glicko.net/research/glicko.pdf) describes rating uncertainty and inactivity. [Szczecinski and Roatis](https://doi.org/10.3233/JSA-200619) and [Hendrickx et al.](https://proceedings.mlr.press/v97/hendrickx19a.html) provide useful results for pairwise ratings and how observed comparisons affect accuracy. A sparse link may dominate error even with many matches on either side.
- [Mead et al.](https://doi.org/10.1371/journal.pone.0282295) and [Pappalardo et al.](https://www.nature.com/articles/s41597-019-0247-7) illustrate how xG and other event measures depend on observed features, definitions, and validation samples. [Kharrat et al.](https://doi.org/10.1016/j.ejor.2019.11.026) and [Holmes and McHale](https://doi.org/10.1016/j.ijforecast.2023.03.002) motivate evaluating player and lineup measures. A richer model also needs a reliable, dated history for the clubs to which it is applied.
- [Shaikh](https://doi.org/10.1177/22150218261481583) tested cross-league performance translation for two held-out cohorts entering the Premier League: 45 attacking and 35 defensive observations. Nominal 90% intervals covered 65.7% for interceptions. The associations depend on recruitment, minutes, roles, and destination; they do not isolate causal effects of the source league.
- [Müller et al.](https://doi.org/10.1016/j.ejor.2017.05.005) study crowd valuations; [competitive balance research](https://doi.org/10.1002/mde.4083) examines domestic parity. These are separate from opponent-adjusted playing strength. [Mogstad et al.](https://doi.org/10.1093/restud/rdad006) explain rank confidence sets, and [Wheatcroft](https://doi.org/10.1515/jqas-2019-0089) shows why forecasting comparisons should not rely on a single scoring rule.

## How leagues are connected

Imagine two leagues whose clubs never meet anyone from outside their own league. Adding the same constant to every rating in the first league leaves all of its domestic comparisons unchanged. Match results alone cannot tell where to put the first league relative to the second. An external match supplies some evidence about the difference. A prior can assign a position when no result does, but the published position should then be described as assumption-driven.

| Source of comparison | Observed evidence | Limit on inference |
| --- | --- | --- |
| Continental cups and qualifiers | Bhutan's Paro drew [3-3 with Kyrgyzstan's Abdysh-Ata](https://www.the-afc.com/en/club/afc_challenge_league.html/news/group-a-paro-fc-bhu-x-x-fc-abdysh-ata-kgz-1). Secondary tournaments extend the network beyond continental champions. | Qualification, regional brackets, field strength, and club dominance mean this evidence is non-random. Format changes alter which comparisons are possible. |
| Cross-tier cups and promotion | [Spain's Copa del Rey](https://rfef.es/es/noticias/configurados-los-dieciseisavos-de-final) supplies actual matches between divisions, and clubs entering or leaving a division connect separate seasons. | Cup rotation and hosting matter. Promotion selects clubs and their squads can change; continuity is not the same as a direct cross-tier match. |
| MLS and Liga MX | The [2025 Leagues Cup](https://www.leaguescup.com/news/leagues-cup-2025-announces-new-competition-format-to-feature-more-interleague-mls-vs-liga-mx-matches) scheduled 54 interleague first-phase fixtures with 18 clubs from each league, including all Liga MX clubs. | US/Canada venues, seeding and qualification, and penalties after regulation draws affect the comparisons. |
| Men's intercontinental tournaments | [2025 Club World Cup](https://www.fifa.com/en/tournaments/mens/club-world-cup/usa-2025/articles/match-schedule-fixtures-results-groups-teams-stadiums): UEFA went 6W, 3D, 3L against CONMEBOL in the [RSSSF tally](https://www.rsssf.org/tablesf/fifa-wcc2025.html). Botafogo beat PSG, Flamengo beat Chelsea, and Al-Hilal beat Manchester City after extra time. The historical [J.League Cup/Sudamericana series](https://www.rsssf.org/tabless/suruga08.html) adds earlier links. | Participants were quota- and merit-selected under [FIFA's rules](https://www.fifa.com/en/tournaments/mens/club-world-cup/usa-2025/articles/how-teams-qualify). Time of year, travel, venue, and old evidence need separate treatment. |
| Players, finances, friendlies | Useful supplementary signals when roles, lineups, time of year, sporting context, and data definitions are accounted for. | Player moves and fees are selective, finances reflect purchasing power and accounting, and friendlies have variable incentives. National-team results include large numbers of players based abroad. None supplies the same evidence as an official club fixture. |

## Candidate methods

| Candidate | Benefit | Question to test |
| --- | --- | --- |
| Coefficient-style entrant measures | Transparent comparison to official indexes using international matches. | How much does the result reflect entrants, bracket rules, and opportunity? Present it as an entrant measure. |
| Elo, margin Elo, Glicko-style | Wide applicability and understandable incremental updates. Rating uncertainty can reflect inactivity. | Initialization and margins need validation. In standard zero-sum Elo with fixed membership, domestic games redistribute club points without changing the league's mean. A daily rise in an entire league needs an external reason or a stated modelling assumption. |
| Bradley-Terry with a draw model, Poisson/Dixon-Coles | Estimates outcome probabilities or uses goal counts and attack/defence strength directly. | Check draws, score environment, neutral venues, extremes, and new or promoted clubs. |
| Dynamic hierarchical rating | Shares information where warranted and expresses uncertainty across clubs, tiers, and leagues. | Compare priors and actual external evidence. Assess whether one club or tournament sets a whole confederation's estimate. |
| xG, lineup, or player enhancement | Can distinguish finishing variance from changes in underlying performance or squad strength. | Does it improve forecasts on the same held-out sample, and can it be applied consistently through the chosen seasons? |
| Valuation, transfers, finances | Can provide contextual evidence and potential initial estimates where results are sparse. | Test whether the signal adds information after correcting for recruitment, wealth, time, and league prestige. Avoid counting correlated signals repeatedly. |

## Lead model and challengers

Set by the [22 December 2026 review](EXPERIMENTS.md#post-hoc-review-22-december-2026).

| Role | Method | Why |
| --- | --- | --- |
| **Lead** | Hierarchical model with club strengths inside league strengths, fitted to domestic, cross-tier, and international matches together | It estimates the gap between leagues directly, depends little on starting values, and can report a range for every quantity. |
| **Challenger** | Elo or Glicko with explicit league terms, or with starting ratings estimated by league | Simpler to update after each match. [Opta, nfelo, and the modified Glicko model](RANKING-SYSTEMS.md#lessons-from-newer-systems) all include a league level in some form. |
| **Forecasting benchmark** | Plain Elo from equal starts | A useful minimum for forecasts. It cannot place leagues, because matches inside a league never move that league's average. |
| **Entrant benchmark** | UEFA coefficients | Shows what a clubs-in-Europe measure says. It does not cover the whole roster. |

The first league-effect model was deliberately simple: one strength per club per season, wins, draws, and losses only, and the same spread of clubs assumed in every division. Those limits set the order of work below.

## Factors to add, test, or leave out

**Core: the research order set on 22 December.** The [registered model](EXPERIMENTS.md#model-and-comparison) includes uncertainty, more links, change over time, home advantage, and promotion and relegation. It keeps one shared club spread and uses results only. Separate league spreads, goals and scoring pace, and a two-leg term are later challengers, tested one at a time against it. Each addresses a known gap. Keep a simpler version if the addition makes held-out forecasts or league calibration worse.

| Factor | Why it matters for comparing leagues | Treatment |
| --- | --- | --- |
| **Uncertainty** | Without it, no position can be shown honestly. | A full posterior distribution for clubs, leagues, thirds, and ranks. Estimate the penalty strengths instead of fixing them. |
| **More links** | Few matches connect leagues, so each one counts. | More seasons, qualifying rounds, and opponents outside the nine divisions. |
| **Change over time** | A result from three seasons ago should say less about today. | Club and league strengths that drift, with the rate estimated. Do not copy another system's half-life. |
| **Spread within each league** | A shared spread distorts the top and bottom of unusually even or uneven leagues, and so the thirds. | A separate spread for each league, pulled toward the average where data are thin. |
| **Goals, attack, defence, and scoring pace** | Goals carry more information than results. A high-scoring league is not a stronger one. | Separate attack and defence, with league scoring pace as its own term. Compare with the results-only version on the same matches. |
| **Home advantage** | It differs by league and season, and fell in some leagues when grounds were closed. | By league and season, partly pooled; a separate term for international matches; none at neutral grounds; closed-door and relocated matches flagged. |
| **Promotion and relegation** | A careless rule slowly inflates or deflates a league. | Model a mover relative to the destination division's prior level, with transition uncertainty; give new entrants a separate prior. Check that moves create no drift in league levels. |
| **Two-leg ties** | A side protecting a lead plays differently. | Score every leg at 90 minutes and record the aggregate score before the second leg. Then test a term for it. |

**Test one at a time, after the core model works.**

| Factor | What is known | Test |
| --- | --- | --- |
| **Who qualifies** | International matches mostly involve top clubs, so the gap at the bottom of two leagues is inferred. | Allow a club to perform differently in European matches. Compare estimates from top clubs with those from lower qualifiers and cross-tier cups. |
| **Extra weight for international matches** | B-CLAD's accuracy was stable across weights of 1 to 5, and a weight of 1 was best on UEFA accuracy. | Start at 1. Change it only if several seasons support it. |
| **Settled final matchdays** | A 2026 forecasting study found its model ranking stable when these matches and second legs were removed. | Flag them and rerun without them. |
| **Rest, congestion, and travel** | The 2017/18 test did not support a rotation or rest adjustment. | International matches first, using dates and distances. |
| **Expected goals** | Coverage starts at different times and varies by league. | Only where every league in the comparison has the same source and definition. |
| **Lineups, injuries, and suspensions** | No reusable source covers every league. | Deferred. The rules [below](#rotation-selection-and-match-context) apply if coverage appears. |

**Use only as an outside check.** Squad market values, betting odds, ClubElo, and Opta can reveal a league that looks wrong and deserves investigation. They never set or move a published position. [Fokus](RANKING-SYSTEMS.md#lessons-from-newer-systems) uses market values to connect confederations because the matches are so few; this project shows the gap instead. Each needs a rights check before display.

**Leave out.** Friendlies, national-team results, trophies, reputation, attendance, revenue, and hand-set weights for how important a competition is. They either answer a different question or add an assumption that results cannot check. Report domestic competitive balance separately: an even league is not necessarily a strong one.

## From club strengths to a league comparison

The lead calculation, provisional until evaluated:

1. **Opponent pool.** Take every club in the comparison's season rosters. Each league has equal total weight, so a 20-club league does not count more than an 18-club one. Fix the pool for each release and season, including when rerunning a comparison with fewer match links or when a division is withheld. In the European pilot the selected outside opponents help estimate strengths but are outside the pool.
2. **Expected result.** For each club, calculate the expected share of points at 90 minutes against every other club in the pool, once at home and once away, using the same cross-border home advantage for all. A win counts 1, a draw 0.5, and a loss 0. Distribute the weight of a club's own league across its other clubs, leaving the weights of the other leagues intact. After averaging all club figures, the own-league component is exactly 0.5.
3. **League figure.** Average over all clubs in the league, equally weighted. For the thirds and median, sort each draw by the same club figures and put any remainder in the middle third. The [whole-roster calculation](model/summary.py) works from strength draws; it does not decide which comparisons to publish.
4. **Two leagues directly.** Average the expected result over every pairing between their clubs, home and away. This is the figure for the later league-versus-league view.
5. **Ranges.** Repeat the calculation for each draw from the model's distribution. Show the central 90% as the range for strength and for rank. Say one league is stronger than another only when it comes out ahead in at least 95.5% of draws; otherwise say the evidence does not separate them. Two overlapping ranges do not decide this, because the draws for two leagues are related. Rank only the divisions published on the shared scale, within the same draws, and state how many there are. A rank range describes one division at a time, not a joint guarantee for the whole list.

Report the plain average of club ratings as a check. If the two disagree on order, say so. A few very strong or weak clubs are one possible cause. Because the pool changes between seasons, use a fixed set of leagues for any history chart.

## Release checks

These replace the narrow forecast margins as the gate for an **experimental** release. This is a summary; the [registered gates](EXPERIMENTS.md#known-answer-checks) and [checks before publication](EXPERIMENTS.md#checks-before-publication) hold the exact values. Register the remaining rules and the exact runner version there before the first real-result fit or any look at held-out outcomes. The [release scope addition](EXPERIMENTS.md#release-scope-addition-25-december-2026) says which failures stop the whole release and which withhold one division.

| Check | Requirement |
| --- | --- |
| **Known-answer simulation** | On simulated leagues using the real fixture network, 90% ranges contain the true value close to 90% of the time, including for the least connected division. |
| **Starting values** | At most 25 of 200 imposed points remain, as before. |
| **Forecasts between leagues** | Across all test seasons together, average log loss is no worse than plain Elo and better than base rates. The averages decide. Publish the interval too, and make no claim of superiority unless it excludes zero. |
| **League calibration** | For each league, compare actual with expected points in held-out international matches, judged against both match luck and the model's uncertainty. Exceeding the registered joint limit for top-flight UEFA forecasts stops the release. Each second tier also needs to pass its own cup calibration check to be placed. Investigate any league beyond two standard deviations and any that misses in the same direction every season. |
| **Forecasts within leagues** | Pooled top, middle, and bottom thirds are each calibrated. Individual league thirds are reported but do not decide the outcome, because each has too few matches. |
| **Removing links** | For each division, remove the specified match links for its most-linked club and all ties in one cut, keeping the rosters fixed. Separately remove each UEFA competition in turn. Hold hyperparameters at the full-fit mode for these comparisons. Investigate absolute standardized shifts above 2, withhold the affected division above 3, and review any comparison that cannot be calculated. Test removing all domestic cups separately. |

The "experimental" label comes off only after prospective forecasts pass the league-calibration and forecast checks. Only fixtures still unplayed at the registered future cutoff qualify, and each forecast must be recorded before kickoff. A small forecast difference between two good models needs thousands of matches to confirm, so the choice between the lead and the challenger should also rest on calibration, honest ranges, and simplicity.

## Evaluation

- Compare probabilistic forecasts on rolling, forward-only splits. Use pre-match information as it became available at the time; separate later backfill and retrospective corrections from the original forecast inputs.
- Compare scores-only methods first on the same observations, then evaluate richer features on matched samples. Report calibration, log loss, and Brier score, with ranked probability score as a useful additional comparison. Test opening rounds, promoted clubs, and sparse or inactive leagues explicitly.
- Report domestic, cross-tier, continental, and intercontinental results separately by relevant strata. Good domestic predictive performance does not demonstrate that the absolute level between leagues is right.
- Remove entire bridge competitions, clubs, or time windows and measure movement. Test venue, match-type, extreme-margin, priors, and recency sensitivity. Quote usable external matches and their recency and concentration next to domestic score completeness.
- Where uncertainty permits, report differences and club distributions along with rank. If similar leagues cannot be reliably separated, report comparable bands or pairwise uncertainty. If evidence does not join a league to a global scale, give it a regional position where justified and leave the global position open. Domestic results alone can still support a domestic profile.
- Report held-out forecast residuals by league pair where there are enough matches, with counts and uncertainty. A persistent mismatch can expose a limit of one strength scale or an unusual sample of opponents. It does not by itself identify a tactical cause.

## Rotation, selection, and match context

Decided 14 December 2026, after the [league-effects comparison](EXPERIMENTS.md#league-effects-comparison-results-14-december-2026). **Deferred on 22 December 2026** until the [core model](#factors-to-add-test-or-leave-out) passes its release checks; the 2017/18 test did not support a rotation term. This section sets direction and controls. Thresholds and margins stay open until a pre-registered analysis sets them.

### The problem

A results-only rating treats every result as evidence about the club. Clubs can change their selection before priority fixtures, in early cup rounds, after qualification, and under congested schedules. Two large studies find associations with results, without establishing causal effects:
- [Mehta et al.](https://doi.org/10.1177/17479541241274438) studied 16,720 matches in four leagues from 2010/11 to 2021/22. They relate average rotation to season points, and the relationship depends on squad market value.
- [Settembre et al.](https://doi.org/10.3233/JSA-240745) studied more than 61,000 fixtures in seven European leagues. In their model, match-to-match rotation and rest days contributed four to eight times less than the main factors: travel distance, the Elo difference, and recent domestic form.

Rotation can affect ratings in two ways:

1. **Noise in club ratings.** An unusual selection can make a single result less representative of the club's usual performance.
2. **Bias in placement.** If changes in selection systematically reduce the stronger side's advantage in the cup matches that connect divisions or leagues, the estimated gap can shrink. The bias can run the other way too; the stronger club may have more depth. The [2025/26 cup holdout](EXPERIMENTS.md#league-effects-comparison-results-14-december-2026) showed tier 1 observed-minus-predicted points shares of +0.137 for Elo and −0.058 for the league-effect model, with wide intervals. Neither difference identifies the effect of rotation.

### What the headline measures

- **The headline stays competitive strength.** Compare expected 90-minute performance against common opposition under common conditions, allowing each club to draw on its squad as it ordinarily does. Every eligible club counts equally. Domestic results can inform this target; external evidence is needed to compare leagues on a common scale.
- **Context models must preserve that target.** Fit to all eligible results under the pre-registered rules. Compare ratings under the same reference conditions; if the model forecasts for different contexts, use a common, defined mix before aggregating to leagues. Squad depth still counts. No manual outcome adjustments.
- **Reference-lineup strength is a separate research quantity.** Compare plausible, position-balanced lineups assembled from players observed together, eligible and known to be available as of that date. A set of frequent starters can nominate a lineup, but recurrence alone does not establish that it is the strongest. Require complete coverage and comparable opposition before estimating it. Keep it on its own scale; publication needs a separate decision.

### Three layers

1. **A results-first context module, where fixture metadata supports it.** Candidate inputs are competition, round, leg, aggregate score before the leg, venue, and date. Two candidate forms:
   - **Context compression:** `η = λ(c) × (s_a − s_b) + h`. In a context where stronger sides rotate heavily, outcomes are less decisive, so `λ(c) < 1`. This needs no knowledge of who rotated.
   - **Context weights:** each context class gets its own evidence weight in rating updates or in the likelihood.

   Estimate `λ(c)` against strength differences anchored by other matches, such as league forecasts for same-division cup fixtures. A compression term changes the expected result; a weight changes how much that result influences the fit. Evaluate them separately. Applying a domestic estimate to matches between divisions requires a transfer check.
2. **A targeted rotation audit.** Measure actual selection on a defined sample using starting lineups.
   - **Selection share:** the fraction of a club's starting places, over a fixed window of previous league matches, that went to players in this starting eleven. The [lineup feasibility check](DATA.md#lineup-and-match-context-feasibility) used six matches.
   - Compare selection share across context classes.
   - Test whether results-only residuals vary with selection share, and whether the `λ(c)` estimated from results agrees with the rotation actually measured.
   - **The first stage uses the open 2017/18 archive in that check.** It has starting elevens for every Big Five league match, but no cups, no lower tiers, and no lineup announcement times. It can show whether fixture-derived context flags predict measured rotation in league matches, and whether rotation relates to results residuals there. It cannot test cup or cross-tier contexts, where the bias matters most. That test needs lineups for future cross-tier matches.
   - The official examples in that section show that context flags alone miss things. A club can rotate almost its whole team after clinching progression, and eligibility rules can change who is able to play. Neither is ever an excuse for an individual result.
3. **A lineup-aware candidate, gated.** Used only where lineups are complete for every match in a comparison scope.
   - The model is `η = s_a − s_b + γ(q_a − q_b) + h`, where `q` is the deviation of a club's selection share from its typical share, using lineups known at kickoff.
   - The first audit uses who started. A playing-time version counts every player who takes the pitch, including substitutes, for their time on it. Keep appearance, starting status and minutes separate: a stoppage-time substitute may have zero *rounded* minutes, and an unused substitute played none. Track time on the pitch through dismissals, substitutions, and the final whistle. Keep extra time separate from the 90-minute rating target.
   - Player-level ratings built from minutes and results ([Kharrat et al.](https://doi.org/10.1016/j.ejor.2019.11.026); [Holmes and McHale](https://doi.org/10.1016/j.ijforecast.2023.03.002)) are a further option. They need validated timing, repeated changes in who plays together, and checks for score state and tactical substitutions. Actual minutes can inform later updates; a pre-match forecast can use only expected minutes inferred from earlier evidence. Test starts and past minutes separately. Actual minutes in the match under study respond to the score and dismissals, so they cannot replace the starting XI in the forecast-error test.

### Availability: suspensions, injuries, and eligibility

Decided 14 December 2026. The source evidence is in [DATA.md](DATA.md#injuries-suspensions-and-eligibility).

**Two different questions.** Availability data mainly help **predict who will play**. When starting XIs become available, and later when playing time is known, those observations may already explain the relevant differences in selection. Test separately whether availability adds information. The headline stays competitive strength, so a club's ability to cope with absences remains part of what it measures.

**Statuses stay separate.** Each record carries its source, its publication time, and its state as of the forecast time.

| Status | What it means | What needs care |
| --- | --- | --- |
| **Disciplinary** | A suspension issued by a competition authority. | Which competitions it covers, and when it counts as served, can depend on the tournament. Appeals can pause or overturn it. Record issued, under appeal, and served separately. |
| **Registration and eligibility** | Squad lists, cup-tied rules, loan clauses, and the separate registration lists for continental competitions. | Being eligible in one competition does not imply being eligible in another. |
| **Medical, confirmed** | The club or organizer reports the player out. | Disclosure practice varies by club and league. |
| **Fitness questionable** | Doubtful, or a late fitness test. | Never merged with confirmed absence. |
| **International duty** | A senior or youth call-up that makes the player unavailable for this club fixture. | Record the announced window or tournament, release and return dates where known, and match-specific confirmation. A call-up alone does not establish an absence from any given club match. |
| **Other documented absence** | Another stated non-medical reason. | Keep the reported reason and its dates separate. |
| **Coach selection** | Available but omitted or held on the bench. | Confirm the distinction when possible; a changed XI alone cannot identify who was available. |
| **Unknown** | No reliable report of availability or reason. | An empty source response and a confirmed report of no absences are different. |

**No hindsight.** A status is used only as it was published before the forecast time. Later confirmations, appeal outcomes, and medical updates never backfill earlier forecasts.

**Candidate measure: unavailable share `U`.** The share of a club's recent comparable starts that belong to players officially known to be unavailable at forecast time. Use the same window as selection share, keeping disciplinary, eligibility, confirmed medical and international-duty counts separate. Compare a past-minutes version where timing is verified. Flag overlapping club fixtures and international windows or tournaments, but never infer individual absence from the overlap. Questionable and unknown statuses are reported separately, with no assumed absence.
- **Coverage rule.** `U` is computed only on matched, audited coverage, meaning every match of every club in the comparison scope. Otherwise the comparison uses the separately fitted results-first model, as for lineups below.
- **Comparisons,** on the same fixtures and timestamps, all to be pre-registered:
  1. results only;
  2. results plus `U`, before lineups are known;
  3. results plus selection share, at kickoff;
  4. results plus both, at kickoff.

   Compare candidate 2 with the same-time results-only forecast. Compare candidate 4 with candidate 3 at kickoff. A gain only before lineup announcements supports using `U` as a selection forecast input. Validate predicted selection against actual lineups separately from match outcomes.
- **Adoption** follows the module rule below. `U` would not change the headline target.

**Scouting, not a prediction test yet.**
- **2026/27 holdout.** Use the lineup checks already planned for its cross-tier cup and UEFA matches. For each regular starter from the previous six matches who does not start, record the published status category, its source, and its publication time relative to kickoff.
- **J1 and J2, optionally.** A small audit of whether official disciplinary and registration information is published with dates. It measures source availability outside Europe and is not a prediction test.

### Missing coverage

- **Use the results-first fit when coverage is incomplete.** Setting `q = 0` in a lineup-aware model does not undo the effect lineups had on its fitted ratings. For comparisons without sufficient coverage, use the separately fitted results-first model for the whole comparison. If a results-first context field is missing, audit the missingness and verify the baseline fallback; a missing flag is not a known negative.
- **No mixed coverage on one scale.** A lineup-aware estimate applies only where all matches in the comparison scope meet the same complete-coverage rule.
- **Coverage is published with any lineup-aware estimate,** if one is ever published, in the evidence ledger.

### Drawbacks and controls

| Drawback | What it distorts | Control from results and fixture metadata | Control where richer data exist | What stays unidentified |
| --- | --- | --- | --- | --- |
| **Priority and aggregate state** | Rotation and lower effort in decided ties, dead rubbers, and matches just before priority fixtures. | Context classes: competition, round, leg, aggregate score before the leg, stakes already settled in the standings, and days until the club's next higher-priority match. Second legs and aggregate ties stay separate from single results. | Selection share. | Intent. |
| **Venue, travel, rest, calendar** | Home advantage and fatigue. | Venue basis (nominal, neutral, relocated); travel distance between home grounds; each side's rest days, with a short-rest flag at three days or fewer ([Scoppa](https://doi.org/10.1177/1527002513502794) found rest mattered for national teams mainly below that); season phase; returns from international breaks. Home advantage by season, because crowds were restricted in the history window ([Fischer and Haucap](https://doi.org/10.1177/15270025211026552) found it fell in Bundesliga games without spectators but not in the lower two divisions). | Local kickoff times and time zones for intercontinental matches. | Individual players' fatigue. |
| **Score noise and match events** | Finishing variance, early dismissals, and penalties can turn a close game into a lopsided result. | Compare outcomes only, capped goal margins, and draw-aware score models ([Dixon and Coles](https://doi.org/10.1111/1467-9876.00065); [Ley et al.](https://arxiv.org/html/1705.09575#S4)). | Test consistently defined xG and event timing on matched samples. Post-kickoff information may inform later rating updates; it cannot be an input to that match's pre-kickoff forecast. | What the same match would have looked like without the event. |
| **Promoted or materially changed squads** | Ratings left over from last season. | The entrant rule, plus wider early-season uncertainty in the style of [Glickman's](https://www.glicko.net/research/glicko.pdf) rating deviation. Faster early updates are tested, not assumed. | Share of last season's minutes retained, from lineups; registration lists. | Squad quality before any matches. |
| **Coverage and missingness** | Missing results and lineups can cluster in lower tiers and smaller leagues. | Audit statuses, never impute outcomes, and split evaluation by coverage. Withhold placements that rely on the gaps. | Audit event and lineup completeness by competition and season. | Results that were never recorded. |
| **Entrant selection and narrow anchors** | Placement rests on a few qualified clubs. In the comparison, removing two Eredivisie bridge clubs moved the league-effect estimate by 105.5 points, about 1.3 times what losing those matches would typically cause. | Report anchor concentration and movement under bridge removal; pool estimates hierarchically; withhold placement when movement exceeds what the stated range allows. | Lineups show whether entrants rotated. | Whether entrants' strength carries over to the rest of their league. |
| **Season structure and integrity** | Split seasons, play-offs, unbalanced schedules, annulled or awarded results. | Adjust for opponents and keep play-offs separate. Record administrative rulings separately from played scores. | Match reports can distinguish interrupted and completed games. | On-pitch performance in a match that was never played. |
| **Manager changes** | Apparent jumps in strength. | Let results update the estimate. The [coach-change literature](https://onlinelibrary.wiley.com/doi/full/10.1111/sjpe.12369) warns about normal reversion after bad form. | Test dated appointments as a reason to widen uncertainty. | Causal effect of an appointment without a credible comparison. |

### Checks on matches linking leagues

- **Squad comparability.** Audit domestic and continental registration rules, including foreign-player limits, and dated squad announcements by competition and season. The AFC [identified a youth squad representing Shandong Taishan in 2022](https://www.the-afc.com/en/club/afc_champions_league/news/preview_-_group_f_shandong_taishan_fc_chn_v_daegu_fc_kor_.html) and [described a similarly young Guangzhou side](https://www.the-afc.com/en/club/afc_champions_league/news/group_by_group_preview_afc_champions_league%E2%84%A2_2022_east.html). Keep documented atypical squads in the match inventory but test the ranking with and without them as anchors. Never flag a squad from the result.
- **Calendar alignment.** For both clubs record the domestic stage, scheduled league-match share already played, and days since the last domestic match. Keep these distinct from rest since the last competitive match. Report early, midseason, late, and between-season links. Pre-register a sensitivity excluding fixtures close to the start or end of either side's season before testing a phase term.
- **Altitude.** For CONMEBOL links, record the actual venue's elevation and both clubs' usual ground elevations where verifiable, alongside venue and travel status. [Libertadores research](https://doi.org/10.1515/jqas-2014-0035) offers a venue-level precedent; [national-team estimates](https://pmc.ncbi.nlm.nih.gov/articles/PMC2151172/) do not supply a club coefficient. Test a venue effect on club matches before applying one.
- **Reserve and affiliate teams.** Keep distinct team identities and flag dependencies, including cup and promotion eligibility. Spain's [2025/26 cup rules](https://rfef.es/sites/default/files/2025-06/5._Torneos_Federacion.pdf) list eligibility and entrants separately from the league roster. A parent club's cup result does not create a match link for its reserve team. Show a sensitivity without these teams where present; eligibility for the equal-club headline remains a decision for the lower-tier profiles.

### What the data cannot identify, and the options

- **Context and gap confounded.** When the only matches between two divisions come from one context, results alone cannot separate `λ(c)` from the gap. The options, in order:
  1. Borrow `λ(c)` from same-division matches in that context, and record that as an assumption.
  2. Report the gap as a range, from no compression up to the strongest compression the data support.
  3. Withhold the placement that depends on it.
- **A club's best-selection strength** when it rarely fields that selection against comparable opponents: no estimate. Reference-lineup strength is withheld for that club.
- **Motivation beyond the recorded context:** left in residual uncertainty, with no manual adjustments.
- **Injuries and suspensions where no lineup data exist:** counted as part of competitive strength.
- **Whether entrants' strength carries over to the lower part of their league:** tested only through domestic results, and the anchor sensitivity is reported.

### How candidate improvements are decided

1. **Development data and holdout.** The 2022/23 to 2025/26 forecast evaluations are development evidence, including the U and C sets already scored once. The confirmatory sample begins at a future cutoff registered before the scored matches. Publish a timestamped forecast before each kickoff, and audit the fixtures like Batches 1 and 2. If too few future matches remain in 2026/27, continue in 2027/28.
2. **Same fixtures and honest timing.** Every candidate scores exactly the same matches, using only information available before kickoff. Lineup-aware candidates are scored twice: before lineups are known, and at kickoff with lineups. Ratings update only after the match.
3. **One module at a time.** Each module is added on its own to the lead model, with everything else fixed. Repeat on the challenger only if the module would change which one leads.
4. **Structured stress tests.** Results are reported for:
   - each context class, aggregate-state band, and rest band;
   - entrants' first matches;
   - coverage status;
   - bias per league;
   - domestic forecasts for each third of each league;
   - starting shifts and bridge removals.
5. **Adoption rule.** A module is adopted only if all of these hold:
   - it improves its targeted stratum;
   - it is no worse overall, and no worse on domestic forecasts in the pooled top, middle, or bottom third, which keeps the whole-league, equal-club objective;
   - it does not raise sensitivity to starting values, and any extra movement under bridge removal stays within the stated ranges;
   - it runs on every league in its scope, or falls back identically where its inputs are missing;
   - it leaves the headline target unchanged and never mixes scales.

   Margins are sized in advance from the variance in the development data. In the last comparison the league-effect model was better on average, but its intervals were wider than the margins could accept. State the chance of passing if the module truly makes no difference; if it is low, gather more seasons or use a wider margin before scoring.

## Historical comparisons

- Use the actual season roster for the headline and an explicit observation date. Beside a change between seasons, show the same comparison for the clubs present in both rosters, with the count and an explanation if the comparison is unavailable. Mark changes in league size, such as [Ligue 1 moving to 18 clubs in 2023/24](https://ligue1.com/en/articles/l1_article_2627). Continuing clubs are a selected subset, so their movement is a diagnostic rather than a replacement headline.
- Date rule and format changes by competition, including substitution limits, VAR, qualification and stage rules. Examples include the [IFAB's temporary five-substitute option in 2020 and permanent option in 2022](https://www.theifab.com/news/the-ifab-permanently-approves-five-substitute-option-in-top-level-competitions), [UEFA's 2021/22 away-goals change](https://www.uefa.com/news-media/news/026a-1298aeb73a7a-5b64cb68d920-1000--abolition-of-the-away-goals-rule-in-all-uefa-club-competitions) and [Conference League launch](https://www.uefa.com/uefaconferenceleague/news/0264-10fe90612aa3-37b2bc77f89e-1000--europa-conference-league-explained), and its [2024/25 format change](https://www.uefa.com/uefaconferenceleague/news/0275-151c82f580d6-76d40c523011-1000--uefa-approves-final-format-and-access-list-for-its-club-co). A season that ended early, such as the [2019/20 Eredivisie](https://www.rsssf.org/tablesn/ned2020.html), stays labelled truncated even if every played match is recorded. Audit seasonal home advantage and draw rates; test how the history changes when bridge competitions or comparable stages that lack coverage across the window are left out.
- Preserve an archived ranking as published when available, and label a rating calculated later from dated inputs as reconstructed. Record the model and input versions, cutoff, and date basis. Validate the returned page's heading and competition membership as well as its URL before using third-party historical snapshots. For forward replays, fit or calibrate only with information available at each cutoff.
- Describe movement as relative to the leagues compared. Where the same leagues are adequately connected throughout, report a sensitivity with a fixed comparison panel. Even a stable panel cannot measure whether all its clubs improved together. Flag changes in scale, coverage, and bridge availability, and leave a gap where a continuous comparison is unsupported. Keep the domestic profile, evidence of external anchoring, and rank uncertainty with each season.

## Freshness and revisions

Distinguish kickoff, provider observation, final confirmation, last rating revision, and most recent meaningful external comparison. Use official result corrections and reconcile duplicate reports before updating. Separate regulation, extra time, penalties, and awards, and do not confuse an aggregate tie with a single result. Note whether the published ordering changed because of a match, input correction, membership change, another league's result, or a methodological revision.

Compare elapsed time rather than equating two seasons with different calendars. Account for off-seasons, changes in squad membership, and clubs that play few matches. A friendly, projected lineup, or manager change may be informative, but its effect needs validation rather than a preset bonus. The [coach-change literature](https://onlinelibrary.wiley.com/doi/full/10.1111/sjpe.12369) illustrates the risk of confusing normal reversion after bad form with a causal shift.

Confirmed post-match updates need fewer assumptions and broader data than in-play strength updates. In-play ratings would need separate state treatment for goals, overturned decisions, red cards, time remaining, and partial coverage. The provider cadence and useful public cadence are separate questions. At one upstream call per minute, uninterrupted polling costs 1,440 calls/day; every 15 minutes costs 96 before metadata, corrections, pagination, or retries. This arithmetic is a quota illustration rather than a live update promise.
