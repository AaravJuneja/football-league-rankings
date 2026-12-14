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
