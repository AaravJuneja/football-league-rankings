# Offline ranking experiments

These are research diagnostics. The [pilot inventory](PILOT.md) records what the inputs cover, and [METHODOLOGY.md](METHODOLOGY.md) describes the broader evaluation. No diagnostic publishes a league position or selects a production estimator.

## Cross-tier continuity: pre-registration, 14 December 2026

**Question.** In England and Spain's top two tiers, does a club carrying its rating between divisions establish enough of a tier gap to predict held-out cup results? Does adding earlier direct cup matches improve those predictions? Fit England and Spain separately. Primera Federación is outside this experiment: two pinned seasons do not give its clubs the continuous history needed for this test.

### Frozen method and split

- **Ratings:** plain 400-point Elo, updating on regulation-time win, draw, or loss without a goal-margin adjustment. For home rating difference `d` including home advantage, expected points are `1 / (1 + 10^(-d/400))`. Transfer `K × (actual points minus expected points)` from away to home. Use points of 1, 0.5, and 0. The rating at the start of a date is used for all forecasts that day; apply updates after making those forecasts.
- **Continuity:** start every club at 1,500 in 2016/17. Clubs that appear in the prior season in either tracked tier keep their ratings. A club entering from outside both tracked tiers takes the mean end-of-season rating of clubs that just left tier 2 for outside the tracked set. Apply that same assumption to returning clubs after an absence. Club histories that span divisions carry the link; no automatic bonus is applied for promotion.
- **Calibration:** per country, try `K` of 10, 15, 20, 25, or 30 and home advantage of 0, 25, 50, 75, or 100 Elo points. Warm up on 2016/17 and 2017/18. For each pair, fit a symmetric ordered logit to the one-step-ahead rating differences and home/draw/away results in 2018/19 to 2023/24. For scaled difference `x = d/400`, estimate positive `β` and `t`: `P(away) = logistic(-t - βx)`, `P(home) = logistic(βx - t)`, and `P(draw) = 1 - P(away) - P(home)`. Choose the pair with minimum domestic calibration log loss. This pre-target selection score is in-sample for the calibrator. Freeze the parameters for both arms before 2024/25.
- **Arm A:** domestic regular-season matches only. **Arm B:** the same domestic matches plus tier 1 versus tier 2 cup games played before 1 January 2025 in the pinned 2024/25 files, using the same `K`. Same-tier cup games and earlier cup seasons are excluded from both arms. After the cutoff, only domestic matches update ratings, using results from strictly earlier dates for each forecast. The target cup games never update either arm in Stage 1.
- **Stage 1 targets:** every pinned 2024/25 tier 1 versus tier 2 cup match on or after 1 January 2025 with an identifiable 90-minute outcome. One-leg ties sent to extra time or kicks are draws at 90 minutes. A second leg that went to extra time needs its own regulation score. The nominal home team receives home advantage unless the round is neutral by rule. Check venue sensitivity by dropping any known relocated target; the absence of a known relocation does not verify every venue.
- **Start-invariance:** repeat Arm A with a 200-point initial tier 1 lead. Use the same country settings and compare the tier gaps at the start of 2024/25, after the roster change and before any matches of that season. The test contrasts starting values with the same match and continuity rules.

### Scores and decision rules

- Report home/draw/away log loss, Brier score (sum over three outcomes), and ranked probability score (average over the two cumulative boundaries). Compare with that country's pre-2024/25 domestic home/draw/away frequencies; make the win and loss frequencies symmetric for a neutral ground.
- Report the top-tier club's observed minus expected points share and the difference in log loss, Arm A minus Arm B. Use 90% percentile intervals from 10,000 match-level bootstrap draws, seed 20261214. Keep predictions paired across arms; pooled resampling preserves country sample sizes. Repeated clubs and tournament selection mean these intervals are descriptive for the tested matches.
- Check domestic log loss from the cutoff through the end of 2024/25. If Arm B is worse by more than 0.005, investigate the implementation and the effect of earlier cup updates before interpreting its comparison with Arm A.
- **Keep the rule** if either country retains more than 25 Elo points of separation between the two starting assumptions, or if Arm A's absolute bias is at least 0.10 and its 90% interval excludes zero. **Deferred** if those failure conditions do not trigger and fewer than 50 targets are available, more than 20% are excluded, or cross-season identities are unresolved. Stage 1 can flag failure; it cannot establish a pass.
- **Continuity becomes supporting evidence** only if Stages 1 and 2 together have at least 50 targets, start-invariance passes in both countries, the Arm A bias interval includes zero with absolute bias below 0.10, and Arm A's pooled log loss is no more than 0.03 worse than Arm B's. Applies only to pyramids with at least eight continuous seasons in both tiers. Continuity alone still cannot place a division.
- **Stage 2:** verify the 2025/26 public-reference cup targets before evaluation, including outcomes and venue basis. Keep them out of both fits. Arm B may use all eligible 2024/25 cup results, including the Stage 1 targets now in the past. Public reference rows are evaluation inputs only and stay local. Record the Stage 2 target exclusions and protocol before running it if needed.

### Stage 1 input manifest

**Domestic sources.** Use the [pinned OpenFootball JSON export](https://github.com/openfootball/football.json/tree/3b8066e9c5825a84536185b8f11482cee3c7cb97), `en.1`, `en.2`, `es.1`, and `es.2` for 2016/17 to 2024/25. Use [England Football.TXT](https://github.com/openfootball/england/tree/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34) for Championship 2016/17 and 2017/18, and [Spain Football.TXT](https://github.com/openfootball/espana/tree/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd) for Segunda 2021/22 through 2023/24. Fill only the nine unscored Segunda 2024/25 fixtures in [matchday 42](https://www.laliga.com/en-GB/laliga-hypermotion/results/2024-25/gameweek-42) with [Football Charts v2026.10](https://doi.org/10.5281/zenodo.23348754): Málaga versus Burgos, Huesca versus Eldense, Almería versus Tenerife, Cartagena versus Mirandés, Deportivo versus Elche, Oviedo versus Cádiz, Levante versus Eibar, Racing Santander versus Granada, and Córdoba versus Albacete. The other two matchday 42 fixtures retain the OpenFootball records. Football Charts is CC BY 4.0; see [input rights](PILOT.md#inputs-and-reuse). Exclude all domestic play-offs, 21 Reus awards and the Bolton versus Brentford award. Unplayed, abandoned, and placeholder rows never supply an outcome.

**Identity.** Normalize punctuation, accents and case; drop English terminal `FC` and `AFC`, and treat `and` and `&` the same in club names. Resolve Spain's short/full aliases for Atlético de Madrid, Alavés, Espanyol, Celta, Rayo, Betis, Real Madrid, Real Sociedad and Valladolid against the rosters. Reserve suffixes stay in club identities. Every domestic season reconciles to its full directed pair set and the two rosters have no club in common. Every transition introduces and loses three tier-2 clubs outside the tracked English set and four outside the tracked Spanish set. The cross-tier edges within the tracked set are:

| New season | England up | England down | Spain up | Spain down |
| --- | --- | --- | --- | --- |
| 2017/18 | Brighton, Huddersfield, Newcastle | Hull, Middlesbrough, Sunderland | Getafe, Girona, Levante | Granada, Osasuna, Sporting Gijón |
| 2018/19 | Cardiff, Fulham, Wolves | Stoke, Swansea, West Brom | Huesca, Rayo, Valladolid | Deportivo, Las Palmas, Málaga |
| 2019/20 | Aston Villa, Norwich, Sheffield United | Cardiff, Fulham, Huddersfield | Granada, Mallorca, Osasuna | Girona, Huesca, Rayo |
| 2020/21 | Fulham, Leeds, West Brom | Bournemouth, Norwich, Watford | Cádiz, Elche, Huesca | Espanyol, Leganés, Mallorca |
| 2021/22 | Brentford, Norwich, Watford | Fulham, Sheffield United, West Brom | Espanyol, Mallorca, Rayo | Eibar, Huesca, Valladolid |
| 2022/23 | Bournemouth, Fulham, Nottingham Forest | Burnley, Norwich, Watford | Almería, Girona, Valladolid | Alavés, Granada, Levante |
| 2023/24 | Burnley, Luton, Sheffield United | Leeds, Leicester, Southampton | Alavés, Granada, Las Palmas | Elche, Espanyol, Valladolid |
| 2024/25 | Ipswich, Leicester, Southampton | Burnley, Luton, Sheffield United | Espanyol, Leganés, Valladolid | Almería, Cádiz, Granada |

**Cup outcomes and venues.** The following use [EFL Cup 2024/25](https://github.com/openfootball/england/blob/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2024-25/eflcup.txt), [FA Cup 2024/25](https://github.com/openfootball/england/blob/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2024-25/facup.txt), and [Copa del Rey 2024/25](https://github.com/openfootball/espana/blob/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2024-25/cup.txt), home club first. All entries use nominal home by format. No neutral round occurs in this set and no relocation was identified in the records inspected. For example, the FA confirms [Plymouth versus Liverpool at Home Park](https://www.thefa.com/news/2025/feb/09/plymouth-stun-liverpool-in-emirates-fa-cup-20250209) and [Preston versus Aston Villa at Deepdale](https://www.thefa.com/news/2025/mar/30/emirates-fa-cup-quarterfinal-aston-villa-preston). Outcomes without a note use the file's regulation score. Zero eligible Stage 1 targets were excluded. No 2025/26 fixture enters Stage 1.

| Date | EFL Cup match used only by Arm B | 90-minute score | Score basis if extra time or kicks |
| --- | --- | --- | --- |
| 2024-08-27 | Crystal Palace vs Norwich City | 4-0 | |
| 2024-08-28 | Wolverhampton Wanderers vs Burnley | 2-0 | |
| 2024-08-28 | Cardiff City vs Southampton | 3-5 | |
| 2024-09-17 | Preston North End vs Fulham | 1-1 | Straight to kicks; [EFL match centre](https://www.efl.com/match-centre/g2484362) confirms regulation score |
| 2024-09-17 | Queens Park Rangers vs Crystal Palace | 1-2 | |
| 2024-09-18 | Coventry City vs Tottenham Hotspur | 1-2 | |
| 2024-09-24 | Manchester City vs Watford | 2-1 | |
| 2024-10-29 | Southampton vs Stoke City | 3-2 | |
| 2024-10-29 | Brentford vs Sheffield Wednesday | 1-1 | Straight to kicks; score separately recorded in the file |
| 2024-10-30 | Preston North End vs Arsenal | 0-3 | |

| Date | Held-out FA Cup match | 90-minute score |
| --- | --- | --- |
| 2025-01-09 | Fulham vs Watford | 4-1 |
| 2025-01-11 | Bristol City vs Wolverhampton Wanderers | 1-2 |
| 2025-01-11 | Leicester City vs Queens Park Rangers | 6-2 |
| 2025-01-11 | Norwich City vs Brighton & Hove Albion | 0-4 |
| 2025-01-11 | AFC Bournemouth vs West Bromwich Albion | 5-1 |
| 2025-01-11 | Brentford vs Plymouth Argyle | 0-1 |
| 2025-01-11 | Nottingham Forest vs Luton Town | 2-0 |
| 2025-01-12 | Southampton vs Swansea City | 3-0 |
| 2025-02-08 | Southampton vs Burnley | 0-1 |
| 2025-02-08 | Coventry City vs Ipswich Town | 1-4 |
| 2025-02-09 | Blackburn Rovers vs Wolverhampton Wanderers | 0-2 |
| 2025-02-09 | Plymouth Argyle vs Liverpool | 1-0 |
| 2025-02-28 | Aston Villa vs Cardiff City | 2-0 |
| 2025-03-01 | Crystal Palace vs Millwall | 3-1 |
| 2025-03-01 | Manchester City vs Plymouth Argyle | 3-1 |
| 2025-03-30 | Preston North End vs Aston Villa | 0-3 |

| Date | Held-out Copa del Rey match | 90-minute score | Score basis if extra time or kicks |
| --- | --- | --- | --- |
| 2025-01-03 | Granada vs Getafe | 0-0 | [LaLiga match report](https://www.laliga.com/en-GB/match/temporada-2024-2025-copa-del-rey-granada-cf-getafe-cf-4) separates regulation and the 0-1 extra-time result |
| 2025-01-03 | Racing Ferrol vs Rayo Vallecano | 1-3 | |
| 2025-01-04 | Huesca vs Real Betis | 0-1 | |
| 2025-01-04 | Tenerife vs Osasuna | 1-2 | |
| 2025-01-04 | Almería vs Sevilla | 4-1 | |
| 2025-01-05 | Elche vs Las Palmas | 4-0 | |
| 2025-01-05 | Racing Santander vs Celta Vigo | 2-3 | |
| 2025-01-05 | Cartagena vs Leganés | 1-2 | |
| 2025-01-07 | Eldense vs Valencia | 0-2 | |
| 2025-01-15 | Almería vs Leganés | 2-3 | |
| 2025-01-15 | Elche vs Atlético de Madrid | 0-4 | |

The 27 targets are 16 in England and 11 in Spain. None of the eligible England EFL Cup meetings occur after the cutoff. None of the eligible Spain cup meetings precede it, so the two arms must agree exactly in Spain in Stage 1.

### Stage 1 results, 14 December 2026

**Verdict: keep the rule.** After eight season transitions, England and Spain both retained more than the pre-registered 25-point limit from the 200-point starting assumption. In Spain, the continuity-only arm also underpredicted the top-tier clubs' points share by 0.221, with the 90% interval above zero. This result applies to the tested Elo replay and two pyramids; it does not establish that every continuity model will behave the same way.

| Country | Calibration matches | K | Home advantage | Ordered logit β, t | Tier gap with equal starts | Tier gap with +200 tier 1 start | Residual difference |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| England | 5,591 | 20 | 50 | 2.273, 0.551 | 227.4 | 256.2 | **28.8** |
| Spain | 5,031 | 15 | 75 | 2.342, 0.679 | 157.9 | 185.3 | **27.5** |

Tier gaps are at the start of 2024/25, in Elo points, averaged across each full roster. They are internal diagnostics of sensitivity to initialization. Holdout results below use 90-minute outcomes only. Bias is observed minus expected points share for the tier 1 club. A positive difference in log loss favours the model with earlier cup links.

| Country | Held-out matches | Tier 1 win/draw/loss | Arm A log loss | Arm B log loss | Base-rate log loss | A minus B, 90% interval | Arm A bias, 90% interval | Arm B bias, 90% interval |
| --- | ---: | --- | ---: | ---: | ---: | --- | --- | --- |
| England | 16 | 13/0/3 | 0.8058 | 0.8007 | 0.9668 | +0.0051 (-0.0017 to +0.0110) | +0.080 (-0.095 to +0.239) | +0.076 (-0.098 to +0.234) |
| Spain | 11 | 8/1/2 | 0.9267 | 0.9267 | 1.2334 | 0.0000 | +0.221 (+0.029 to +0.388) | +0.221 (+0.029 to +0.388) |
| Pooled | 27 | 21/1/5 | 0.8551 | 0.8521 | 1.0754 | +0.0030 (-0.0010 to +0.0065) | +0.137 (+0.012 to +0.256) | +0.135 (+0.009 to +0.254) |

| Country | Brier A / B / base rate | Ranked probability score A / B / base rate | Domestic fixtures after cutoff | Domestic log loss A / B |
| --- | --- | --- | ---: | --- |
| England | 0.4206 / 0.4172 / 0.5823 | 0.1909 / 0.1893 / 0.2611 | 460 | 1.00486 / 1.00548 |
| Spain | 0.5440 / 0.5440 / 0.7559 | 0.2078 / 0.2078 / 0.3155 | 432 | 0.99078 / 0.99078 |
| Pooled | 0.4709 / 0.4688 / 0.6530 | 0.1978 / 0.1969 / 0.2833 | | |

The England improvement from ten earlier EFL Cup ties was small and its paired interval spans zero. Spain's identical forecasts in both arms follow from having no eligible earlier cup matches; they do not measure the value of cup results. All 11 Spanish targets were hosted by the nominal second-tier club. Cup entries, home draws and team selection make this a test of predictions on those matches, rather than a representative comparison across whole rosters. No known-relocation sensitivity run could remove a match, since the venue check found no documented relocation among the frozen targets.

**Verification.** Fitting used SciPy 1.18.1 and NumPy 2.5.5 after the pre-registration commit (`3e27b3e`). The replay checked that the held-out targets were identical across arms and that removing the targets from the input entirely left every domestic prediction unchanged. Spain's cup predictions matched exactly. Every daily batch conserved the Elo points of the clubs that played. The diagnostic used 27 of 27 frozen cup targets and met the domestic-loss check in both countries.

**Decision after Stage 1.** Close Stage 2 as a route to changing the continuity policy. Keep the 2025/26 cross-tier cup matches as an untouched modeling holdout for the next method comparison. A future continuity test requires a new pre-registration and different evidence or a different model. Compare plain Elo with a model that estimates explicit league or tier effects from direct matches. Test each candidate under shifted starting ratings and verify that the first published season has enough prehistory to limit starting-value effects. The Stage 1 residuals show why that check matters; they do not establish a fixed warm-up length.

## League effects versus Elo: pre-registration, 14 December 2026

**Question.** With the same audited inputs, including direct matches between divisions, does a model with explicit division strengths predict held-out matches between divisions at least as well as plain Elo while depending less on its starting assumptions? This compares two candidates on one European panel. It does not select a production estimator, set publication thresholds, or produce league positions.

### Panel, window, and inputs

- **Divisions.** The nine audited divisions: Premier League, Championship, La Liga, Segunda, Bundesliga, Serie A, Ligue 1, Primeira Liga, and Eredivisie. Primera Federación stays out: its 2025/26 cup matches against the top two tiers remain reserved and unfitted for a later tier-3 test.
- **Window.** Both models start on 1 July 2024 and use 2024/25 and 2025/26 only. Five of the nine divisions have two audited seasons, so the panel uses the same window for all nine. The earlier English and Spanish seasons are not used, so no division has more prehistory than another.
- **Domestic inputs.** Regular-season matches in all nine divisions for both seasons, using the pinned sources and fixes recorded in [PILOT.md](PILOT.md) and the Stage 1 manifest above. Exclude play-offs, awards, and matches not played to completion in one sitting. This excludes Montpellier versus Saint-Étienne and Nantes versus Toulouse, both ended early, and NAC Breda versus Heerenveen, which finished the next day. Exclude [Union Berlin versus Bochum](https://www.bundesliga.com/en/bundesliga/news/dfb-rules-in-favour-of-bochum-win-union-berlin-lighter-hit-player-appeal-30346): the teams played out the final minutes without attacking and the result was later awarded.
- **Cup inputs.** The 37 verified 2024/25 tier 1 versus tier 2 cup matches in the Stage 1 manifest (10 EFL Cup, 16 FA Cup, 11 Copa del Rey). No other cup match is an input.
- **UEFA inputs.** From the local Batch 2 ledger: the 153 matches in 2024/25 between clubs from two different pilot leagues, plus the 15 matches between clubs from the same pilot league in either season. Matches between pilot leagues in 2025/26 are targets, never inputs.
- **Clubs outside the panel.** The primary run excludes every match against a club outside the nine divisions. One sensitivity run, described below, adds them.
- **Rows that stay local.** The Batch 2 ledger includes CC BY-SA 4.0 adapted rows, and target set C is built from offline verification sources. Both are used offline only. Any club-name alias drawn from those rows, where reuse rights are unresolved, also stays local. This document reports aggregate diagnostics, matching rules, counts, and file hashes, never those rows.

### Targets, frozen before any fit

- **Target set U.** The 161 matches in 2025/26 between clubs from two different pilot top flights, including qualifiers. In that set, 158 rows have nominal home venues and three are UEFA finals at neutral grounds.
- **Target set C.** All 2025/26 tier 1 versus tier 2 cup matches in England and Spain: the FA Cup proper, the EFL Cup, and Copa del Rey matches between La Liga and Segunda. The Batch 1 counts were 17, 8, and 15, for 40 in total. The list is a normalized join of RSSSF and Wikipedia records, which are offline verification sources under [Inputs and reuse](PILOT.md#inputs-and-reuse), so its rows stay local like the UEFA rows.
- **Outcome.** Every target is scored as a 90-minute win, draw, or loss for the home side.
  - A one-leg tie that went to extra time or kicks counts as a draw at 90 minutes. This includes EFL Cup rounds that go straight to kicks.
  - A second leg that went to extra time needs its own verified 90-minute score. Check the ledger's separately recorded regulation score for any such leg before including it.
  - A target whose outcome cannot be established under these rules is excluded, with a reason.
- **Venue.** Finals, and rows flagged as relocated or neutral, get no home advantage. Every other target uses the nominal home side "by format".
- **Targets never update either model.** Both models make each forecast without any target result, in either target set.

### Models

**Elo baseline (E).** Use the Stage 1 Elo formula, with every club in the nine divisions in one pool.
- Every club starts at 1,500 on 1 July 2024.
- A club entering a division in 2025/26 from outside the nine takes the mean end-of-season rating of the clubs that left that division for outside the nine. Clubs moving between tracked divisions keep their ratings.
- `K = 20`. Home advantage is 60 Elo points for every match with a nominal home side and 0 at a neutral ground. Both are fixed in advance; nothing is tuned.
- Convert rating differences to probabilities with the Stage 1 symmetric ordered logit:
  - Fit one domestic `β, t` pair per country.
  - Fit one pooled pair for UEFA and cup matches.
  - Fit them on Monday-snapshot forecasts (see the shared schedule) of input matches dated 1 January to 30 June 2025, then freeze them before 2025/26.

**League-effect model (L).** A draw-aware pairwise model with a strength for each club in each season and an explicit strength for each division, fitted by penalized maximum likelihood (a posterior mode).
- For a match between home club `a` and away club `b` in season `y`:
  - `η = s(a,y) − s(b,y) + h(g)`, where `h(g)` is zero at a neutral ground.
  - `P(home) = logistic(η − t(k))`, `P(away) = logistic(−η − t(k))`, and `P(draw) = 1 − P(home) − P(away)`.
- Home-advantage groups `g`:
  - domestic league matches, one per country;
  - UEFA matches, one shared group.
  - Cup matches use their country's domestic league home advantage, not a separate group. Spain's eleven 2024/25 cup inputs were all hosted by the second-tier club, so a free cup home advantage would absorb the tier gap the cups are meant to measure.
- Draw groups `k`: domestic league matches, one per country; and one shared group for UEFA and cup matches.
- `h` is unpenalized. `t` is positive and unpenalized.
- **Minimum data per group.** Every home-advantage and draw group must have at least 30 input matches at every fit date in every run, including bridge removals. The input manifest confirms this for the primary run. If a removal run leaves a group below 30, fix that group's parameter at its value from the primary fit at the same date, and record it.
- Gaussian penalties, in logit units. They are fixed in advance and not tuned.
  - **Club within division:** `s(c,y)` around `D(d,y)`, where `d` is the club's division in season `y`. Standard deviation `τ = 0.60`.
  - **Club between seasons:** for a club present in both seasons, wherever it plays, `s(c,2025)` around `s(c,2024)`, standard deviation `σ = 0.35`. This is the continuity link. It informs the estimate but is never the only link to a division: every top flight has direct UEFA matches with the other six, and each second tier has direct cup matches with its own top flight.
  - **Division prior:** `D(d,2024)` around `m(d)`, standard deviation `τ_D = 1.50`. The prior is deliberately weak, and `m(d) = 0` in the primary run.
  - **Division between seasons:** `D(d,2025)` around `D(d,2024)`, standard deviation `σ_D = 0.15`.
  - **Entrants:** a club entering a division in 2025/26 from outside the nine has prior mean `D(d,2025)` plus `ē(d)`, the mean 2024/25 deviation `s(c,2024) − D(d,2024)` of the clubs that left division `d` for outside the nine. `ē(d)` is a function of the fitted parameters, not a fixed number. If a division has entrants but no such leavers, `ē(d) = 0`.
  - **Which rule applies.** The two rules never both apply to one club. A club with a 2024/25 parameter, meaning it played in one of the nine divisions in 2024/25, uses the continuity penalty plus the penalty around its 2025/26 division's `D`, with no entrant offset. This includes clubs promoted or relegated between tracked divisions. Only a club without a 2024/25 parameter uses the entrant rule. Elo follows the same split: tracked clubs keep their ratings, and only clubs from outside the nine take the leavers' mean, or the division's mean if there were no such leavers.
- Optimizer: L-BFGS-B. Report any fit that does not converge, and check the implementation before interpreting results.

**What the division strengths rest on.** In this model `D` is informed by more than matches between divisions. The penalty around `D` ties each division's strength to its clubs; continuity ties 2025/26 clubs to their 2024/25 strengths; and `D(d,2025)` is tied to `D(d,2024)`. With no matches between divisions, those penalties and the prior `m(d)` would decide `D`. The panel has direct bridges by design (UEFA between every pair of top flights, and cups between each second tier and its top flight), so the experiment cannot show that `D` is estimated from matches between divisions alone. It measures how sensitive `D` is to two specified perturbations: a 200-point shift in one division's starting assumption, and the removal of named bridges.

**Shared schedule.** All dates are the match dates recorded in the sources, grouped into ISO weeks (Monday to Sunday).
- **Elo state.** Elo updates daily: every match on a date is forecast from the ratings at the start of that date, then all of that date's updates are applied together, as in Stage 1. Targets are forecast but never applied.
- **Elo forecasts.** Every Elo forecast that is scored or used for calibration comes from the rating snapshot at the start of the Monday of the match's week. That snapshot includes all daily updates through the previous Sunday. This applies to the 2025 calibration window as well as to 2025/26, so calibration and evaluation use the same forecast lag.
- **League-effect fits.** Fit the model once per ISO week, covering all 2025/26 domestic regular-season matches and both target sets. Each fit uses all non-target inputs dated before that Monday, from 1 July 2024 on, including parameters for 2025/26 rosters. Every match in the week is forecast from that fit. The model makes no forecasts in 2024/25 and needs no calibration window.
- **Domestic check window.** Score all 2025/26 domestic regular-season inputs.

**The 1 July 2025 checkpoint.** This is the state after every input dated up to 30 June 2025, with 2025/26 rosters applied and before any 2025/26 match.
- **Elo:** the mean rating of each division's 2025/26 roster after the entrant rule.
- **League-effect model:** `D(d,2025)` from a fit on inputs dated before 1 July 2025 that includes the 2025/26 roster parameters.
- **Relative strength** for both is that value minus the mean of the other eight divisions.

**Common unit.** For comparisons across models, convert logit units at 1 logit to `400 / ln 10`, about 173.7 Elo points. This is a reporting convention only. A division's relative strength is its mean club rating (Elo) or `D` (league-effect model), minus the mean of the other eight divisions.

### Measures

1. **Accuracy on U and C.** Report home/draw/away log loss, Brier score, and ranked probability score, each with a base-rate reference as in Stage 1. Report the paired mean difference in log loss, league-effect model minus Elo, with a 90% interval:
   - 10,000 match-level bootstrap draws with seed `20261215`;
   - for U only, also a cluster bootstrap that resamples league pairs with eligible targets (21 before exclusions).
2. **Bias.**
   - On C: the tier 1 club's observed minus expected points share (using 1, 0.5, and 0 for win, draw, and loss), for each model. Use the same match-level draws for the 90% bias interval.
   - On U: for each of the seven top flights, the same quantity across its matches. These seven are descriptive flags, not tests.
3. **Starting sensitivity.**
   - For each of the nine divisions in turn, rerun both models with that division shifted up by 200 Elo-equivalent at the start. In Elo, its clubs start at 1,700. In the league-effect model, `m(d)` becomes `200 / 173.7`.
   - Report how much of the shift remains in that division's relative strength, versus the primary run, on 1 July 2025 and on the date of the last U target.
   - The threshold is 25 Elo-equivalent on 1 July 2025.
4. **Bridge removal.** This measures sensitivity to bridges, so each run drops only bridge fixtures, meaning matches between clubs from two different tracked divisions. Domestic results, roster membership, continuity, entrant rules, and same-league UEFA matches are never removed. There are twelve runs per model, each against the primary inputs:
   - **Bridge club, one run per top flight.** Rank the division's clubs by their 2024/25 UEFA matches against clubs from the other six pilot top flights. Drop all such matches involving the top-ranked club. If clubs tie for the top count, drop the bridge fixtures of every tied club in the same run. The club stays in its division with its full domestic schedule.
   - **Bridge club, one run each for the Championship and Segunda.** Rank by the club's appearances among the 37 cross-tier cup inputs, and drop that club's cup inputs, with the same tie rule. If a tie would drop every cup input for that second tier, run it anyway and label the run "all cup bridges removed".
   - **Competition, three runs.** Drop every 2024/25 Champions League match, then every Europa League match, then every Conference League match, between clubs from two different pilot top flights.

   The input manifest names the club or clubs removed in each run, with their fixture counts.

   For each run:
   - **Elo** is replayed from 1 July 2024 without the dropped fixtures.
   - **The league-effect model** is fitted once, at the 1 July 2025 checkpoint.
    - **Probability settings.** Elo's ordered logit `β, t` stay frozen at the primary run's values because this measure reads strengths. The league-effect model's home-advantage and draw parameters are refitted with everything else, subject to the minimum-data rule above.

   Report how far every division's relative strength moves at the checkpoint, against the primary run. A move above 50 Elo-equivalent marks that division as bridge-sensitive. This is a diagnostic for later thresholds and does not change the verdict.
5. **Domestic check.** Report 2025/26 domestic log loss under the shared schedule. If the two models differ by more than 0.02, or any fit failed to converge, check the implementation before reading the target results.

### Sensitivity runs

- **Elo with `K = 40`.** Its own calibration on the same dates; all measures except bridge removal. This answers whether Elo only needs faster updates.
- **Clubs outside the panel.** Add every match against a club outside the nine, in both seasons, as an input. The 2025/26 matches against outside clubs are not targets, so they add cross-league evidence during the evaluation season.
  - In the league-effect model, each outside club has its own season strength around a single shared outside mean, with standard deviation 1.0 and the mean estimated. No association is treated as a division.
  - In Elo, outside clubs start at 1,500.
  - Report the change in U accuracy and in each division's relative strength. This measures what indirect links through shared outside opponents add.
- **Venue.** Rescore U and C without the targets that have no home advantage or a flagged venue. This needs no refit.

### Decision rules

**Gates, defined once.**
- **Implementation:** every fit converged, and 2025/26 domestic log loss differs between the models by at most 0.02.
- **Starting test:** a model passes if no division keeps more than 25 Elo-equivalent of the 200-point shift on 1 July 2025.
- **U margin:** the upper end of the 90% interval for the league-effect model's log loss minus Elo's on U is at most +0.01, under both bootstraps.
- **C margin:** the same upper end on C is at most +0.03.
- **C bias:** the league-effect model fails if its tier 1 bias on C has an absolute value of at least 0.10 and a 90% interval that excludes zero. Otherwise it passes.
- **C deferred:** more than 20% of C targets are excluded. The C margin and C bias are then untested, neither passed nor failed.

**Verdicts.** Apply these in order. The first that matches is the verdict.

1. **Not interpretable yet** if the implementation gate fails. Fix and rerun; this is not a verdict on either model.
2. **Deferred** if more than 10% of U is excluded or club identities across sources are unresolved.
3. **Identification unresolved** if the league-effect model fails the starting test, whatever its accuracy. The next step is more history, not a method choice.
4. **Elo stays the baseline** if the league-effect model fails the U margin, or C is tested and it fails the C margin.
5. **Advances for top flights; tier gap failed** if C is tested, the league-effect model passes the C margin, and it fails C bias. It becomes the lead candidate for comparing top flights. Its second-tier strengths are not usable for placement until a new pre-registered test of tier gaps passes.
6. **Advances for top flights; tier gap untested** if C is deferred. The consequence is the same as verdict 5, and the reason is recorded as untested rather than failed.
7. **Advances** if C is tested and the league-effect model passes the C margin and C bias. It becomes the lead candidate for both top flights and second tiers.

Report Elo's starting test result whatever the verdict. If Elo also passes, record that the league-effect model's case rests on accuracy and interpretability rather than on sensitivity to starting values.

### What a result can and cannot establish

**What an advance establishes.** Every claim is limited to this panel, these inputs, and the fixed settings above.
- **Starting values:** shifting one division at a time by 200 Elo-equivalent left at most 25 in that division's relative strength after one season of inputs. That is sensitivity to one finite, specified perturbation. It is not invariance to every start or prior, and it does not show the strengths come from matches between divisions alone (see "What the division strengths rest on").
- **Top flights (any advance):** on the eligible U targets, the league-effect model's 90-minute forecasts were within the 0.01 margin of Elo's log loss. That is non-inferiority within a margin, not superiority.
- **Second tiers (verdict 7 only):** on the C targets, its forecasts were within the 0.03 margin of Elo's, with no material tier 1 bias. Verdicts 5 and 6 establish nothing about tier gaps.

**It cannot establish:**
- **Any position, rank range, or publication state.** No positions, ranges, or states are produced.
- **Whole-roster validity.** UEFA and cup targets involve qualifiers and cup entrants, mostly from the upper parts of their leagues. The model carries a division's strength to its lower clubs through domestic results, and this experiment does not test that step.
- **Sparser regions.** Every pair of the seven top flights met directly in both seasons. Batches 3 and 4 will have far fewer links.
- **Settings or a warm-up length.** The penalties and `K` are fixed, not tuned or validated. A passed identification test on this panel says nothing about the warm-up a sparser region needs.
- **Venue precision.** Venues are provisional except where flagged, so venue precision is limited to the sensitivity run.

### Milestone before fitting

The [frozen input manifest](EXPERIMENT-INPUTS.md) records the source counts, season rosters, exceptions, and local file hashes.

**"Method comparison: inputs frozen."** Commit the following before any fit:
1. **Division membership.** The roster of each of the nine divisions for both seasons, with every entrant and leaver between 2024/25 and 2025/26. The tracked moves between divisions are recorded by name.
2. **Identity map.** One identity per club across domestic files, the cup files, and the UEFA ledger. Commit the matching rules and counts. Aliases from CC0 sources may be listed. Aliases taken from rows with unresolved reuse rights stay in a local file, represented here by its SHA-256 and alias counts. Unresolved identities are listed by count and source.
3. **Target set C.** Counts by competition, round, outcome basis, and venue basis, plus the SHA-256 of the local frozen target file. The full rows stay local. Each exclusion is listed with its reason and a link to the organizer or public record that shows it.
4. **Target set U.** Counts by league pair, venue basis, and outcome basis, plus the SHA-256 of the local frozen target file. The rows themselves stay local.
5. **Input counts** by division, season, and source, with every exclusion and its reason, and the minimum count in each home-advantage and draw group at every fit date of the primary run.

After that commit, the parent runs the primary, sensitivity, starting-shift, and bridge-removal runs and records a result section here, labelled as an internal diagnostic.

**After the result:**
- **Verdicts 5 to 7:** run the Batch 3 inventory and test the same model on Leagues Cup and CONMEBOL links. Verdicts 5 and 6 also queue a pre-registered tier-gap test using more cup seasons and Primera Federación.
- **Verdict 3:** audit 2023/24 domestic and UEFA results for the five newer divisions before Batch 3.
- **Verdict 4:** record why, and carry both candidates into Batch 3.
- **Verdict 2:** resolve the exclusions or identities and rerun without changing any rule above.

### League-effects comparison results, 14 December 2026

**Verdict: Elo stays the baseline (verdict 4).** The league-effect model passed the starting test in all nine divisions and had lower mean log loss on both holdouts. The upper ends of the paired 90% intervals exceeded the pre-registered margins: **+0.015 and +0.022** on UEFA matches against a +0.01 limit, and **+0.060** on cups against a +0.03 limit. The cup bias gate passed. Carry both candidates into Batch 3. This verdict concerns a forecast comparison on these matches; neither candidate is ready for league placement.

#### Held-out and domestic forecasts

Entries show **Elo / league effects / base rate**. The base rate uses 2024/25 domestic frequencies pooled across countries for U and by country for C and domestic matches. Neutral references split the win and loss frequency equally. Log-loss differences are league effects minus Elo, with paired 90% intervals. The match bootstrap preserves the two country counts in C.

| Set | Matches | Log loss | Brier score | Ranked probability score | Log-loss difference | Match interval | League-pair interval |
| --- | ---: | --- | --- | --- | ---: | --- | --- |
| U: UEFA | 161 | 0.9746 / 0.9465 / 1.0213 | 0.5855 / 0.5613 / 0.6140 | 0.2293 / 0.2161 / 0.2374 | -0.0281 | -0.0700 to +0.0154 | -0.0744 to +0.0219 |
| C: domestic cups | 40 | 1.0222 / 0.9587 / 1.1158 | 0.6031 / 0.5647 / 0.6802 | 0.2123 / 0.1957 / 0.2519 | -0.0635 | -0.1757 to +0.0598 | |
| Domestic check | 3,373 | 1.0279 / 1.0157 / 1.0743 | 0.6153 / 0.6080 / 0.6499 | 0.2125 / 0.2090 / 0.2294 | -0.0122 | | |

The domestic difference is below the 0.02 implementation threshold. In C, observed minus expected tier 1 points share was **+0.137** for Elo (+0.035 to +0.235) and **-0.058** for the league-effect model (-0.160 to +0.041). On U, per-league bias flags are descriptive because the same matches feed two leagues' summaries:

| League | U matches | Elo bias | League-effect bias |
| --- | ---: | ---: | ---: |
| Premier League | 70 | +0.175 | +0.039 |
| La Liga | 56 | -0.046 | -0.024 |
| Bundesliga | 51 | +0.054 | +0.153 |
| Serie A | 37 | -0.083 | -0.130 |
| Ligue 1 | 48 | -0.050 | -0.082 |
| Primeira Liga | 34 | +0.015 | +0.136 |
| Eredivisie | 26 | -0.288 | -0.194 |

#### Starting assumptions and bridge removals

Each cell shows the residual in the shifted division's relative strength in Elo-equivalent points **on 1 July 2025 / at the Monday snapshot for the last U target**. The start test threshold is 25 at the July checkpoint. The Elo residuals stay fixed after the checkpoint because the 2025/26 primary run takes updates only from matches within each division, including the same-division UEFA matches. With fixed rosters, those Elo transfers preserve the division means.

| Division shifted by +200 | Elo, K 20 | League effects | Elo, K 40 |
| --- | ---: | ---: | ---: |
| Premier League | 149.3 / 149.3 | 5.4 / 5.3 | 135.6 / 135.6 |
| Championship | 166.8 / 166.8 | 9.8 / 7.8 | 162.7 / 162.7 |
| La Liga | 152.3 / 152.3 | 5.9 / 5.8 | 140.6 / 140.6 |
| Segunda | 167.4 / 167.4 | 11.1 / 8.8 | 165.8 / 165.8 |
| Bundesliga | 186.9 / 186.9 | 8.8 / 8.7 | 175.5 / 175.5 |
| Serie A | 185.2 / 185.2 | 6.3 / 6.2 | 172.6 / 172.6 |
| Ligue 1 | 188.0 / 188.0 | 8.6 / 8.4 | 178.1 / 178.1 |
| Primeira Liga | 191.8 / 191.8 | 11.2 / 11.1 | 185.1 / 185.1 |
| Eredivisie | 190.7 / 190.7 | 11.2 / 11.1 | 182.9 / 182.9 |

The league-effect model's estimates were more sensitive to removing observed links. Dropping the 20 ties involving the two Eredivisie bridge clubs moved its effect by **-105.5** relative to the other divisions. Removing the Champions League moved six divisions beyond 50 points in absolute terms. Removing the Europa League moved the Eredivisie by **+63.5**. Elo moved at most **4.1** in any bridge removal and retained most of the imposed starting shift, so its small movements do not show strong anchoring.

Each cell below is the signed change at the July checkpoint, **Elo / league effects** in Elo-equivalent points. `PL`, `CH`, `LL`, `SE`, `BL`, `SA`, `L1`, `PT`, and `NL` correspond to the division order in the start table. The removal inputs are in the [frozen manifest](EXPERIMENT-INPUTS.md#bridge-exclusions-for-sensitivity-runs).

| Bridge removed | PL | CH | LL | SE | BL | SA | L1 | PT | NL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Premier League club | -1.9 / -8.4 | -0.2 / -8.3 | +1.4 / +15.5 | 0.0 / +15.0 | 0.0 / -2.2 | -0.3 / -5.2 | -0.3 / -10.5 | +0.8 / +7.9 | +0.4 / -3.8 |
| Championship clubs | 0.0 / +1.6 | 0.0 / -19.0 | 0.0 / +2.6 | 0.0 / +2.4 | 0.0 / +2.4 | 0.0 / +2.6 | 0.0 / +2.7 | 0.0 / +2.2 | 0.0 / +2.4 |
| La Liga club | 0.0 / -1.2 | 0.0 / -0.6 | -1.8 / -20.5 | -0.1 / -19.4 | +0.5 / +10.6 | -0.1 / +0.7 | -0.1 / -2.4 | +1.8 / +31.7 | 0.0 / +1.1 |
| Segunda clubs | 0.0 / +0.3 | 0.0 / -0.1 | -0.2 / +0.4 | +0.2 / +1.8 | 0.0 / -0.9 | 0.0 / 0.0 | 0.0 / -0.3 | 0.0 / -0.6 | 0.0 / -0.5 |
| Bundesliga club | 0.0 / -0.1 | 0.0 / 0.0 | -0.4 / -2.3 | -0.1 / -2.2 | -0.8 / -20.8 | -0.4 / -3.2 | +0.8 / +12.8 | +0.9 / +15.5 | 0.0 / +0.3 |
| Serie A club | +0.4 / +6.4 | 0.0 / +7.2 | 0.0 / -2.3 | 0.0 / -1.8 | +0.4 / -5.0 | -1.7 / -13.9 | -0.2 / -3.6 | 0.0 / -3.0 | +1.0 / +15.9 |
| Ligue 1 club | +0.7 / +19.9 | 0.0 / +18.1 | -0.3 / -7.3 | 0.0 / -7.6 | +0.1 / -5.1 | +0.5 / +7.1 | -1.0 / -15.4 | 0.0 / -2.2 | -0.1 / -7.6 |
| Primeira Liga club | 0.0 / +3.7 | 0.0 / +3.1 | -1.1 / -8.0 | 0.0 / -7.8 | -0.6 / -5.4 | +0.3 / +6.5 | +1.1 / +22.9 | +0.9 / -4.8 | -0.6 / -10.1 |
| Eredivisie clubs | +0.2 / +19.9 | 0.0 / +19.7 | +0.7 / +19.4 | +0.1 / +19.1 | -0.2 / +3.7 | -0.7 / +6.7 | -1.2 / -1.6 | +0.5 / +18.8 | +0.5 / -105.5 |
| Champions League | -3.4 / +58.2 | -0.4 / +53.4 | -0.2 / +26.7 | 0.0 / +24.7 | +2.6 / -57.7 | -0.4 / +56.0 | -1.4 / -99.6 | +2.6 / +41.5 | +0.5 / -103.4 |
| Europa League | -4.1 / -34.3 | -0.2 / -30.1 | +1.0 / -6.2 | -0.1 / -4.6 | +1.9 / +12.9 | -3.6 / -23.0 | +0.3 / +22.6 | +0.6 / -0.8 | +4.1 / +63.5 |
| Conference League | -1.0 / -7.8 | -0.1 / -7.1 | +0.1 / +3.3 | 0.0 / +3.5 | +0.6 / +5.0 | -0.2 / +3.9 | 0.0 / -0.2 | +0.6 / -1.0 | 0.0 / +0.6 |

#### Sensitivity runs

- **Elo with K 40.** Log loss was 0.9788 on U, 1.0136 on C, and 1.0234 domestically. Its tier 1 cup bias was +0.129 (+0.028 to +0.226). Recalibration and faster updating left all nine divisions above the 25-point starting threshold.
- **Outside opponents.** Adding 486 matches lowered U log loss from 0.9746 to 0.9523 for Elo and from 0.9465 to 0.9141 for the league-effect model. The larger run adds 2025/26 cross-league results before target dates, so this comparison measures the combined effect of the extra evidence and its timing. It does not change the primary verdict.
- **Venue.** The nominal-home-only results keep 158 UEFA and 39 cup targets. The league-effect log-loss differences are -0.0221 on U (-0.0645 to +0.0212, or -0.0675 to +0.0258 by league pair) and -0.0558 on C (-0.1710 to +0.0720). The forecast margins still fail.

Adding outside opponents moved relative strengths by the following amounts in Elo-equivalent points. The late snapshot is 25 May 2026, the Monday of the last U target's week.

| Division | Elo, July / late | League effects, July / late |
| --- | ---: | ---: |
| Premier League | +6.2 / +9.8 | +23.8 / +11.4 |
| Championship | -4.4 / -6.1 | +22.9 / +11.9 |
| La Liga | +2.2 / +3.0 | -0.6 / +2.9 |
| Segunda | -4.5 / -6.2 | -1.0 / +2.8 |
| Bundesliga | +5.3 / +6.7 | +39.1 / +52.2 |
| Serie A | -1.0 / +0.9 | -42.1 / -37.1 |
| Ligue 1 | -2.9 / -2.2 | -39.6 / -46.3 |
| Primeira Liga | +0.9 / -0.1 | +14.1 / +30.4 |
| Eredivisie | -1.8 / -5.8 | -16.5 / -28.2 |

**Verification.** Fitting used SciPy 1.18.1 and NumPy 2.5.5 after the input-freeze commit (`8b50d49`). All fits converged, the analytic gradient matched a finite-difference check, and all daily Elo updates conserved points. Replacing all 201 target outcomes and replaying both models left every target forecast identical. The match-level inputs and implementation used for this offline diagnostic stay local.
