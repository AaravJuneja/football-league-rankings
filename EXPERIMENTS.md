# Offline ranking experiments

These are research diagnostics. The [pilot inventory](PILOT.md) records what the inputs cover, and [METHODOLOGY.md](METHODOLOGY.md) describes the broader evaluation. No diagnostic publishes a league position or selects a production estimator. The [post-hoc review](#post-hoc-review-22-december-2026) at the end reinterprets the league-effects comparison without changing its frozen rules or verdict.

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

**Date correction, 25 December 2026.** The pinned JSON export dates 143 English fixtures from July 2020 as July 2019: 66 in the Premier League and 77 in the Championship. The replay above therefore processed them before the 2019/20 season began. The pinned England country text has the right dates. A rebuild from the written protocol reproduces the published England point estimates with the pinned dates, then gives these values with the years corrected:

| England | As published | Dates corrected |
| --- | ---: | ---: |
| K, home advantage | 20, 50 | 25, 50 |
| Ordered logit β, t | 2.273, 0.551 | 2.160, 0.553 |
| Tier gap, equal starts / +200 tier 1 start | 227.4 / 256.2 | 249.9 / 275.6 |
| Residual difference | 28.8 | **25.7** |
| Held-out log loss, Arm A / Arm B | 0.8058 / 0.8007 | 0.7960 / 0.7908 |
| Arm A / Arm B bias | +0.080 / +0.076 | +0.072 / +0.067 |

**The verdict stands.** England still exceeds the 25-point limit, now narrowly, and Spain fails independently on both its residual difference and its bias. The Spanish inputs have no misdated fixtures. The tables above keep the original values; use the corrected column for England.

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

#### Input correction check, 25 December 2026

The frozen `primary-inputs.csv` has [four errors in its 2025/26 domestic rows](EXPERIMENT-INPUTS.md#input-corrections-25-december-2026): two wrong Portuguese outcomes, one Segunda match that should have been excluded, and one wrong Segunda date. Rerunning the frozen code on the original file reproduced every stored value exactly. Rerunning it with all four corrected, leaving 6,949 inputs, changed the following:

| Quantity | Frozen inputs | Corrected inputs |
| --- | ---: | ---: |
| U log-loss difference, match interval | -0.02809 (-0.07001 to +0.01541) | -0.02809 (-0.07000 to +0.01542) |
| U league-pair interval, upper end | +0.02187 | +0.02188 |
| C log-loss difference, match interval | -0.06353 (-0.17575 to +0.05981) | -0.06353 (-0.17575 to +0.05981) |
| Domestic matches | 3,373 | 3,372 |
| Domestic log loss, Elo / league effects | 1.02788 / 1.01571 | 1.02773 / 1.01552 |

**Verdict 4 is unchanged.** The bridge-removal results did not move, because they are fitted before the first 2025/26 match. The largest change anywhere in the diagnostics was 0.11 Elo points. The tables above keep the frozen values.

## Match context and rotation, 2017/18 feasibility: pre-registration, 14 December 2026

**Question.** In 2017/18 Big Five league matches:
1. Do schedule flags derived from fixtures track measured rotation?
2. Does measured rotation relate to the errors of a results-only forecast?
3. Does a flag term fitted only on earlier matches lower forecast loss?

This is descriptive feasibility for the [match-context direction](METHODOLOGY.md#rotation-selection-and-match-context). It makes no causal claim and no adoption decision. It says nothing about domestic cups, cross-tier or cross-league matches, other leagues, or any season after 2017/18.

Stakes and season phase are outside this test. Certifying stakes needs standings with known timing, and season phase overlaps with the calendar of UEFA rounds. Days to the next UEFA match enters only as the retrospective flag `F_next`.

### Inputs

- **Lineups and 2017/18 results.** The Pappalardo and Massucco match archive described in [DATA.md](DATA.md#lineup-and-match-context-feasibility), archived locally as `wyscout-matches-7770422.zip`. Use the five 2017/18 domestic top flights: 1,826 matches, each with both starting elevens. The archive has no lineup timestamps, cups, or lower tiers.
- **Ratings warm-up.** The 2016/17 regular seasons of the Premier League, La Liga, Bundesliga, Serie A, and Ligue 1, from pinned CC0 OpenFootball files. The 2017/18 domestic scores come from the archive and are cross-checked against the pinned OpenFootball 2017/18 files.
- **UEFA dates.** Every 2017/18 Champions League and Europa League match involving a club from the five leagues, from qualifying rounds to the final. These dates feed the flags only and never update ratings.
   - **Champions League proper:** the pinned OpenFootball `cl.txt`, via its `football.json` export.
  - **Champions League qualifying and all Europa League rounds:** dates from [RSSSF's 2017/18 European cups page](https://www.rsssf.org/ec/ec201718.html). The pinned OpenFootball 2017/18 folder has no file for them.
   - **Cross-checks:** reconcile Champions League proper club-days against RSSSF and check entrant lists and selected dates against UEFA records.
  - **Local only.** Only dates are taken from the public source, and they stay in local files.
- **Not available.** Domestic cup dates are not in these sources. Rest is therefore measured since the previous league or UEFA match, which can overstate true rest. This gap is stated, not filled.
- **Identity and agreement.** One identity per club across the sources. If more than 1% of the 1,826 matches have an unresolved identity, or a score disagreement not settled by an organizer record, defer the whole test. Exclude any remaining unresolved matches and count them.
- **Freeze.** Commit counts, matching rules, and file hashes before any fit. Derived rows stay local.

### Features

All day counts are differences between the recorded local match dates. A side is one club in one match.

- **`F_past` (primary flag):** 1 if the side's previous known competitive match (league or UEFA) was 1 to 3 days earlier. It uses only past dates, so it was knowable before kickoff.
- **`F_next` (retrospective flag):** 1 if the side has a UEFA match 1 to 3 days later. A club's next tie can depend on draws and results after the forecast date, so this flag is labelled retrospective. It is reported only alongside past-only results and never decides an outcome.
- **`F_any`:** `F_past` or `F_next`; retrospective for the same reason.
- **UEFA club:** a club with at least one 2017/18 UEFA match, qualifiers included. Used for stratifying.
- **Continuity `C`:** for a side with six earlier 2017/18 league matches, the share of the club's 66 starts in those six matches that belong to players in this starting eleven, as defined in DATA.md. It is measured from the lineups and is never a forecast input.
- **Relative continuity `ΔC`:** `C` minus the club's mean `C` over its eligible 2017/18 appearances. Because that mean uses the whole season, `ΔC` is descriptive only. One starter present in all six earlier matches accounts for 6/66, about 0.091, of `C`.

### Negative control

The negative control asks whether something unrelated to real congestion can produce the same pattern: a type of club, or a time of the season. It moves only UEFA dates, and it uses only appearances that have no real congestion.

- **Control population:** sides of UEFA clubs whose real `F_past` and real `F_next` are both 0. These appearances had no league or UEFA match in the three days before, and no UEFA match in the three days after.
- **`P` (pseudo flag):** within the control population, 1 if one of the club's own UEFA dates, moved seven days later, falls 1 to 3 days before the appearance. `P` is 0 for every appearance outside the control population. League dates are never moved.
- **Q1 control:** the mean `ΔC` when `P = 1` minus when `P = 0`, within the control population.
- **Q3 control:** variant M1 with `P` in place of `F_past`, on the same weekly fitting schedule. It is scored on the same window, using matches where either side has `P = 1`.
- **Readings:**
  - **Informative:** at least 50 control appearances with `P = 1` for Q1, and at least 30 scored matches with `P = 1` for Q3. Below those counts, the control is **not informative**.
  - **Clean:** informative, and its 90% interval includes zero.
  - **Positive:** informative, and its interval excludes zero in the same direction as the real effect.

### Ratings

- Use the Stage 1 Elo formula, with a separate pool for each country. Every 2016/17 club starts at 1,500 on 1 July 2016.
- Clubs promoted for 2017/18 take the mean end-of-season rating of the clubs relegated from their league.
- `K = 20`. `HA = 60`, applied to the nominal home side.
- The gap is `d = R_home − R_away + HA`. That is the Stage 1 home rating difference, and it includes home advantage.
- Ratings update daily as in Stage 1: forecasts use ratings at the start of the date, and all of that date's league matches update afterward.
- Calibrate the Stage 1 symmetric ordered logit separately for each country. Fit it on forecasts made at the start of each date for 2016/17 matches from 1 January 2017 to the season's end, then freeze it.
- **Points share:** 1, 0.5, or 0 for the side. **Expected share:** `P(win) + 0.5 × P(draw)`. **Residual:** observed share minus expected share.

**Implementation checks.** A failure here is a bug: fix it and rerun before reading anything.
- Daily updates conserve points.
- There is no leakage: changing every outcome on or after a date leaves all forecasts for that date unchanged.
- Identity reconciliation and score agreement meet the input rule above.

**Baseline diagnostic.** This is a finding, not a check. Report each country's 2017/18 baseline log loss against its 2016/17 home, draw, and away base rate. Nothing is refitted, tuned, or rerun because of it.
- A country that does not beat its base rate is labelled **weak baseline** in Q2 and Q3.
- If three or more countries are weak, Q2 and Q3 are **inconclusive**, because residuals from an uninformative baseline say little.
- Q1 does not depend on the baseline.

### Questions and measures

Every interval is a 90% percentile interval from 10,000 bootstrap draws with seed `20261216`.

**Q1. Do the flags track rotation?**
- Unit: side appearances with a defined `C`, about 3,064.
- For UEFA clubs and other clubs separately, report the mean `ΔC` when `F_past = 1` minus when `F_past = 0`, with an interval from resampling clubs.
- Repeat with `F_next`. Report results by country, and report the Q1 negative control.
- **Pass:** among UEFA clubs, the `F_past` difference is at most −0.045 (about half of one six-match regular starter), its interval excludes zero, and the negative control is clean.
- **Inconclusive:** the real result meets the pass size and interval, but the control is positive or not informative.

**Q2. Does rotation relate to forecast error?** The two sides of a match share one result, so the model uses one row per match, from the home side's view.
- Unit: matches where at least one side has a defined `ΔC`.
- **Regression:** `residual_home = a + b × (ΔC_home − ΔC_away) + missing-side indicators`, where a side without a defined `ΔC` enters as 0 with its indicator.
- **Interval:** from resampling ISO weeks.
- Report `b`, and `b × 0.091` for one starter.
- Also report, on the same rows and with week resampling, `g` from `residual_home = a + g × (F_past_home − F_past_away)`. No lineups are needed for `g`.
- **Pass:** `b` is positive and its interval excludes zero.

**Q3. Does a flag term fitted on earlier matches lower forecast loss?** Lineups play no part in Q3.
- **Variants.** Every variant uses the same matches, the same daily Elo state, and the same frozen calibration. They differ only in the flag term:
  - **M0:** the baseline, using `d`.
  - **M1 (primary):** `d − δ × (F_home − F_away)`, with `δ` bounded to −150 to +150 Elo.
  - **M2:** `λ × (R_home − R_away) + HA` when either side is flagged, otherwise `d`, with `λ` bounded to 0.5 to 1.5. Only the strength gap is compressed; home advantage is not.
- **Fitting.** Refit `δ` and `λ` each ISO week by maximum likelihood, on 2017/18 matches dated before that Monday.
- **Scoring.** Score every match from 1 November 2017 to the season's end. Earlier matches only feed the fits.
- **Other runs, each changing one thing with everything else fixed:**
  - `F_any` in place of `F_past` (retrospective);
  - a past-only flag set when a UEFA match was played 1 to 3 days earlier, ignoring domestic fixtures for this variant;
  - the Q3 negative control;
  - leaving out each country in turn, for the Q1 and Q2 estimates.
- **Report** the paired mean log-loss difference (variant minus M0) on flagged matches and on all scored matches. Resample ISO weeks for the interval. Unflagged matches are identical by construction.
- **Pass:** for M1 with `F_past`, the upper end of the interval on flagged matches is below zero, and the Q3 negative control is clean.
- **Inconclusive:** the real result meets that bound, but the control is positive or not informative.

### Interpretation

Apply these after the implementation checks pass. **Not passed** covers results that missed the pass rule, inconclusive results, and uncertain results whose intervals span zero. Record which of these applies, with the reason.

| Q1 | Q2 | Q3 | Reading | Next action |
| --- | --- | --- | --- | --- |
| Pass | Pass | Pass | In 2017/18 Big Five league matches, past-only schedule flags track rotation, rotation relates to forecast error, and a flag term helps. | The past-only flag term enters the future module comparison as a candidate. It is still untested in cups, cross-tier, and later seasons. |
| Pass | Pass | Not passed | Flags track rotation and continuity is associated with forecast errors, without a demonstrated forecasting gain. | Record flags as a context field and a stress-test stratum. No forecasting term. The next evidence comes from lineups in the 2026/27 holdout. |
| Pass | Not passed | Any | Flags track rotation, but rotation shows no clear relation to errors in league matches. | No league context term. The cup and cross-tier question stays open and needs direct lineup evidence. |
| Not passed | Any | Pass | A flag effect without measured rotation may be fatigue or scheduling, not selection. | Do not adopt. Rest can be pre-registered as its own module for the 2026/27 comparison. |
| Not passed | Any | Not passed | Schedule flags are not a usable proxy here. | Rotation remains a documented uncertainty in placement sensitivity. Only lineup evidence can address it. |

- **A positive negative control** means club type or calendar position may explain the real pattern. The pattern is not attributed to congestion, and the next test needs a better control rather than a wider sample.
- **No rescue.** Do not extend the window, add leagues, or change features to rescue a result. Any new attempt needs a new pre-registration.
- **Retrospective flags.** If `F_next` or `F_any` passes where `F_past` does not, record that knowing future fixtures may matter. Such a feature can only be used after showing it was knowable at forecast time.
- **Limits.** Every reading is limited to 2017/18 league matches in these five leagues, with domestic cup congestion unmeasured. Nothing here transfers to cups, matches between tiers or leagues, 2026/27, or other regions without its own test.

### Footprint to report

- **Counts:** matches, side appearances with a defined `C`, UEFA clubs, flagged appearances by flag, country, and month, and the size of the control population and of `P = 1` within it.
- **Exclusions,** each with its reason.
- **Calibration and diagnostics:** the calibration and baseline diagnostic for each country.
- **Checks:** the implementation checks and the software versions used.

### Rotation feasibility inputs frozen, 14 December 2026

The five divisions contribute 1,826 warm-up matches in 2016/17 and 1,826 eligible 2017/18 matches (380 per division except Bundesliga at 306). All 2017/18 ordered club pairs, local dates, and scores agree between the [Figshare match archive](https://doi.org/10.6084/m9.figshare.7770422) and pinned [OpenFootball domestic JSON](https://github.com/openfootball/football.json/tree/3b8066e9c5825a84536185b8f11482cee3c7cb97). No matches are excluded. Use the clubs' competition and season as the roster authority. Decode literal Unicode escapes in Wyscout labels, normalize accents and club prefixes, and reconcile short names such as `RC Celta` with `Celta de Vigo`, `Bor. Mönchengladbach` with `Borussia M'gladbach`, and `Lazio Roma` with `Lazio`. Preserve the same identity across seasons. Each league has the same number of clubs entering and leaving: three each in England, Spain, France and Italy, and two in Germany.

The UEFA ledger has 332 club-date records from 258 fixtures involving 33 distinct pilot clubs. It includes 117 Champions League fixtures (eight in qualifying) and 141 Europa League fixtures. Seven clubs entered from each of England, Spain, and Germany and six each from France and Italy. From the group stage onward, the Champions League dates agree between the pinned [OpenFootball export](https://github.com/openfootball/football.json/blob/3b8066e9c5825a84536185b8f11482cee3c7cb97/2017-18/uefa.cl.json) and RSSSF for all 109 matches involving pilot clubs. Organizer checks include the [Champions League play-off dates](https://www.uefa.com/uefachampionsleague/news/023c-0e976472f2d0-4d86ff8892ac-1000--uefa-champions-league-play-off-draw), [Europa League entrant lists](https://www.uefa.com/uefaeuropaleague/news/023c-0e974128b01c-bbfaf37af3b8-1000--who-is-in-this-season-s-uefa-europa-league), and the [Europa League final](https://www.uefa.com/uefaeuropaleague/history/seasons/2018/). The Europa League dates were not each checked against UEFA. The ledger includes no cup outcomes and no match outside the two UEFA competitions.

| Frozen input | SHA-256 |
| --- | --- |
| Figshare match ZIP | `c8f92bb7533e5c127e043cee764c991b5c25b4f5e70a65be931baae0b1765ce9` |
| RSSSF source HTML | `4acebbe1b70092308ee2801b31f4a99581c8ab0675f3687da2532c58a69d730e` |
| OpenFootball Champions League JSON | `e3fe437248d84c71a4b7ff4e09d4e9d41821cc5c26df7f9c8242474970164771` |
| Local warm-up results | `9d5657c9f822e5920d93abbdeb3725e6d008a229d35c9580ebb77aef21c0959f` |
| Local 2017/18 league results and XIs | `93ac33b4639b53bdbdf36560fb78904bf22a20c9e7f7e95fb3f2eb941b870262` |
| Local UEFA club-date ledger | `62b5ec81ee025e4bb7d172f0a0956a5bf92a2e9786820722e340ed2c1959c597` |

### Rotation feasibility results, 14 December 2026

**No rotation adjustment advances.** Starting selections were less familiar after short breaks, but the change missed the pre-registered size threshold among UEFA clubs. Starting-XI continuity did not explain Elo's forecast errors, and the primary rest adjustment did not demonstrate a forecast gain. The secondary compression term improved domestic forecasts in this sample; its gain did not survive restricting the flag to recent UEFA matches. It remains a result to investigate with independent data. The test does not measure injury, suspensions, substitute minutes, or the effect of choosing a different XI.

#### Selection continuity and forecast errors

Q1 uses 3,064 club appearances with six complete prior league XIs. Of 1,028 UEFA-club appearances, 267 were flagged. Recent starters' share was **3.44 percentage points lower** on flagged appearances (90% interval −4.77 to −2.23), short of the 4.5-point threshold. Among other clubs, 180 of 2,036 were flagged; the difference was −2.83 points (−3.95 to −1.64). The retrospective next-UEFA flag yielded +0.52 points (−1.34 to +2.46) across 59 flagged UEFA-club appearances. The negative control was informative: 73 of 714 eligible observations flagged, −1.21 points (−2.97 to +0.59). Leaving countries out one at a time changed the primary UEFA-club point estimate to between −3.92 and −3.18 points.

| League | Past flag: UEFA clubs, flagged / eligible | Continuity difference, percentage points (90% interval) | Past flag: other clubs, flagged / eligible | Continuity difference, percentage points (90% interval) |
| --- | ---: | ---: | ---: | ---: |
| Premier League | 65/224 | −4.31 (−8.43 to −1.11) | 62/416 | −3.38 (−5.66 to −1.27) |
| La Liga | 62/224 | −4.03 (−7.40 to −1.20) | 35/416 | −2.83 (−4.82 to −0.60) |
| Bundesliga | 39/196 | −1.02 (−3.22 to +1.62) | 13/308 | +0.99 (−2.94 to +4.51) |
| Ligue 1 | 57/192 | −3.52 (−4.99 to −2.34) | 35/448 | −2.65 (−4.76 to −0.36) |
| Serie A | 44/192 | −3.77 (−6.64 to −1.45) | 35/448 | −3.77 (−6.58 to −0.73) |

Q2 used 1,533 matches. A one-regular-starter increase in relative continuity corresponded to **−0.11 percentage points** in observed minus expected points share (−1.53 to +1.27), about zero at this precision. The raw coefficient was −0.0116 (−0.1685 to +0.1395); the interval still crossed zero when dropping any one country. A home side flagged for short rest relative to the away side underperformed by an estimated 6.29 percentage points in points share (−9.54 to −2.97) on the same rows. This association does not show whether rest, selection, scheduling, or another difference drove the result.

#### Forward-only forecast comparison

Q3 evaluated 1,318 league matches from 1 November. Differences are candidate minus Elo log loss with paired 90% week-bootstrap intervals. Negative means improvement. Unflagged forecasts were unchanged.

| Run | Flagged matches | Flagged log-loss difference (90% interval) | All matches (90% interval) |
| --- | ---: | ---: | ---: |
| Past, side-specific M1 (primary) | 298 | −0.0059 (−0.0161 to +0.0060) | −0.0013 (−0.0038 to +0.0013) |
| Past, gap compression M2 | 298 | −0.0148 (−0.0291 to −0.0020) | −0.0034 (−0.0067 to −0.0004) |
| Past or next UEFA, M1 (retrospective) | 327 | −0.0053 (−0.0124 to +0.0030) | −0.0013 (−0.0032 to +0.0007) |
| Past or next UEFA, M2 (retrospective) | 327 | −0.0128 (−0.0253 to −0.0011) | −0.0032 (−0.0066 to −0.0002) |
| Past UEFA only, M1 | 110 | +0.0074 (−0.0203 to +0.0326) | +0.0006 (−0.0016 to +0.0030) |
| Past UEFA only, M2 | 110 | +0.0076 (−0.0154 to +0.0309) | +0.0006 (−0.0011 to +0.0029) |
| Negative control, M1 | 48 | +0.0159 (+0.0079 to +0.0248) | +0.0006 (+0.0002 to +0.0011) |

The Q3 control was informative and worsened forecasts. It did not meet the pre-registered definition of a clean control, which requires the interval to contain zero, or of a positive control, which requires an apparent gain. The primary result itself missed the forecast gate. Q1, Q2 and Q3 all **did not pass**. Keep rotation as an uncertainty in placement and collect direct lineup and availability evidence on the scheduled cross-division holdout. This comparison does not select either method for production.

#### Coverage and verification

`Past`, `Next`, `Either`, `UEFA only`, and `Control flag` count club sides, including those without six preceding matches. `Control pool` is the number of UEFA-club appearances without either real flag. Countries are not weighted by club for this fixture-level diagnostic. League publication continues to require equal club weights.

| Slice | Matches | Continuity sides | UEFA clubs | Past | Next | Either | UEFA only | Control pool | Control flag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 1,826 | 3,064 | 33 | 546 | 80 | 607 | 185 | 835 | 85 |
| England | 380 | 640 | 7 | 133 | 28 | 157 | 31 | 171 | 10 |
| Spain | 380 | 640 | 7 | 125 | 22 | 142 | 45 | 171 | 15 |
| Germany | 306 | 504 | 7 | 79 | 13 | 90 | 35 | 171 | 15 |
| France | 380 | 640 | 6 | 102 | 3 | 103 | 45 | 160 | 24 |
| Italy | 380 | 640 | 6 | 107 | 14 | 115 | 29 | 162 | 21 |
| Aug 2017 | 128 | 0 | 33 | 14 | 5 | 16 | 14 | 69 | 5 |
| Sep 2017 | 201 | 71 | 33 | 90 | 16 | 102 | 24 | 62 | 11 |
| Oct 2017 | 179 | 357 | 33 | 53 | 17 | 68 | 31 | 74 | 15 |
| Nov 2017 | 167 | 334 | 33 | 60 | 8 | 68 | 35 | 57 | 1 |
| Dec 2017 | 234 | 468 | 33 | 107 | 7 | 112 | 18 | 99 | 29 |
| Jan 2018 | 180 | 360 | 33 | 46 | 0 | 46 | 0 | 107 | 0 |
| Feb 2018 | 192 | 384 | 33 | 46 | 7 | 53 | 22 | 88 | 1 |
| Mar 2018 | 170 | 340 | 33 | 38 | 10 | 47 | 17 | 85 | 11 |
| Apr 2018 | 239 | 478 | 33 | 75 | 10 | 78 | 20 | 113 | 8 |
| May 2018 | 136 | 272 | 33 | 17 | 0 | 17 | 4 | 81 | 4 |

| League | Matches in calibration fit | Ordered logit β, t | Elo log loss | Base-rate loss |
| --- | ---: | ---: | ---: | ---: |
| Premier League | 192 | 4.259, 0.576 | 0.9973 | 1.0710 |
| La Liga | 221 | 4.279, 0.560 | 1.0196 | 1.0530 |
| Bundesliga | 162 | 3.060, 0.522 | 1.0290 | 1.0704 |
| Ligue 1 | 192 | 4.037, 0.617 | 0.9936 | 1.0684 |
| Serie A | 202 | 3.573, 0.538 | 0.9322 | 1.0686 |

All country baselines beat the 2016/17 base rates. No matches were excluded from the input pairings; 588 club sides without a six-match lineup history were ineligible for Q1. Daily Elo updates conserved points. Replacing all outcomes from 10 February 2018 onward left every forecast for that date unchanged, including the weekly variants. Fits used NumPy 2.5.5 and SciPy 1.18.1. The local result file SHA-256 is `21a586b9cb67942cae14edae0c82fee697b4b0d8966053c71a77b296666e786d`.

## Post-hoc review, 22 December 2026

**This section was written after the results were known.** It was not pre-registered. The frozen rules, results, and verdict 4 of the [league-effects comparison](#league-effects-comparison-results-14-december-2026) stand as recorded. The review asks whether that test could answer the project's question, and what to do next. It uses the same frozen inputs and fitting code, and publishes no league positions.

**Conclusion.** The comparison tested forecasts, and its margins were too tight for its sample. For placing leagues, its more useful result is the starting test: plain Elo failed it in all nine divisions and the league-effect model passed in all nine. The league-effect model becomes the lead research candidate under the [corrected plan](PLAN.md#path-correction-22-december-2026). This is a design decision, not a new experimental result.

### Could the margins have been met?

These figures assume that the two models are truly equal, that matches are independent, and that the spread of loss differences matches the one observed.

| Set | Matches used | Margin | Chance of passing at that size | Matches for a 50% chance | Matches for an 80% chance |
| --- | ---: | ---: | ---: | ---: | ---: |
| U: UEFA | 161 | 0.01 | 10% | about 2,900 | about 6,700 |
| C: domestic cups | 40 | 0.03 | 11% | about 600 | about 1,400 |

The pilot top flights produced 153 and 161 such UEFA matches in the two audited seasons. Even 1,500 matches, roughly ten seasons at that rate, would support a margin of about 0.021 at an 80% chance of passing. Missing the U margin therefore says little about which model is better.

### How wide are the ranges?

The stored model reports only its best estimate. The review approximated its uncertainty from the curvature of the fit at that estimate. Units are Elo-equivalent points, for the difference between two divisions' whole-roster averages.

| Inputs | Median 90% half-width for a pair | Smallest to largest | Pairs separated at 90%, of 36 |
| --- | ---: | ---: | ---: |
| Primary inputs, 1 July 2025 | 129 | 67 to 150 | 12 |
| Plus 2025/26 matches between divisions, 1 July 2026 | 91 | 51 to 110 | 18 |
| Plus clubs outside the nine divisions | 74 | 51 to 96 | 19 |

More links shorten the ranges substantially, yet about half the pairs still cannot be separated. The ranges treat the model's fixed penalties as known, so the true uncertainty is probably larger.

### Were the bridge-removal shifts a failure?

Removing data should move an estimate. The review compared each shift with the typical shift expected from losing that much evidence, approximated from the change in uncertainty. The Eredivisie moved by -106 against a typical 81. Across the 82 division and removal combinations with a typical shift above 5 points, none exceeded twice its typical size. The movements show that few matches connect these leagues. They do not show that the model is broken. Elo's small movements reflect how little it learns from those links.

### Are any leagues misplaced?

The review scored the 161 UEFA matches from forecasts fixed on 1 July 2025, so these figures differ slightly from the weekly forecasts above. The residual is observed minus expected points share.

| League | Matches | Residual | Standard deviations, match luck only | Standard deviations, including strength uncertainty |
| --- | ---: | ---: | ---: | ---: |
| Bundesliga | 51 | +0.151 | +2.6 | +1.7 |
| Eredivisie | 26 | -0.193 | -2.4 | -1.7 |
| La Liga | 56 | -0.019 | -0.3 | -0.2 |
| Ligue 1 | 48 | -0.074 | -1.2 | -0.8 |
| Premier League | 70 | +0.017 | +0.4 | +0.2 |
| Primeira Liga | 34 | +0.175 | +2.5 | +1.7 |
| Serie A | 37 | -0.142 | -2.1 | -1.6 |

Four leagues look misplaced if the point estimates are taken as exact, and none does once their uncertainty is counted. Each match counts for two leagues, so the rows are not independent. This is the strongest argument in the project's own data for publishing ranges, and one season is not enough to correct individual leagues.

### What carries forward

- Use the league-effect model as the lead and keep plain Elo as a forecasting benchmark.
- Use more seasons and outside opponents before adding context factors.
- Replace the forecast margins with the [release checks](METHODOLOGY.md#release-checks).
- Treat 2024/25 and 2025/26 as development data. The 2026/27 season remains the untouched confirmation.

**Reproduction.** The review scripts stay local with the frozen inputs. SHA-256: `diag.py` `6b83b313e113e6d3b3c569582d1cc23bc1c2d4e2c928fb38da6662e058a94155`, `bias.py` `84ab8eb4cbb6d09eae7842892f8099bb286f6eb0acd344f2b2b6e8ed663ffcdb`, `bridge.py` `8755ac548363757e1efa57c94f17653639123ee22fa55fe6785c6d270d9f3e1c`.

### Follow-up before preregistration

Prospective confirmation now begins at a [future cutoff](METHODOLOGY.md#release-checks). Matches that have already happened cannot contribute to it, even if they have not been scored in this experiment.

An exploratory prototype completed 240 simulations using synthetic outcomes. Across 96 simulations drawn from its priors, nominal 90% intervals for pairwise differences in roster-average ratings covered 87.3% of true gaps. Across 48 simulations with club-specific changes in European performance, coverage was 81.1%. These are exploratory estimates from the earlier prototype. Its promotion rule carries a club's deviation from its former division average into the new division. The revised model requires a fresh simulation check with an explicit transition for promoted and relegated clubs.

## European model preregistration

**Status (26 December 2026):** the registered simulations S0, S2 and S3 [passed](#known-answer-checks) on 25 December. Two clubs were then found split across seasons, so all three were repeated on the corrected network and [passed again](#identity-amendment-26-december-2026). The model was then fitted to real results and [failed a release check](#result-the-release-check-failed-26-december-2026). The rest of this section records the plan as it stood before those fits. An exploratory 30-world run on the older fixture network informed this specification. With a destination-relative transition and a UEFA term for clubs inside and outside the panel, mean coverage of league figures was 90.4% (standard error 1.7 percentage points), versus 83.8% in the earlier pilot with UEFA effects for panel clubs alone. The newer pilot also widened the UEFA prior and used different simulated worlds, so it does not isolate a single change. Segunda covered 24 of 30 times. Neither pilot counts toward the gates below.

### Model and comparison

Use the [five-season freeze](EXPERIMENT-INPUTS.md#expanded-european-development-freeze-22-december-2026), including matches between outside clubs and excluding qualifying in the primary fit (19,381 fixtures after the [input amendment](#s0-input-amendment-25-december-2026); 19,370 before it). Score every response at 90 minutes as a home win, draw, or away win, with equal weight per match. The likelihood is an ordered logit: home and away win probabilities are `logistic(η − t)` and `logistic(−η − t)`, with draw probability the remainder. Here `η` is the difference in club strengths plus home advantage. Use a country home term for domestic league and cup matches and a common home term for UEFA matches. The 2020/21 shift applies only where there is a home effect; both terms are zero at designated and relocated neutral venues. At UEFA matches only, add the difference of the two clubs' persistent European deviations.

| Part | Registered model, in logit units |
| --- | --- |
| Division strength | First year `N(0, 1.5²)`; each later year adds `N(0, σ²)` with `log σ ~ N(log 0.10, 0.6²)`. |
| Continuing club | Mean `D_new,y + ρ(s_old − D_new,y−1)`, variance `τ²(1−ρ²)`. This also applies to tracked movers and references the destination in both seasons. `log τ ~ N(log 0.5, 0.3²)`; `logit ρ ~ N(logit 0.8, 0.6²)`. |
| First season and entrants | First-season clubs have mean `D` and SD `τ`; later entrants without a panel club state in the immediately preceding season have mean `D + e` and SD `τ`, with one shared `e ~ N(0, 0.5²)`. |
| Outside clubs | One mean `N(0, 1.5²)` and `log τ_out ~ N(log 0.7, 0.4²)`. Retention over `g` seasons is `ρ^g`, innovation variance `τ_out²(1−ρ^(2g))`. Return from a season with a panel state begins a new outside spell. |
| UEFA performance | One persistent deviation `N(0, κ²)` for each club observed in UEFA matches, `log κ ~ N(log 0.30, 0.5²)`. Unseen UEFA clubs have zero mean for prospective forecasts, with uncertainty from the same prior. |
| Home and draw terms | Independent `N(0.35, 0.25²)` home terms; positive truncated `N(0.55, 0.15²)` draw thresholds by country, with a single separate threshold for UEFA and cups. The 2020/21 shift is `N(0, 0.2²)`. |

The release figure averages each 2024/25 roster over a common league-balanced pool using the UEFA home term and draw threshold. Club strengths exclude the UEFA deviations in the headline. Report a neutral-venue check, mean club strengths in Elo-equivalent points, and a sensitivity that includes the UEFA deviations. Posterior draws use the same nine rosters when removing match links. Qualification and progression are fixed by the observed schedule. A European performance shift shared by all entrants from a division can look like a change in the strength of the whole roster, even if the model forecasts UEFA matches well.

### Known-answer checks

[Simulation code](model/simulate.py) runs 300 worlds per scenario. The [registered HMC engine](#s0-hmc-amendment-25-december-2026) draws from the exact joint posterior and retains 2,000 posterior draws per world; S0 randomized ranks use 999 draws. Seed root `2026122601` is independent of the earlier runs. The `--smoke` mode uses a different stream and cannot clear a gate. Run S0 first. The earlier exploratory code, outcomes and rankings are not fit inputs.

| Scenario | Truth | Central 90% league-figure gate |
| --- | --- | --- |
| S0 | All parameters and latent states drawn from their priors. | Every division covers 85% to 95%. |
| S2 | Hyperparameters at their prior medians, initial division levels drawn with SD 0.5, and club spread multiplied by a division-specific log-normal factor with log-SD 0.25. Assign the highest first-season deviations to the clubs with most UEFA appearances in the network. No UEFA performance deviations. | Every division covers at least 85%. |
| S3 | Same selection rule and division settings as S2, with common club spread and a persistent UEFA performance deviation of SD 0.30. | Every division covers at least 85%. |

For S0, require uniform randomized ranks for each of the five hyperparameters and the joint match log likelihood (two-sided KS `p > 0.05/6` for each). Across each scenario, at most 5% of the claimed stronger-than pairs may be false. A claim requires at least 95.5% of draws in one direction. Record all fit failures as uncovered and fail above 1%. Also report pairwise headline and roster-average coverage, median Elo-equivalent interval half-width, claim counts, and standard errors clustered by world. Use the fixed run sizes. If S0 fails only the rank check, keep the same model, register a NUTS configuration and new seed before rerunning S0, and proceed to S2 and S3 only after S0 passes. Any failures of the coverage or false-claim gates require a revised registration before fitting real outcomes.

### S0 numerical amendment, registered before the independent rerun

The first S0 attempt used seed root `2026122231` and stopped after 73 of the 300 registered worlds. Four worlds (0, 17, 28, and 61) failed with `Hyperparameter fit did not converge: Desired error not necessarily achieved due to precision loss.` Four failures exceed the fixed gate of at most three in 300, so this attempt has an irrevocable fit-failure-gate breach. The other 227 worlds had no persisted result. Preserve the attempt as-is; do not resume it or reuse any of its rows. Its partial prefix does not establish coverage, false-claim, or rank results.

The error message identifies a numerical convergence symptom but does not prove its cause. Before a fresh gate run, make this solver-only correction to the outer hyperparameter mode fit:

- Keep BFGS, the same objective, zero initial state, `gtol = 0.15`, and `maxiter = 18`.
- Replace SciPy's forward finite difference with a callable centered finite difference using the fixed absolute step `h = 0.025` in each coordinate.
- Accept a fit only when its coordinates, objective, and Jacobian are finite and the Jacobian infinity norm is at most `0.5`. Do not require SciPy's `success` flag in addition to this existing numerical acceptance rule.
- Keep the model, priors, importance proposal, 100 importance nodes, 2,000 posterior draws, 999 rank draws, world count, and all S0 gates unchanged. Record the exact solver configuration in `run.json`.

Before the independent gate run, check the new gradient on synthetic development worlds only. Regenerate S0 worlds 0, 17, 28, and 61, plus control worlds 1, 2, 3, and 4, from the original seed root `2026122231`. Run only each outer mode fit. At both the zero start and its fitted mode, compare the production `h = 0.025` gradient with centered gradients at `h = 0.0125` and `h = 0.00625`. Each reference objective evaluation uses a fresh conditional fit with `start=None`, which initializes state entries to zero except draw-threshold entries at their prior means; it uses no warm start or cache. All eight mode fits must meet the finite-value and `0.5` acceptance rule. At both points, each adjacent gradient comparison must differ by at most `0.05` in infinity norm. At the fitted mode, the `h = 0.00625` gradient must also have infinity norm at most `0.5`. If any check fails, record it and settle a further amendment before starting the gate run. This is a numerical regression screen, not gate evidence.

**Development screen result, 22 December 2026.** All eight preregistered cases passed. The largest adjacent-gradient difference was `0.002326` at the zero start and `0.004667` at the fitted mode; the largest fitted-mode `h = 0.00625` gradient norm was `0.139498`. This result clears only the development screen and does not establish that any formal S0 gate passes.

The amended gate run uses the independent seed root `2026122232` and reruns all 300 S0 worlds from scratch. It does not retry selected worlds from the failed attempt. Run S2 and S3 only if this complete amended S0 run passes every registered gate. These are synthetic runs and do not use real target outcomes; earlier U and C forecast evaluations are documented separately in this file.

As a separate data-boundary guard, the S0 builder loads and verifies only the historical freeze; it does not parse the target roster or schedule. The registered target-manifest hash remains metadata only and is labelled accordingly in `run.json`. The synthetic network remains the same 19,370 main-phase historical fixtures and membership through 2024. This guard does not alter the estimand or any gate.

### S0 NUTS fallback preregistration, 24 December 2026

**Trigger.** The amended BFGS run at `.pilot-local/europe-history/registered-92ef3bd/S0/` completed all 300 worlds with zero fit errors. The reviewer independently recomputed the gates from the stored rows. All nine coverage rates were between 0.85 and 0.95, and the false-claim rate was 19/8,437 (0.2252%). Only rank uniformity failed: `outside_spread` had `p = 0.0000189112` and `log_likelihood` had `p = 0.0000001538`, both below `0.05/6`. The other four rank checks passed. This fallback therefore follows the existing rule at line 670: keep the model and gates, register NUTS and a new seed, and rerun all S0 worlds.

**Target.** Replace both the importance integration and conditional Laplace approximation with NUTS draws from the exact joint posterior of the unchanged model. The target has the five standardized hyperparameters and all 1,404 latent model states in the 19,370-fixture historical network. Keep the ordered-logit likelihood, historical fixture set, hyperpriors, state priors, truncation of positive draw thresholds, simulation truth, league figures, and S0 gates unchanged. Use a non-centered parameterization: standard-normal innovations reconstruct the state vector through the same unit lower-triangular prior equations in `Network.prior`. Represent each positive draw threshold as `t = exp(q)`, with its registered truncated-normal density and the `q` transformation Jacobian. The truncation normalizer is constant. No Laplace evidence, importance weights, BFGS mode, held-out outcome, or target roster enters this fallback.

**Registered sampler configuration.** Use NumPyro NUTS with JAX CUDA 12 and float64. Pin Python 3.13 and the direct environment dependencies in [`requirements-nuts.txt`](requirements-nuts.txt): JAX CUDA 12 0.12.2, NumPyro 0.23.0, NumPy 2.5.5, and SciPy 1.18.1. The available GTX 1650 Ti is a Turing GPU (compute capability 7.5), supported by JAX CUDA 12; the installed NVIDIA driver is 620.85.02. Use four independently initialized chains, run sequentially. Each chain has 1,500 warmup transitions and 3,000 post-warmup transitions. Adapt step size by dual averaging and a diagonal mass matrix during warmup only, with target acceptance probability 0.90 and maximum tree depth 12. Initialize each chain with independent `N(0, 0.1²)` jitter for the five standardized hyperparameters and non-threshold innovations; initialize log thresholds at `log(0.55) + N(0, 0.1²)`. Set `JAX_PLATFORM_NAME=gpu`, `JAX_ENABLE_X64=true`, `OPENBLAS_NUM_THREADS=1`, and `OMP_NUM_THREADS=1`. The runner fails rather than silently falling back to CPU.

Keep every sixth post-warmup draw within each chain, giving 2,000 draws total for league figures and interval coverage. The rank subset takes every second kept draw within each chain, giving 1,000 candidates. Drop the final candidate from chain four to retain the registered 999 draws for randomized ranks. Do not select rank draws by outcome, parameter value, or diagnostic result.

**Sampler diagnostics and failure handling.** A world is a fit failure if any chain is incomplete or nonfinite, any post-warmup transition diverges, or the post-warmup draws miss any of these diagnostics:

- Rank-normalized split `R-hat` must be below 1.01, and bulk and tail effective sample sizes must each be at least 400 for all five hyperparameters, joint match log likelihood, nine headline league figures, 36 headline pair contrasts, nine roster-mean strengths, and 36 roster-mean contrasts.
- The raw-scale effective sample size of each of the six rank quantities on the balanced 1,000-candidate rank subset must be at least 630, before dropping the final candidate. This is an MCMC diagnostic threshold, not proof that the 999 rank draws are independent.

Report tree-depth saturation and energy Bayesian fraction of missing information for every chain. They are diagnostics, not additional pass thresholds. Count every fit failure as uncovered under the existing 1% failure gate. Do not remove a failed chain, replace a world, selectively retry worlds, or tune the sampler after inspecting formal rank results. The six randomized-rank KS tests, coverage bounds, false-claim rule, and all other S0 gates remain unchanged.

In `summary.json`, the `nuts_diagnostics` rollup is explicitly for successful worlds only; `failed_worlds` retains diagnostics available from failed fits. A diagnostic absent from a failed-world record was not available, not zero.

**Synthetic development screen, before the gate run.** First test the exact prior transform, the actual NumPyro model log density, and its automatic gradient against the existing sparse prior and centered finite differences on small synthetic networks. Then run the full registered NUTS configuration on eight fixed full-network S0 synthetic worlds, IDs 0 through 7, using development seed root `2026122234`. Check all chain diagnostics, the rank-subset ESS bound, and per-world runtime. These are development checks only and cannot clear an S0 gate. If any development check fails, make and review another amendment before the formal run.

**Implementation amendment, before rerunning development.** The first development invocation exceeded the 600-second shell limit before completing or writing any world rows. Preserve its metadata and empty output at `.pilot-local/europe-history/registered-nuts-20261224/development/`; do not resume or overwrite that attempt. The state transform now solves the same lower-triangular prior equations by six topological dependency levels, evaluating independent rows in parallel within each level. This changes only evaluation order, not the target, prior, seed streams, sampler settings, diagnostics, or gates. The serial and level-parallel transforms match the sparse-triangular prior solve across all 1,404 full-network states. A Strobe full-network gradient comparison (experiment `exp_f865fc`) measured the warmed target value-and-gradient at 26.2 ms before and 1.04 ms after; this is a runtime measurement only and cannot clear any model gate. Rerun all eight development worlds from the registered seed into a separate output directory.

**First development ESS amendment and result.** The level-parallel screen at `.pilot-local/europe-history/registered-nuts-20261224/development-level-parallel/` completed, but seven worlds failed only the registered rank-subset ESS bound. Their minimum rank ESS values ranged from 799.7 to 861.8, below 900; the eighth world reached 918.7. All eight had zero divergences and zero tree-depth hits, and the R-hat, bulk ESS, and tail ESS gates passed. The reviewed follow-up raised post-warmup transitions from 2,000 to 3,000 per chain and retained every sixth draw instead of every fourth. This kept 2,000 posterior draws for league figures and 1,000 rank candidates, while widening rank-candidate spacing from every eight to every twelve NUTS transitions. The second screen at `.pilot-local/europe-history/registered-nuts-20261224/development-rank-ess/` again had seven worlds fail only rank-subset ESS, with minima from 811.0 to 895.0; the eighth reached 963.3. All other sampler diagnostics passed in all eight worlds. Preserve both attempts. The 12-transition spacing did not reliably improve ESS, so no formal run is authorized.

**Independent ESS reference check, before more sampler changes.** The raw-scale ESS rule passes a balanced `4 × 250 × 6` array to NumPyro. A minimum over six noisy ESS estimates can fail even when all draws are independent. Before another NUTS screen, use [`model/rank_ess_reference.py`](model/rank_ess_reference.py) to run 100,000 independent reference arrays. Each has four chains, 250 draws per chain, and six independent standard-normal quantities. Use NumPyro 0.23.0 `effective_sample_size`, float64 JAX on CPU, and seed `2026122403`. A reference array fails if any ESS is nonfinite or below the threshold. Report the failure count at the registered threshold 900 and its one-sided 95% exact Clopper-Pearson upper bound.

Calibrate the diagnostic threshold without changing the 999-rank procedure: choose the largest integer threshold from 400 through 900 whose one-sided 95% upper bound on the independent-array failure rate is at most 0.005. If no threshold in that range qualifies, stop for methodological review. If the selected threshold is 900, retain it and preregister a new eight-world screen with 6,000 post-warmup transitions per chain and every twelfth draw retained. That preserves 2,000 posterior figure draws and 1,000 rank candidates, now spaced every 24 transitions. If the selected threshold is below 900, preregister that exact threshold and rerun the eight worlds under the current 3,000-transition, every-sixth-draw configuration. In either branch, preserve all other gates and seeds, retain 999 randomized ranks, write and review the amendment before running NUTS, and keep formal S0 blocked until the development screen passes. The reference check is diagnostic calibration only, not a model fit or gate result.

Run and preserve the independent reference check with the pinned environment:

```sh
JAX_PLATFORM_NAME=cpu JAX_ENABLE_X64=true OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run --with-requirements requirements-nuts.txt --python 3.13 \
  python -m model.rank_ess_reference \
  --output .pilot-local/europe-history/registered-nuts-20261224/rank-ess-reference.json
```

**Reference result and calibrated ESS amendment.** The saved no-fit result reports 67,770 failures among 100,000 independent arrays at threshold 900, with a one-sided 95% upper bound of 0.680132. The preregistered rule selected threshold 630: 457 failures and an upper bound of 0.004937, below the 0.005 risk budget. Apply 630 to the rank-subset ESS fit-failure check. Keep the 999-rank protocol, the current 3,000 post-warmup transitions per chain, every-sixth-draw retention, target, warmup, seeds, and every other diagnostic or model gate unchanged. This calibrates only finite-sample variability of the raw ESS estimator under the registered independent-normal reference; it is not evidence that NUTS chains are independent. Rerun all eight fixed development worlds from scratch in `.pilot-local/europe-history/registered-nuts-20261224/development-calibrated-ess/`. Do not start formal S0 unless this screen passes and the same reviewer approves it.

The 0.005 reference-array risk budget is not a 0.005 risk for the complete 300-world gate. If independent world failures occurred at the saved one-sided upper bound of 0.004936698, the exact binomial probability of more than three failures would be about 0.06282. This is an illustrative run-level risk calculation, not an estimate of NUTS failure probability, and it does not change the registered per-world threshold or formal gate.

**Calibrated development result.** All eight fixed worlds completed with zero fit failures. The minimum rank-subset ESS was 756.070, above the calibrated 630 cutoff; maximum split R-hat was 1.002674, minimum bulk ESS 2,033.084, and minimum tail ESS 4,105.392. There were zero divergences and zero maximum-tree-depth hits. The minimum of the six development rank KS p-values was 0.071824, above `0.05/6`. The saved rows and KS values were independently recomputed and matched the summary. This is a development-only sampler check, not evidence for the formal 300-world coverage or rank gates. Its coverage summaries at eight worlds do not clear any formal gate. GPT-6.2 Sol high independently checked `run.json`, all eight rows, and `summary.json`, and authorized formal S0 on 24 December 2026; the review ran no fit.

Command used for the completed calibrated development screen:

```sh
JAX_PLATFORM_NAME=gpu JAX_ENABLE_X64=true OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run --with-requirements requirements-nuts.txt --python 3.13 \
  python -m model.simulate S0 .pilot-local/europe-history/registered-nuts-20261224/development-calibrated-ess --development
```

Historical command for the completed 3,000-transition, every-sixth-draw development screen:

```sh
JAX_PLATFORM_NAME=gpu JAX_ENABLE_X64=true OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run --with-requirements requirements-nuts.txt --python 3.13 \
  python -m model.simulate S0 .pilot-local/europe-history/registered-nuts-20261224/development-rank-ess --development
```

**Formal rerun.** Reserve seed root `2026122233`, distinct from the original `2026122231`, amended BFGS `2026122232`, and development `2026122234` roots. For each world use `SeedSequence([seed_root, scenario_id, world_id, int(smoke)]).spawn(3)` for truth, fit, and randomized-rank streams. Spawn four chain streams in order from the fit stream. Each chain stream spawns separate initialization and NUTS-key streams; initialize with `default_rng` on the first and convert one `uint32` from `generate_state` to `jax.random.PRNGKey` for the second. Record the source commit, whether the working tree is clean, Python version, worker count, and `spawn` process start method in `run.json`. Rerun all 300 S0 worlds from scratch. Preserve prior attempts. S2 and S3 remain blocked unless this complete run passes every S0 gate. These synthetic runs do not use real target outcomes; earlier U and C forecast evaluations are documented separately in this file.

**Infrastructure interruption, 24 December 2026.** The server daemon stopped the formal S0 process after worlds 0 through 6 were saved in `.pilot-local/europe-history/registered-nuts-20261224/S0/`. The seven rows contain no fit errors, but `summary.json` was not produced and no formal gate was evaluated. The process started from commit `f058f51` with a clean working tree. Preserve this partial attempt as-is; it cannot clear a gate or supply rows to a later run. S2 and S3 remain blocked.

**Restart amendment, before another formal fit.** Preserve the interrupted directory above and start all 300 worlds from scratch with the same registered seed root `2026122233` in `.pilot-local/europe-history/registered-nuts-20261224/S0-restart-01/`. Recompute worlds 0 through 299; do not import, reuse, or selectively retry any of the seven saved rows. This is an infrastructure restart, not a sampler or model failure, and it changes no target, seed, sampler setting, or gate. The two attempts remain separate because the observed GPU NUTS diagnostics need not reproduce bit for bit. The same reviewer must approve this operational amendment before the restart.

Repeated development runs with the same seed and sampler settings produced different NUTS diagnostics. JAX random functions are deterministic for a given key, but the full GPU NUTS outputs differed; the source of the observed differences has not been isolated. Preserve each attempt separately and do not combine rows across attempts.

### S0 HMC amendment, 25 December 2026

**Reason.** The restarted NUTS run saved nine worlds at a mean of 1,222 seconds each, which projects to about 102 hours for S0 alone. It was interrupted, and is not being continued because of that cost. No formal gate was evaluated, and only its timing informed this amendment. Preserve `.pilot-local/europe-history/registered-nuts-20261224/S0/` and `S0-restart-01/` as they are. Neither may supply rows to another run. This amendment replaces the NUTS configuration and its restart rule. The model, priors, likelihood, simulation truth, league figures, 999 randomized ranks, and every S0, S2 and S3 gate stay unchanged. One sampler diagnostic changes: the rank-subset ESS cutoff, explained below. The R-hat, bulk ESS and tail ESS limits do not.

**Target check.** An independent rebuild of the registered model table matched every prior term and all 19,370 match likelihoods in the code. The sampler draws from the same joint density as the NUTS fallback.

**Coordinates.** Before sampling a world, fit a fixed, invertible map from its outcomes. Take the hyperparameter mode from the existing BFGS fit and scale the five axes by the curvature there. Compute the conditional Laplace mean and covariance of the innovations at the mode and at 1.2 units either side along each axis. The map shifts and rescales the innovations smoothly with the hyperparameters, and tapers its curved terms beyond about 2 units. Its log-determinant is included in the density, so an imperfect map affects speed and not the target. The earlier fallback excluded the BFGS mode and Laplace fits from the calculation. They are used here only to choose coordinates, never as posterior draws or weights.

**Sampler.** Use HMC with four chains started from `N(0, 1)` in the new coordinates, 200 warmup and 2,000 retained transitions per chain. Adapt only the step size, with target acceptance 0.85 and an identity mass matrix. Draw each trajectory length from `U(0.6, 1.4) × 2.4`. The four chains share the lengths, which are drawn without reference to any chain. Cap every transition at 256 leapfrog steps so that a badly adapted chain cannot stall the run. The cap applies in warmup; a fit is a failure if the longest possible trajectory, 3.36, could reach it at the adapted step size. NUTS was dropped for cost: in these coordinates it reached 511 steps on development world 1, while a run capped at 15 steps gave similar effective sample sizes. That is consistent with the known problem of NUTS missing its stopping point when all directions have nearly equal scale, but the cause was not isolated.

Keep every fourth draw, giving 2,000 for the figures. Every second kept draw gives 1,000 rank candidates, and the last is dropped. The exact settings are recorded in `run.json`.

**Fit failures.** A failed map fit, a nonfinite chain, a reachable step cap, any divergence after warmup, or a missed R-hat or ESS bound counts as a fit failure under the existing 1% allowance. A fault reported by the JAX runtime at any stage, or a worker that dies, stops the run without recording that world. The error and the number of saved worlds go to `faults.jsonl`, with the world and stage when JAX reports them. After a memory fault, resume with `--workers 1`. If the run faults three times with one worker without saving another world, stop for review. The operator enforces this rule; do not skip it or record it as a pass or a failure.

**Rank-subset ESS cutoff.** Lower it from 630 to 500 of the 1,000 candidates. The old cutoff was calibrated for one world, not for 300. These are plug-in estimates from 20,000 simulated worlds of six independent Gaussian AR(1) quantities, not estimates for the real chains. With no autocorrelation, 0.48% fell below 630, which gives a 5.8% chance of more than three failures in 300 from estimator noise alone. A lag-1 correlation of 0.02 raises that to 29%, and 0.05 raises it to 93%. At 500 the estimate is below 0.01% in all three cases, while a lag-1 correlation of 0.1 gives 3.6%. The development screen below had minima from 690 to 917, so it would pass either cutoff. This was decided after seeing the development rows and before any formal run under this amendment. The cutoff applies to raw values and does not bound the effective sample size of the ranks themselves.

**Pause and resume.** Worlds have independent seeds, and each row is written to disk when it finishes. `--resume` continues at the first missing world. It keeps every saved row, including failures, and discards only a final line cut off during writing. Rows are saved in world order, so a world that finished while an earlier one was still running is unsaved and will be recomputed from its own seed after an interruption. It requires a clean source tree and refuses to continue if the `model/` tree, settings, inputs, or pinned software differ from the start of the run. Each resumption is logged in `resumptions.jsonl`. A saved world is never rerun. At most two worlds run at a time, which changes scheduling and not the calculation for a world.

**Seeds.** Reserve seed root `2026122501` for formal S0, S2 and S3. Use `SeedSequence([seed_root, scenario_id, world_id, int(smoke)]).spawn(3)` for the truth, fit and rank streams. The fit stream spawns four chain streams and one trajectory-length stream; each chain stream spawns its initialization and key streams. Development keeps root `2026122234`.

**Tuning evidence.** All tuning used development worlds. With trajectory length 2.4 and 2,000 draws, three worlds gave minimum bulk ESS of at least 2,111 and maximum R-hat of 1.0053. Longer trajectories cost more without raising the minimum ESS consistently. At target acceptance 0.70 without the taper, world 1 diverged once in each of two stress runs of 16,000 and 64,000 transitions. With the taper and target 0.85 it had no divergences in 64,000, and almost no transitions had acceptance below 0.05.

**Development screen result.** All eight worlds passed in `.pilot-local/europe-history/registered-hmc-20261225/development/`, run at the 630 cutoff. There were no divergences; maximum R-hat was 1.0043, minimum bulk ESS 1,814, minimum tail ESS 2,557, and minimum rank-subset ESS 690. Rank positions were within 0.05 of the saved NUTS rows for the same worlds, and median half-widths within 3.4 points. The run was killed on purpose after two worlds and resumed at the third with no worker left behind. Worlds averaged 207 seconds with two running at once, which projects to about 8.6 hours for 300. The source tree was not yet committed and the step cap and fault handling were added afterwards, so repeat the screen from a clean commit before the formal run. This screen clears no formal gate.

**Clean repeat, 25 December 2026.** The screen was repeated from clean commit `81dba2e` in `.pilot-local/europe-history/registered-hmc-20261225/development-02/`, again killed after two worlds and resumed. All eight worlds passed at the 500 cutoff, with no divergences and the same diagnostics to the precision quoted above. Worlds averaged 210 seconds with two running at once, or about 8.8 hours for 300. An earlier start, `development-02-stopped/`, was stopped before saving a world so that the step-cap check could be corrected. GPT-6.2 Sol high reviewed the amendment and code, and approved formal S0 conditional on this repeat passing.

**Compiled CPU backend, 25 December 2026.** Before any formal world was run, the GPU calculation above was replaced by C code in `model/kernel.c`, called from Python through `model/native.py`. The laptop GPU runs float64 at 1/32 of its float32 rate, so it was the slower device. The model, priors, truth simulation, seeds, coordinates, trajectory lengths, draw counts, diagnostics and every gate are unchanged. This paragraph replaces the backend, step-size adaptation, worker layout and environment described above. The differences are:

- Sampling, conditional fits, match likelihoods and league shares run in C on the CPU. JAX remains the reference density in the tests and supplies the ESS and R-hat functions. The compiled potential agreed with it to 2e-10 and the gradient to 5e-13 on three development worlds.
- The four chains share one step size, dual-averaged over their mean acceptance, instead of adapting one each. It is fixed after warmup. `step_sizes` therefore repeats one value.
- Initial positions, momenta and acceptance draws come from NumPy generators seeded by the same chain streams, instead of JAX keys. The leapfrog rule is unchanged: take `ceil(length / step size)` steps of equal size, so that each trajectory has exactly the drawn length.
- The map's triangular factor is rounded to float32 before use. The rounded map is still fixed and exact, because the density is computed for the map that is used.
- Newton fits reuse a factorization while they converge quickly. Convergence and the evidence always use a fresh one. This only affects the choice of map.
- League shares use the identity that the two points shares in a pair sum to one. They match `summary.whole_rosters` to 1e-15.
- Each of the two workers is pinned to the three cores behind one L3 cache and uses three threads. More threads were slower. Float64 results can differ in the last digits between compilers and processors, so `run.json` records the compiler, flags, glibc, processor, and the hashes of the C source and compiled library, and `--resume` requires them to match. S2 and S3 require the same kernel hash.
- An out-of-memory error, or fewer OpenMP threads than registered, stops the run instead of counting as a fit failure. A nonfinite true value or rank likelihood fails its world.

**Compiled screen, 25 December 2026.** A first compiled screen, `development-c/` from commit `b4d5516`, passed and matched the uninterrupted `native-trial/` in every value except timing. GPT-6.2 Sol high then blocked that commit: a short OpenMP team could silently drop work, the step count was rounded down instead of up, and nonfinite true values were not rejected. None of these occurred in the screens. All were fixed in `1763c99`.

The eight-world screen was repeated from clean commit `1763c99` in `.pilot-local/europe-history/registered-hmc-20261225/development-d/`, killed on purpose and resumed at the fifth world. All eight worlds passed with no divergences. Maximum R-hat was 1.0050, minimum bulk ESS 1,825, minimum tail ESS 2,695 and minimum rank-subset ESS 798. Rank positions were within 0.056 of the GPU rows, and median half-widths within 3.2 points. Worlds averaged 23.9 seconds with two running at once, or about 60 minutes for 300. This screen clears no formal gate. Sol then approved formal S0 from the `1763c99` model tree.

**Formal S0 result, 25 December 2026.** The registered run completed all 300 worlds from clean commit `8f2b283` with seed `2026122501`, two workers and no fit failures. Its gate summary is recorded verbatim:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.91,
    "Championship": 0.91,
    "Eredivisie": 0.9066666666666666,
    "La Liga": 0.92,
    "Ligue 1": 0.8933333333333333,
    "Premier League": 0.92,
    "Primeira Liga": 0.9033333333333333,
    "Segunda": 0.92,
    "Serie A": 0.91
  },
  "mean_coverage": 0.9103703703703704,
  "world_clustered_se": 0.005611469728973715,
  "claims": 8531,
  "false_claim_rate": 0.004337123432188489,
  "pair_coverage": 0.9030555555555556,
  "elo_pair_coverage": 0.9003703703703703,
  "median_elo_pair_half_width": 97.78743445217084,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0063933728404117,
    "min_bulk_ess": 1163.1553215692334,
    "min_tail_ess": 985.2564515648455,
    "min_rank_subset_ess": 622.0483681141191,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.375,
    "minimum_energy_bfmi": 0.8197511294480326,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "rank_p_values": {
    "club_spread": 0.40528591103697476,
    "retention": 0.787730251342382,
    "division_drift": 0.21470957085958375,
    "outside_spread": 0.36957332107542096,
    "europe_spread": 0.8307610619986634,
    "log_likelihood": 0.9841193918163886
  },
  "passed": true
}
```

### S0 input amendment, 25 December 2026

**Reason.** After S0 passed, a source recheck found errors in its 19,370 fixtures. Two should not have been there: Alcorcón versus Zaragoza, where an award replaced the played score, and Bochum versus Mönchengladbach, which was abandoned. A third, Granada versus Athletic Club, was finished the next day. It broke the single-sitting rule used until then, while 13 other matches had been left out under the same rule. S0 is repeated on the corrected network so that the simulations and the later real-data fit share one set of matches. This amendment was written after seeing the first S0 result, which passed; that result did not prompt the change.

**Eligibility rule.** A match counts once, on the day it finished, if regulation time was played to the end, even across two dates. Awards, scores replaced by an award, unplayed matches and matches that never finished stay out. A full replay counts with its own date and score. This replaces the single-sitting rule for the five-season model and its 2025/26 targets. A split match is still 90 minutes between the same clubs, and dropping it discards a real result. The finished [two-season comparison](#league-effects-versus-elo-pre-registration-14-december-2026) keeps its original rule.

**What changes.** The loader reads `development-v3` and, for target metadata, `development-targets-2025-v4`. Two matches leave the network and 13 split matches enter it, giving 19,381 fixtures. The [correction record](EXPERIMENT-INPUTS.md#input-corrections-25-december-2026) names them. One other fixture moves by a day, which the model does not use because it works by season. Rosters, divisions and the 1,404 latent states are the same. Formal S0, S2 and S3 use the new seed root `2026122502`, so no simulated world repeats one already seen.

**What does not change.** The model, priors, likelihood, sampler, compiled kernel, diagnostics, world count, 999 randomized ranks, and every S0, S2 and S3 gate. Because no numerical code changes, the eight-world development screen is not repeated.

**Earlier draft.** Commit `97d459c` registered a 19,367-fixture network under the single-sitting rule. Review stopped it before any run because Santa Clara versus Benfica (2020/21), another split match, was still included. No world was simulated on that network.

**Rules.** Run all 300 worlds once, from a clean commit, in `.pilot-local/europe-history/registered-hmc-20261225-network-v3/S0/`. Resume only after an infrastructure stop. The new run alone decides whether S2 and S3 may start. If it fails a gate, the earlier pass cannot stand in for it, and a revised registration is needed. Keep the first run in `registered-hmc-20261225/S0/` and report both results. No row from it may be reused. The same reviewer must approve this amendment and the code before the run.

**Formal S0 result on the corrected network, 25 December 2026.** GPT-6.2 Sol high approved commit `87ae5c8` with no blocking findings. The run then completed all 300 worlds from that clean commit with seed `2026122502`, two workers, no resume and no fit failures, in 68 minutes. Every S0 gate passed, and a separate recomputation from the 300 saved rows gave the same values. The smallest rank-subset ESS was 500.5, just above the registered minimum of 500. Its gate summary is recorded verbatim:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.9066666666666666,
    "Championship": 0.9166666666666666,
    "Eredivisie": 0.92,
    "La Liga": 0.89,
    "Ligue 1": 0.9033333333333333,
    "Premier League": 0.9133333333333333,
    "Primeira Liga": 0.91,
    "Segunda": 0.9233333333333333,
    "Serie A": 0.8866666666666667
  },
  "mean_coverage": 0.9077777777777778,
  "world_clustered_se": 0.006343047480932367,
  "claims": 8337,
  "false_claim_rate": 0.0041981528127623844,
  "pair_coverage": 0.9046296296296297,
  "elo_pair_coverage": 0.9033333333333333,
  "median_elo_pair_half_width": 96.65733920543985,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0058337949242357,
    "min_bulk_ess": 1217.8439576271064,
    "min_tail_ess": 1218.5393906646862,
    "min_rank_subset_ess": 500.51930121870504,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.405,
    "minimum_energy_bfmi": 0.7900648348440504,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "rank_p_values": {
    "club_spread": 0.48634042707431213,
    "retention": 0.9277454440227316,
    "division_drift": 0.9641804867840553,
    "outside_spread": 0.5035142949838336,
    "europe_spread": 0.5333569640997833,
    "log_likelihood": 0.22249975054530013
  },
  "passed": true
}
```

This run replaces the first S0 as the gate for S2 and S3.

**Formal S2 result, 25 December 2026.** The run completed all 300 worlds from clean commit `42c6f69`, whose `model/` tree is the one S0 used, with seed `2026122502`, two workers, no resume and no fit failures, in 61 minutes. Every S2 gate passed, and a separate recomputation from the 300 saved rows gave the same values. The lowest division coverage was 88.3% (Eredivisie) against a minimum of 85%, and 41 of 5,795 claims were false (0.71%). S2 has no upper coverage limit and no rank check. Its gate summary is recorded verbatim:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.9366666666666666,
    "Championship": 0.8933333333333333,
    "Eredivisie": 0.8833333333333333,
    "La Liga": 0.91,
    "Ligue 1": 0.9333333333333333,
    "Premier League": 0.9366666666666666,
    "Primeira Liga": 0.94,
    "Segunda": 0.92,
    "Serie A": 0.95
  },
  "mean_coverage": 0.9225925925925926,
  "world_clustered_se": 0.005618945509772434,
  "claims": 5795,
  "false_claim_rate": 0.007075064710957722,
  "pair_coverage": 0.9232407407407408,
  "elo_pair_coverage": 0.9234259259259259,
  "median_elo_pair_half_width": 78.30616882902048,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0075028782042585,
    "min_bulk_ess": 1451.4684765676639,
    "min_tail_ess": 1854.39950361862,
    "min_rank_subset_ess": 651.7699706097668,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.2125,
    "minimum_energy_bfmi": 0.8358755113360328,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "passed": true
}
```

**Formal S3 result, 25 December 2026.** The run completed all 300 worlds from clean commit `e88bbd4`, whose `model/` tree is the one S0 and S2 used, with seed `2026122502`, two workers, no resume and no fit failures, in 64 minutes. Every S3 gate passed, and a separate recomputation from the 300 saved rows gave the same values. The lowest division coverage was 89.3% (Bundesliga and Primeira Liga) against a minimum of 85%, and 63 of 5,533 claims were false (1.14%). S3 has no upper coverage limit and no rank check. Its gate summary is recorded verbatim:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.8933333333333333,
    "Championship": 0.91,
    "Eredivisie": 0.9166666666666666,
    "La Liga": 0.9,
    "Ligue 1": 0.9,
    "Premier League": 0.9033333333333333,
    "Primeira Liga": 0.8933333333333333,
    "Segunda": 0.9166666666666666,
    "Serie A": 0.9
  },
  "mean_coverage": 0.9037037037037037,
  "world_clustered_se": 0.006432857194716032,
  "claims": 5533,
  "false_claim_rate": 0.01138622808602928,
  "pair_coverage": 0.9043518518518519,
  "elo_pair_coverage": 0.9079629629629631,
  "median_elo_pair_half_width": 86.19482317318287,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0059890416323498,
    "min_bulk_ess": 1453.0168952669715,
    "min_tail_ess": 1384.9146367208207,
    "min_rank_subset_ess": 525.5363042464007,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.1115,
    "minimum_energy_bfmi": 0.8188483940564747,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "passed": true
}
```

These three runs passed on the network with two split clubs. They were repeated under the amendment below, which gives the results that count. They use invented results, so they do not show how well the model forecasts real matches or place any league. Those checks follow.

### Identity amendment, 26 December 2026

**Reason.** An independent check of the 1 July rosters found that two clubs carry two identifiers each. OpenFootball renamed RC Strasbourg to RC Strasbourg Alsace and GD Estoril to GD Estoril Praia between 2022/23 and 2023/24, and the freeze kept both forms. The earlier matches were still counted, but the model would have cut the link to them and treated each club as a new entrant in 2023/24. This breaks the [identity rule](EXPERIMENT-INPUTS.md#division-rosters-and-identities). It was found before any fit to real outcomes, and the simulation results did not prompt the change.

**What changes.** The loader reads `development-v4` and `development-targets-2025-v5`. The [correction record](EXPERIMENT-INPUTS.md#identity-correction-26-december-2026) lists the changed rows. The matches, dates, scores, divisions and target rows are the same, and so is the number of club-seasons. Both clubs now have one continuing state from their first season in the panel. Formal S0, S2 and S3 use the new seed root `2026122601`.

**What does not change.** The model, priors, likelihood, sampler, compiled kernel, diagnostics, world count, 999 randomized ranks, and every S0, S2 and S3 gate. No numerical code changes, so the eight-world development screen is not repeated.

**Rules.** Run all 300 worlds of each scenario once, from one clean commit's `model/` tree, in `.pilot-local/europe-history/registered-hmc-20261226-network-v4/`. Resume only after an infrastructure stop. S2 and S3 start only if the new S0 passes. These runs replace the 25 December runs as the known-answer check. If one fails a gate, the earlier pass cannot stand in for it, and a revised registration is needed. Keep and report both sets, and reuse no earlier row. The same reviewer must approve this amendment and the code before the run.

**Results on the corrected identities, 26 December 2026.** All three scenarios ran from commit `0fd725f` with seed `2026122601`, two workers and no resume.

S0 passed every gate with 0 failed fits out of 300. A separate recomputation from the saved rows gave the same summary:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.8933333333333333,
    "Championship": 0.8966666666666666,
    "Eredivisie": 0.9133333333333333,
    "La Liga": 0.8566666666666667,
    "Ligue 1": 0.9033333333333333,
    "Premier League": 0.8933333333333333,
    "Primeira Liga": 0.9233333333333333,
    "Segunda": 0.8733333333333333,
    "Serie A": 0.9133333333333333
  },
  "mean_coverage": 0.8962962962962963,
  "world_clustered_se": 0.006867476769406666,
  "claims": 8541,
  "false_claim_rate": 0.0018733169418100925,
  "pair_coverage": 0.895462962962963,
  "elo_pair_coverage": 0.8965740740740741,
  "median_elo_pair_half_width": 95.89559975658834,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0085326689820715,
    "min_bulk_ess": 1121.1365833106463,
    "min_tail_ess": 882.3479553103965,
    "min_rank_subset_ess": 571.5144279323213,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.3865,
    "minimum_energy_bfmi": 0.8133348170098146,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "rank_p_values": {
    "club_spread": 0.5763774265044821,
    "retention": 0.8852271592038857,
    "division_drift": 0.4517353739733839,
    "outside_spread": 0.13330705899503392,
    "europe_spread": 0.7277945401361582,
    "log_likelihood": 0.6523576023768232
  },
  "passed": true
}
```

S2 passed every gate with 1 failed fits out of 300. A separate recomputation from the saved rows gave the same summary:

```json
{
  "worlds": 300,
  "failures": 1,
  "coverage": {
    "Bundesliga": 0.9133333333333333,
    "Championship": 0.93,
    "Eredivisie": 0.9433333333333334,
    "La Liga": 0.9066666666666666,
    "Ligue 1": 0.9233333333333333,
    "Premier League": 0.9333333333333333,
    "Primeira Liga": 0.91,
    "Segunda": 0.8933333333333333,
    "Serie A": 0.9266666666666666
  },
  "mean_coverage": 0.92,
  "world_clustered_se": 0.006322944750493599,
  "claims": 5853,
  "false_claim_rate": 0.004954724073124893,
  "pair_coverage": 0.9208333333333333,
  "elo_pair_coverage": 0.9226851851851852,
  "median_elo_pair_half_width": 78.33463209228341,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 299,
    "max_rank_normalized_rhat": 1.0064282631656376,
    "min_bulk_ess": 1425.044291847721,
    "min_tail_ess": 1545.0749428520865,
    "min_rank_subset_ess": 507.1657946551392,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.057,
    "minimum_energy_bfmi": 0.8340173768231604,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "failed_worlds": [
    {
      "world": 12,
      "error": "Chain diagnostic gate failed: max_rhat=1.00376, min_bulk_ess=2314.98, min_tail_ess=3362.26, min_rank_subset_ess=451.27",
      "sampler_diagnostics": {
        "divergences": 0,
        "mean_leapfrog_steps": 10.4215,
        "step_sizes": [
          0.24067242447228168,
          0.24067242447228168,
          0.24067242447228168,
          0.24067242447228168
        ],
        "energy_bfmi": [
          0.9485431575341022,
          0.9138245126875104,
          0.9610092283089385,
          0.9746575223111127
        ],
        "mean_accept_prob": 0.8601788703083837,
        "max_rank_normalized_rhat": 1.0037621328933275,
        "min_bulk_ess": 2314.977317226609,
        "min_tail_ess": 3362.2620304575034,
        "rank_subset_ess": [
          1031.9830235228035,
          1063.069286019669,
          842.4885229582578,
          991.0339250514455,
          451.27020156331855,
          816.7344876340568
        ]
      }
    }
  ],
  "passed": true
}
```

S3 passed every gate with 0 failed fits out of 300. A separate recomputation from the saved rows gave the same summary:

```json
{
  "worlds": 300,
  "failures": 0,
  "coverage": {
    "Bundesliga": 0.89,
    "Championship": 0.9133333333333333,
    "Eredivisie": 0.89,
    "La Liga": 0.91,
    "Ligue 1": 0.89,
    "Premier League": 0.8966666666666666,
    "Primeira Liga": 0.92,
    "Segunda": 0.91,
    "Serie A": 0.91
  },
  "mean_coverage": 0.9033333333333333,
  "world_clustered_se": 0.006095184362837017,
  "claims": 5389,
  "false_claim_rate": 0.009834848766004824,
  "pair_coverage": 0.9021296296296297,
  "elo_pair_coverage": 0.9018518518518518,
  "median_elo_pair_half_width": 86.27797073328304,
  "sampler_diagnostics": {
    "scope": "successful_worlds_only",
    "worlds": 300,
    "max_rank_normalized_rhat": 1.0057504141622597,
    "min_bulk_ess": 1602.309700221769,
    "min_tail_ess": 1632.7680408825427,
    "min_rank_subset_ess": 534.0713908833392,
    "divergences": 0,
    "max_mean_leapfrog_steps": 11.198,
    "minimum_energy_bfmi": 0.814730039836838,
    "backends": [
      "cpu"
    ],
    "devices": [
      "AMD Ryzen 5 4600H with Radeon Graphics"
    ]
  },
  "passed": true
}
```

The data are invented, so these results say nothing about the real leagues.

### Checks before publication

- **Starting influence:** perturb each first-season division mean by `±200` Elo-equivalent points. Check that no more than 25 points of the corresponding offset relative to the other eight divisions remain at the final season. A finite range from continuity alone does not place an isolated division; require direct cross-division links for each placed division and separately test removing all domestic cups.
- **Forecasts:** fit once on each 1 July in 2022, 2023, and 2024 using only earlier matches and the then-known season roster. Compare pool-wide cross-division log loss to equal-start Elo (`K = 20`, home advantage 60) and earlier-match base rates; Elo outcome calibration must use only earlier season-start forecasts. Require no worse mean log loss than Elo and better than base rates. Report continental and domestic cup results separately and also report per-match and league-pair-by-season uncertainty. Score the 2025/26 split independently for local retrospective evaluation only; its two known qualifying legs are excluded from the main-stage targets. It does not decide the release.
- **Calibration:** compare observed and forecast points shares, propagating outcome variation and shared strength uncertainty. Estimate the joint 95th percentile of the maximum absolute standardized residual by simulation, separately for top-flight UEFA forecasts and for the pooled top, middle and bottom preseason thirds. Exceeding the relevant joint limit blocks release; individual residuals above two standard deviations and repeated signs prompt an investigation. Report cup residuals for the two second tiers on their own.
- **Removing links:** omit each division's most-linked club (all ties) and each UEFA competition across the window. For each division, divide the change in the relative roster mean by `sqrt(V_reduced − V_full)`, holding hyperparameters fixed at the full-fit mode. Investigate absolute shifts above 2 and withhold above 3; report the unscaled shifts and both ranges. An undefined normalization needs review, and removing all cups tests disconnection separately. Report refitted-hyperparameter and 2024/25 qualifying sensitivities alongside the main checks.
- **Prospective confirmation:** begin only at a future cutoff and keep a timestamped, pre-kickoff forecast record. No earlier 2026/27 match or development origin can count toward confirmation.

### Release scope addition, 25 December 2026

Recorded before the revised model was fitted to any real result or scored on any forecast. The gates above are unchanged. This adds one check for the second tiers and says what each failure means.

- **Release-wide checks:** the known-answer simulations, pooled cross-division log loss, and the joint calibration limits for top-flight UEFA forecasts and for the pooled top, middle and bottom thirds. If any of them fails, no rankings are released.
- **Pooled log loss** keeps every eligible cross-tier cup match, including when a second tier is withheld. The checks are scored on the original evaluation sample.
- **Division checks:** starting influence, direct links and link removal. A division that fails, or cannot be tested, is withheld from the shared scale.
- **Added second-tier check:** the Championship and Segunda must each also pass a calibration check on their own cross-tier cup matches. Before this addition those residuals were only reported. Register the exact limit before the first real-result fit and before inspecting any held-out outcomes. Each tier's separate cup log loss is still only reported.
- **After a division is withheld,** the opponent pool keeps all nine rosters. Rank ranges and stronger-than claims cover only the divisions that remain.
- **2025/26:** the [publication rule](DATA.md#what-the-project-publishes) allows these scores to be published as a separate retrospective result, which replaces "local" in the forecast rule above. Its two qualifying legs stay excluded and it still does not decide the release.

### Placement and forecast registration, 26 December 2026

Recorded before the revised model was fitted to any real result or scored on any match. Earlier experiments in this file scored other models on some 2024/25 and 2025/26 matches. This section fills in the [checks before publication](#checks-before-publication) and changes no gate. [Placement code](model/placement.py), [forecast code](model/forecast.py), [benchmarks](model/benchmarks.py), [scoring](model/scoring.py) and the [shared fitter](model/fits.py) implement it.

**Authorization.** Every real command refuses to start unless `model/`, `requirements-nuts.txt` and this file are committed and unmodified, the pinned software is installed, and the complete S0, S2 and S3 runs in `registered-hmc-20261226-network-v4` pass. Those runs must come from commit `0fd725f` with `model/` tree `24b9259841d8490d8c5d4fae2999196eebe9a118`. Each time, the command recomputes all three gates from the saved worlds. It also checks every world that reported no error against the registered sampler limits, and refuses if one missed a limit without reporting it. It records the hashes of those files with the source commit, input manifest, kernel and library hashes, compiler and fit settings. Placement, forecasts and export all use one commit.

**Code since the simulations.** The simulations ran at `0fd725f`. The sampler has since gained starting shifts, a fixed-hyperparameter map and a returned map center. None of them is used by an ordinary joint fit. `kernel.c`, `simulate.py`, `summary.py` and `inputs.py` are unchanged. Before this registration, S0 worlds 0 and 217 and S2 world 0 were rerun with an untouched copy of `0fd725f` and with the current code, in the worker process that the formal runs use. The SHA-256 of all 8,000 raw state and hyperparameter draws was the same in each world, as were the compiler, library and kernel records. Both reruns also matched the saved row in every field except the run time. The hashes and script are in `.pilot-local/europe-history/sampler-equivalence-20261226/`. The script records the thread count that each OpenBLAS library reports, which was three. A first attempt there loaded NumPy before the thread count was set. Old and new code agreed with each other but differed from the saved rows by rounding, so it was replaced.

**Seeds.** Use `SeedSequence([2026122602, purpose, year, *words])`, where `words` is the first 16 SHA-256 bytes of the UTF-8 stream name read as four little-endian uint32 words. Forecast generators use PCG64. The root is separate from the simulation root `2026122601`, and no stream name repeats within a purpose and year.

| Purpose | Year | Streams |
| --- | --- | --- |
| 1, main fits | 2024 | `full` |
| 1, main fits | each July origin | `forecast` |
| 2, next-season innovations | origin | `division:<id>`, `club:<id>`, `uefa:<id>` |
| 3 and 4, bootstrap by match and by league pair | origin | `U`, `C` |
| 5, calibration reference | origin | `draw-selection`, `categorical-outcomes` |
| 6, invented outcomes only | 2024 or 0 | `placement-truth`; `forecast-truth`, `forecast-outcomes` |
| 7, fixed-hyperparameter fits | 2024 | `full`, `cut:<kind>:<id>` |
| 8, starting shifts, refits and sensitivities | 2024 | `shift:<division>:-1`, `shift:<division>:+1`, `cut:<kind>:<id>`, `all-cups`, `qualifiers` |

**Fits.** Every fit uses the registered compiled HMC engine: four chains, 200 warmup and 2,000 retained transitions per chain, with the same map, step-size rule, trajectory lengths and step cap. A fit passes only with finite complete chains, no divergence after warmup, no reachable step cap, rank-normalized folded split R-hat below 1.01, and bulk and tail ESS of at least 400. Those limits cover the sampled hyperparameters, log likelihood, headline figures and roster means, and every pair contrast of the last two, over all 8,000 draws. The randomized ranks and rank-subset ESS belong to the simulation study and do not apply. A failed fit is kept and never retried with a new seed.

**Files.** Each fit is written atomically with a hash of every array. A resumed run must match the saved provenance, inputs and settings. Before using a fit, it checks those hashes, recomputes the league figures from the saved draws, and checks the saved diagnostics again. They must cover every registered quantity and meet every limit, whatever status the file gives. Forecasts and export apply the same checks. At most two fits run at once, on separate groups of three cores. Every fit, forecast and export process sets OpenBLAS to three threads before NumPy loads, asks both loaded libraries for their actual count, and stops if either differs. The simulations used the same setting.

#### Placement checks and release draws

**Inputs.** Use the corrected five-season `development-v4` freeze named in `model/inputs.py`, seasons 2020/21 through 2024/25, with the Strasbourg and Estoril identities joined across seasons. Order fixtures by completion date, competition, home club and away club. Use every eligible main-phase result at 90 minutes, including fixtures between outside clubs. The nine 2024/25 rosters and their weights are fixed. Mask fixtures and outcomes together. Keep the original domestic rosters, club seasons, UEFA deviations and every other latent state in each main-phase deletion fit. Add only eligible 2024/25 qualifying fixtures for the qualifying sensitivity. An added fixture in that sensitivity can require additional latent states.

**Before opening results.** The cut ledger comes from the schedule alone. Its SHA-256 is `f5c37299d5ecde117662ea508159a26a56099c3e123315db3618f4744e3d1d5f`, and a real run stops before reading a score if its own ledger differs. It lists direct match counts, own clubs, most recent dates, opponent counts, outside UEFA counts, connected components, and removed fixture keys and counts for every cut. Count a direct link only for a main-phase UEFA match or selected cross-tier cup match between two different rostered divisions at the time of the match. A division with no direct match fails. For each division take all clubs tied for its highest positive direct count. Their cut removes their counted links and their main-phase UEFA matches against outside clubs, only while they belong to that division. Keep their same-division UEFA matches and domestic league matches. A division with no positive count has an empty club cut. In this ledger all nine divisions have direct matches, from 56 for Segunda to 383 for the Premier League, and no club or competition cut disconnects the nine. Removing all domestic cups isolates the Championship and Segunda. Each of the three UEFA competition cuts removes that entire main phase, including fixtures with outside clubs and fixtures between clubs of the same division. Independently remove all three domestic cups for the disconnection sensitivity.

**Fits.** Run one full joint fit and 18 independent starting fits, one for each division and sign. Change only the 2020/21 prior mean of that division by `±200 / ELO_UNIT`, with `ELO_UNIT = 400 / log(10)`. Relearn the five hyperparameters. For the main deletion comparisons, run the full schedule and all 12 cuts with the same five standardized hyperparameters fixed to the full joint map's BFGS center. This is the deterministic approximate marginal mode already used to choose coordinates. A fixed fit has an affine map: its own conditional innovation mean and covariance at those coordinates, with the five hyperparameter positions, momenta and gradients held at zero. The remaining states are drawn from their exact conditional posterior. Refit all 12 cuts with the five hyperparameters free, plus the full-schedule qualifying and all-cups sensitivities. Those 14 fits report shifts from the full joint fit and decide nothing by themselves. There are 46 fits in total: 2 full, 18 starting shifts, 12 fixed cuts, 12 refitted cuts and 2 sensitivities.

Fixed coordinates have no R-hat or ESS. If one of the 32 fits behind a check fails, the run stops for review and nothing is released from it. If one of the 14 reported fits fails, the run continues and says which figure is unavailable. That failure does not change a division's decision. A run is complete only once every planned fit has a saved record, all decisions and release draws have been rebuilt from the archives, and `complete.json` holds the hash of each file. Export refuses a run without it.

**Relative roster means.** In each draw for division `d`, calculate `R_d = ELO_UNIT * (mean(s_d) - mean of the other eight roster means)`, with equal club weights inside each division, equal weights for the other divisions, and no UEFA deviations. Use all 8,000 unthinned draws for means, variance with `ddof=1`, and linear 5th and 95th percentiles. Report both intervals for each comparison and fixed-pool headline ranges. For Monte Carlo errors, split each chain into 20 non-overlapping batches of 100 draws. Use the standard deviation of the 80 batch means divided by `sqrt(80)` for each mean. For the variance use the batch means of `(R_d - M_d)^2` with the overall posterior mean `M_d`. Combine the two independent fits' errors by root sum of squares. A nonfinite draw, mean, variance or error, or a variance of zero, stops the run. No rule below applies to such numbers.

For each starting shift compare the corresponding division's posterior mean to its full joint posterior mean. The absolute shift must be at most 25 points. Take the smallest and largest absolute shifts within two Monte Carlo errors of the signed shift. If that range spans the boundary between passing and failing, mark `review`. Report the effects on other divisions separately.

For every division evaluate all 12 fixed cuts. Let `delta` be the reduced mean minus the full conditional mean, and `D` the reduced variance minus the full conditional variance. If `D` is strictly greater than twice its Monte Carlo error, use `delta / sqrt(D)`. Investigate absolute values strictly above 2, as set out below. The limit for placement is 3. Take the minimum and maximum absolute statistic over the rectangle formed by adding and subtracting twice the Monte Carlo errors of `delta` and `D`. If the rectangle spans the boundary between passing and failing, mark `review`. A resolved absolute statistic above 3 fails, regardless of the size of the raw shift.

If the variance difference is at most twice its Monte Carlo error, the normalization is undefined. The earlier rule said that such a case "needs review" without saying how to settle it. This is the rule, fixed before any fit. Record the raw shift, both ranges, both variances, their difference and error, and the full conditional posterior SD for context. This cut clears only if `abs(delta) + 2 * MCSE(delta) <= 10` Elo-equivalent points. Otherwise mark `review` and withhold the division while unresolved. Ten points is 40% of the starting-strength limit and small beside the pair half-widths of 78 to 98 points in the simulations. The fallback never replaces a defined statistic.

**Investigation above 2.** A value between 2 and 3 does not withhold a division. After the run, `--review` writes `review.json` in the placement directory. It lists every cut above 2 and every cut that failed or is unresolved, with the raw and standardized shifts, both ranges, the refitted shift for the same cut, and how many other cuts move the division the same way. It also lists each undefined statistic that cleared the 10-point rule. Check that the removed matches agree with the ledger and write a finding for every listed cut. The review is tied to the source commit, the ledger and the hash of `complete.json`. Export refuses to run if a finding is missing or a listed number has changed. A finding explains a result and cannot change a decision. Copy the findings into this file after export, so that the run and its export share one commit. The site shows the value on that division's page. If the check finds a data or code error, stop and register the correction before any rerun. With 108 comparisons some values above 2 are expected, so a value alone is not evidence of an error.

The statistic is a sensitivity measure. Its denominator is a difference of posterior variances, not a sampling variance or a hypothesis test.

Each division's `decisions.json` records the numerical checks and `starting-strength`, `direct-links` and `link-removal` decisions. Each link-removal check lists all 12 cuts and their dropped-match counts. A failed or unresolved division is withheld from the shared scale. Withheld divisions keep their weight in every opponent-pool draw.

**Release draws.** Keep indices `0,4,...,1996` from each full joint chain, in chain order, for 2,000 aligned draws. Save each roster's whole, top, middle and bottom third, median, spread, and club shares. Let a win count 1, a draw 0.5 and a loss 0. Average home and away, using the common UEFA home and threshold terms. Weight the nine opponent rosters equally and all opponents within each roster equally, excluding self. Sort clubs anew for thirds in each draw and put any remainder in the middle. Spread is highest minus lowest club share. Also save the same figures at neutral venues and after adding the fitted UEFA deviation of each club with such a state. Clubs without a fitted UEFA state have a zero adjustment in this descriptive sensitivity. Save roster-mean strengths in Elo-equivalent points. For the own-scale profile, average against the other clubs of that division only and use its country's home and draw terms. Subtract the draw's median club figure from each club's share before reporting the thirds. The export uses the own-scale profile only when a division is withheld and eligible for a domestic profile.

Use linear 5th, 50th and 95th percentiles for estimates. After all placement and forecast checks, supply the final list of placed division IDs to `joint_comparisons`. In each draw a division's rank is 1 plus the number strictly ahead of it. Range endpoints are its 5th and 95th percentile ranks by `inverted_cdf`. For each pair of placed divisions use the signed within-draw whole-roster gap and both fractions of draws strictly ahead. Ties add to neither fraction. A stronger claim requires at least 95.5% of draws in that direction. Withhold any pair involving a division absent from the placed list. Official standings and forecast checks are linked at export from their separately audited sources.

**Synthetic screen.** Before the real run, fit eight of the 46 on invented outcomes with the full sampler: both full fits, the two starting shifts and both versions of the club cut for the first division alphabetically, the all-cups and qualifying fits. It tests the code and clears no gate.

```sh
run() { uv run --with-requirements requirements-nuts.txt --python 3.13 python -m "$@"; }
run model.placement .pilot-local/europe-history/placement-synthetic-20261226 --synthetic
placement=.pilot-local/europe-history/registered-placement-20261226
clearance=.pilot-local/europe-history/registered-placement-20261226-clearance.json
run model.placement "$placement" --real --workers 2
run model.placement "$placement" --clear "$clearance"
```

Repeat the real command with `--resume` after an infrastructure stop. `--clear` works only on a finished run. It rebuilds the plan of 46 fits from the fixed cut ledger, and checks the record of every fit and the current source, environment and known answers. It records the source, the known-answer hashes, and the path and hash of `complete.json`, and no placement result.

#### Retrospective July forecasts

Use 1 July 2022, 2023 and 2024 as the three release origins. At each origin fit the registered joint model to the corrected `development-v4` history from 2020/21. Include every eligible main phase match finished strictly before 1 July in the organizer's local civil date. Keep outside versus outside and same division UEFA matches in training. A split match counts once on completion and a full replay keeps its own key. Exclude awards and unfinished regulation. Assert that training ends by the preceding season and that training and target keys do not overlap at that origin. The dated July ledger must equal the season rosters, including at the July 2021 replay boundary. Stop on any mismatch. Later citations can corroborate a preexisting assignment only when the ledger and its accompanying evidence record document the earlier basis. The archive includes retrospective corrections. This is a reconstruction of the information at each cutoff.

Score the recorded 90-minute outcome, including stoppage time, on three disjoint samples. U is the main phase of the Champions League, Europa League and Conference League between two different audited top flights. C is FA Cup proper and EFL Cup between Premier League and Championship, and Copa del Rey between La Liga and Segunda. D is regular season league fixtures between clubs in the same audited division. Select matches by the realized matchup and venue. A fixture's place in the draw, its leg, its date within the season, the result of the first leg and later form do not affect its issued probability. The forecast applies to regulation given the matchup; it does not forecast the matchup or progression.

Run one fit per origin. Apply the R-hat and ESS limits as well to the conditional expected points shares by each mandatory forecast group at that origin. A constant group expectation is identified separately; an absent group is recorded. Stop a failed fit for review. Retain indices `0,4,...,1996` within each chain.

Extend each joint draw one season. Add the fitted division drift SD times a standard normal to each division level. Carry a continuing panel club's prior deviation with the fitted retention, measured against the destination's prior level even for a mover, and add the registered innovation. A club without a panel state in the immediately preceding year takes the new division level plus the common entrant term and a club innovation. For a current outside club, use the outside mean and the outside SD unless it has an earlier outside state after its most recent panel state. In the latter case retain the outside deviation by `rho**gap`, using the registered gap adjusted innovation. A gap without observations does not end the spell. UEFA adds the fitted persistent club deviations, or one new `N(0, kappa²)` deviation per previously unseen UEFA club per draw, shared across its matches. Domestic matches use country home advantage; UEFA uses its common home advantage. Neutral and relocated neutral omit that term. Use the UEFA draw threshold for UEFA and cups, and the country threshold for leagues. The closed door term applies only in training. Average the three outcome probabilities over the retained draws in log space before taking losses. Normalize each triplet and use unrounded values without clipping.

Elo starts at 1,500, uses `K = 20`, home advantage 60 at nonneutral venues, and scores wins, draws and losses as `1, .5, 0`. Calculate all changes on the same civil day from the opening ratings for that day and then apply them together. At each July boundary use the dated roster. A tracked mover keeps its rating. A club with no immediately preceding panel membership takes the mean preboundary rating of the destination's leavers from the panel, or the previous roster mean if none left, or 1,500 if the division had no previous roster. Compute all entrant ratings together. An outside club keeps its last rating, or starts at 1,500 when unseen. For the three-way Elo forecast calibrate the ordered logit on eligible completed seasons from July 2021 using the fixed July ratings from each season. The predictor is `(home_rating - away_rating + home_advantage) / 400`. Use a single slope and draw threshold for U and C together, and one pair per domestic league country for D. Minimize total negative log likelihood plus `0.5*((beta-log(10))/2)**2 + 0.5*((t-0.55)/0.5)**2` with L-BFGS-B, analytic gradients, `ftol=1e-14`, `gtol=1e-8`, `maxiter=1000`, and both parameters bounded below by `1e-6`. Start at `(log(10), 0.55)` and require projected gradient infinity norm at most `1e-6`. An empty stratum uses the starting values and is flagged. Base rates use all earlier nonneutral eligible outcomes, add half a match to each category, and pool by U, by cup country for C and by league country for D. For a neutral fixture make the home and away rates equal by averaging them. Empty strata are uniform and flagged.

If the projected gradient from L-BFGS-B exceeds `1e-6`, take up to eight Newton steps with the analytic ordered logit Hessian and the penalty curvature. Fix a parameter at its bound when its gradient points out of the feasible region. If the Newton direction would move another parameter out from a bound, fix that parameter for the step and solve again on the free coordinates. Start with the largest feasible step up to one. Halve it at most 24 times until the objective does not rise by more than four units in the last place at `max(1, abs(objective))`. Stop as soon as the same projected gradient limit is met. If the finish is nonfinite or misses that limit, stop for review. The penalty makes the objective strictly convex, so the finish solves the same calibration problem.

Pool U and C with one vote per match. The release requires that the observed mean model log loss is at most Elo's and strictly below the base rates. Separately report model minus benchmark differences, in nats per match, and paired 90% percentile intervals at `.05,.95`, using 10,000 replicates and linear quantiles. For the match interval resample matches within each class and season. For the other interval resample unordered league pairs within each class and season, preserving every match of each sampled block. Keep the original cell match counts as pooling weights in both intervals. The intervals describe the fixed cohort; they do not decide the gate or establish general superiority. Report U, C, D, each season, and each second tier's cup log loss separately. Neither second tier's separate log loss decides anything. For the pooled difference compute the linearized Monte Carlo standard error from the draw probabilities of the recorded outcomes, using 20 batches of 25 retained draws per chain and 80 batch means per origin, and combine the origin errors in quadrature. A potential pass within two positive Monte Carlo standard errors of zero is held for review; record the observed decision as well.

Test calibration in three families. U has seven top flight rows. D has three rows for the top, middle and bottom July thirds pooled over the audited divisions. Form thirds by ordering each July roster by mean posterior club figure against the same league balanced opponent pool, averaging both venues, without UEFA performance deviations. Break exact ties by ascending club ID. Each end has `floor(n/3)` clubs; the rest are middle. The cup family contains the Championship and Segunda, each from the second tier's side of its fixtures. Each row compares observed and expected points shares. Use `1, .5, 0` for home and the complement for away, weighting each endpoint equally. A same third match is a constant total of one. Center each row on its mean across draws and scale by the square root of its predictive variance. Sum contributions over origins. Within an origin, predictive variance is the mean sum of weighted conditional categorical variances plus the population variance across draws of the conditional group expectation. This keeps shared draw variation across a group's matches.

Simulate 20,000 replications with one independently selected uniform retained draw per origin, shared by all groups and matches of that origin. Given the draws, simulate one categorical outcome per match and use the same outcome for both endpoints. Apply the fixed group weights, predictive means and variances. Each family gets its own limit from the 19,000th smallest simulated maximum absolute standardized residual, with no interpolation. Report that limit, the observed maximum and worst row, the inclusive empirical tail and the binomial order statistic band for simulation error. Strictly exceeding the U or D limit blocks the release; equality passes. Any untestable required row blocks clearance. For cups compare each tier with the common limit and withhold only a tier that does not clear its check. Keep both cup rows even if one tier fails placement. If the schedule has no eligible match for a tier, withhold that tier and construct the limit with the one scheduled row. Missing or invalid inputs require review; do not remove rows or change limits after scores are opened. Report sparse groups, residuals beyond two standard deviations and repeated signs over the three seasons for investigation.

These are three separate model-based references conditional on the realized schedules. They do not give a joint 5% error rate across families, establish prospective calibration, or validate the whole roster rankings. The earlier fits overlap and outcomes can affect later schedules and training. Independent selections from the three fitted mixtures are a working reference for this check. They are not the joint distribution of a repeated protocol that simulates schedules and refits after each season.

The `prepare` command requires the clearance from a finished placement run at the same commit, and checks that run again. That check hashes the placement files and reads the metadata of each fit, but no draw or league figure. It also requires the July ledger and its evidence record to match the SHA-256 values fixed in [`model/forecast.py`](model/forecast.py). It writes separate training, schedule and score files for each origin, and records their manifest hashes with a copy of the clearance. Every later command first checks the clearance, source, environment, known answers and July ledger against the current ones, and the hash and identity of each manifest it uses. The `fit` command takes one origin per process. Apart from these records it opens only that origin's training bundle. The `predict` command opens no score files and locks probabilities, July thirds, group weights, predictive moments and simulated limits for all three origins. An interrupted `predict` leaves no lock and starts again with the same streams. Once the forecasts are locked they cannot be replaced. `score` verifies the forecast hashes before opening any score file.

```sh
out=.pilot-local/europe-history/registered-forecast-20261226
run model.forecast prepare "$out" --clearance "$clearance" &&
run model.forecast fit "$out" --origin 2022 &&
run model.forecast fit "$out" --origin 2023 &&
run model.forecast fit "$out" --origin 2024 &&
run model.forecast predict "$out" &&
run model.forecast score "$out"
```

The 2025/26 diagnostic uses the same four commands with `--diagnostic-2025`, and `fit` takes no `--origin`. Pass `--full-fit "$placement/1-full.npz"` to `fit` for this diagnostic alone. That is the registered primary five season placement archive. Its history, roster and outcome identities must match the diagnostic's own training bundle. Use the corrected `development-targets-2025-v5` targets and exclude the two Nice versus Benfica qualifying legs. Use the frozen 2025 roster for this separate retrospective origin, since the dated ledger ends in 2024. Keep its probabilities, limits and results separate. It decides nothing about release or placement. For the synthetic dry run use `--synthetic` on all commands and a separate output directory; it uses invented outcomes over the realized fixture network and a labelled synthetic roster ledger substitute.

#### Export

```sh
run model.placement "$placement" --review   # then write a finding for each listed cut
commit=$(git rev-parse HEAD)
export=.pilot-local/europe-history/registered-export-20261226.json
run model.export build "$placement" "$out/release/results.json" "$commit" "$export" --real
run model.export audit "$placement" "$out/release/results.json" "$commit" "$export" --real
```

Every build recalculates the placement decisions, release draws, forecast scores and calibration from the saved draws and stops if any differs. It also requires each published pass to agree with the published figure behind it. The export holds the simulated calibration limits at full precision, and the check compares unrounded values. `audit` repeats this and compares the result with the finished file.

#### Result: the release check failed, 26 December 2026

**No rankings are released from this run.** The forecasts failed the calibration check for the top, middle and bottom thirds, one of the [release-wide checks](#release-scope-addition-25-december-2026). The rule was registered before the real fits, and the numerical limits were locked before the forecasts were scored. Both stand.

The run used commit `2fa737e` with the registered placement and forecast commands, and stopped without a release export. All 46 placement fits, the three July fits and every numerical check completed without a failed fit or a retry.

| Release-wide check | Result | Limit | Status |
| --- | --- | --- | --- |
| Known-answer simulations | S0, S2 and S3 passed | Registered gates | Pass |
| Mean log loss minus Elo, 508 matches | -0.0444 | At most 0 | Pass |
| Mean log loss minus base rates, 508 matches | -0.0839 | Below 0 | Pass |
| Largest UEFA residual (Serie A) | 1.024 | 2.649 | Pass |
| Largest thirds residual (top) | 2.825 | 2.360 | **Fail** |

**What went wrong.** In domestic league matches, clubs forecast in the top third did better than expected and clubs in the middle third did worse.

| July third | Match endpoints | Expected share | Observed share | Difference | Standardized |
| --- | --- | --- | --- | --- | --- |
| Top | 6,510 | 61.8% | 63.7% | +1.9 percentage points | 2.83 |
| Middle | 7,394 | 48.0% | 46.3% | -1.7 percentage points | -2.81 |
| Bottom | 6,508 | 40.4% | 40.5% | +0.1 percentage points | 0.07 |

Each of the 10,206 matches has two endpoints, one for each club. The gap for the top third was +1.9, +2.1 and +1.7 percentage points in 2022/23, 2023/24 and 2024/25, and it was positive in all nine divisions over the three seasons together. The middle third was below its forecast each season, by 2.8, 2.0 and 0.3 percentage points. About 1.5% of simulated maxima were at least as large as the observed one. A separate calculation from the locked probabilities and the frozen scores gave the same shares. The run itself did not test an explanation. [Later exploratory checks](#exploring-the-miss-26-december-2026) have not found one yet.

**Forecast scores.** The model beat Elo by 0.044 nats per match across divisions, with 90% intervals of -0.061 to -0.027 by match and -0.062 to -0.030 by league pair. It also scored better than Elo on UEFA matches (1.005 against 1.040), domestic cups (0.810 against 0.889) and league matches (1.004 against 1.013). Both second tiers passed their cup calibration check: -0.61 for the Championship and -1.47 for Segunda, against a limit of 2.233. Serie A did better than forecast in UEFA matches in all three seasons, by 4.1 to 5.5 percentage points, but stayed inside the limit.

**Placement checks.** These could not have rescued the full comparison. Every division passed the starting-strength and direct-link checks. No link removal gave a resolved failure and no standardized shift exceeded 1.5. Six divisions still had an unresolved removal, so the registered rules would have withheld them. Only the Championship, Ligue 1 and Serie A cleared every check.

| Division | Unresolved removal | Shift in Elo-equivalent points | Standardized |
| --- | --- | --- | --- |
| Bundesliga | Conference League | +11.0 | 1.13 |
| Eredivisie | Conference League | -14.9 | Undefined |
| La Liga | Most linked La Liga clubs | -13.9 | -1.48 |
| La Liga | Conference League | +14.0 | 1.42 |
| Premier League | Most linked Ligue 1 clubs | +3.4 | 0.39 |
| Primeira Liga | Most linked Serie A clubs | +10.5 | Undefined |
| Primeira Liga | Conference League | -13.9 | Undefined |
| Segunda | Most linked La Liga clubs | -16.2 | Undefined |
| Segunda | Conference League | +11.6 | Undefined |

The shift itself is always measured. Its standardized value is undefined when the cut does not measurably widen the estimate, and the shift must then be within 10 points, including twice its simulation error. The four defined values are unresolved because the simulation error in the shift and in the variance change leaves a range that crosses the limit of 3. The nine rows come from four distinct cuts. Refitting those cuts moved every row in the same direction, by amounts within 2.2 points. For Segunda, neither cut removes a match of its own: it moves with La Liga, its only link to the other leagues.

**2025/26.** This separate retrospective check decides nothing. All its calibration checks passed. The model beat base rates by 0.095 nats per match. Its 0.014 advantage over Elo had 90% intervals that include zero, and Elo did better on cup and league matches. The top third did 0.8 percentage points worse than forecast that season, the opposite of the earlier pattern. One season does not undo the failed check.

**What the site shows.** [`model/findings.py`](model/findings.py) writes the public record: the forecast scores, every check, match counts and final tables, with no strength estimate, rank or pair decision. It refuses a run in which every check passed. It was added after the run and changes no calculation. Run it from a clean checkout of `2fa737e`, with `$repository` set to a current checkout:

```sh
PYTHONPATH=$PWD uv run --with-requirements requirements-nuts.txt --python 3.13 python -P "$repository/model/findings.py" \
  "$placement" "$forecast/release/results.json" .pilot-local/europe-history/findings-20261226.json
```

**What follows.** The strength estimates from this run stay unpublished. A changed model needs a new registration and new simulations. The 2022/23 to 2025/26 scores have now been seen, so a later test on those seasons must say so and cannot count as an untouched one.

### Exploring the miss, 26 December 2026

**Status:** exploratory and unfinished. It uses scores already seen, clears no gate and does not change the published result. Each variant was fitted to the matches before each July cutoff, with hyperparameters set at their Laplace-evidence mode instead of sampled. For the unchanged model this shortcut gives gaps close to the locked forecasts. Gaps below are observed minus forecast points share, in percentage points, over 2022/23 to 2024/25.

| Variant | Top | Middle | Bottom | League-match log loss |
| --- | --- | --- | --- | --- |
| Locked forecasts | +1.89 | -1.72 | +0.06 | 1.0043 |
| Unchanged model, shortcut fit | +2.04 | -2.00 | +0.23 | 1.0047 |
| Separate entrant shift for second tiers | +2.09 | -1.91 | +0.08 | 1.0038 |
| Lasting level for each club | +1.30 | -2.28 | +1.29 | 1.0060 |
| Both of the above | +1.37 | -2.29 | +1.23 | 1.0052 |
| Separate club spread for each division | +2.11 | -1.92 | +0.07 | 1.0042 |

- **No variant removes the miss.** A lasting club level narrows the top gap but widens the other two and worsens league-match log loss.
- **Club spread does differ by division.** The fits put the Championship and Segunda well below the shared spread, and the penalized fit improves at every cutoff. That may still belong in a revised model, but it leaves the pooled gaps where they were.
- **The pattern may be partly chance.** In 2025/26 the top third fell short of its locked forecast by 0.8 points. What remains to test is a skewed spread of club strength, with a few clubs far ahead of the rest.

**Next:** repeat the league-only check on seasons before 2020/21, which this model has not been tested on, before choosing any change. Set some of those seasons aside for the final test.

### Running the simulations

The numerical simulation and placement checks come first. The forecast runner and exact definitions of its uncertainty and calibration resampling must be recorded before opening the held-out outcomes. The formal S0 command is:

```sh
uv run --with-requirements requirements-nuts.txt --python 3.13 \
  python -m model.simulate S0 .pilot-local/europe-history/registered-hmc-20261226-network-v4/S0
```

If it stops, run the same command with `--resume` added.

Before creating output, a formal run checks for a clean source tree, the pinned Python and JAX packages, JAX float64, and three physical cores per worker. It needs `gcc` with OpenMP and glibc's `libmvec`, and compiles the kernel on first use. Formal runs use at most two worker processes with the `spawn` start method. Formal S2 and S3 require `--s0-run <directory>`. The runner then checks the S0 solver, software, seed, inputs and divisions, requires the same `model/` tree, records hashes of the S0 files, requires all 300 ordered world rows, checks each successful row against the registered diagnostics, permits at most three failures, and recomputes every S0 gate from the rows. Run them only if the complete S0 run passes:

```sh
python -m model.simulate S2 .pilot-local/europe-history/registered-hmc-20261226-network-v4/S2 --s0-run .pilot-local/europe-history/registered-hmc-20261226-network-v4/S0
python -m model.simulate S3 .pilot-local/europe-history/registered-hmc-20261226-network-v4/S3 --s0-run .pilot-local/europe-history/registered-hmc-20261226-network-v4/S0
```

Use the same `uv run` prefix as for S0. The output contains synthetic diagnostics only.
