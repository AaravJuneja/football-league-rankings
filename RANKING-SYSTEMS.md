# How existing football rankings work

Research checked **14 December 2026**, with [newer systems](#lessons-from-newer-systems) added on **22 December 2026**. The systems below publish club or league ratings, seed competitions, or award retrospective honours. Those are different objectives. A football data feed supplies observations and is assessed separately in [DATA.md](DATA.md). The formulas and weights below describe existing systems; they are evidence for [our comparison plan](PLAN.md#3-audit-external-links-and-compare-methods).

| Approach | What moves the ranking | What the league number represents |
| --- | --- | --- |
| Club ratings summarized by league | Clubs gain or lose rating based on performance relative to an expectation. | The clubs in the chosen roster and the statistic used to summarize them. Opta's all-club and top-ten means answer different questions. |
| Explicit league strength | Results across leagues update a league term. Some systems spread the change to all member clubs or use a prior when links are sparse. | An estimated gap between leagues. This can depend heavily on how the model treats rare matches and unobserved clubs. |
| Tournament points | Entrants collect points from wins, draws, advancement, or titles, on a published schedule. | Continental performance, access, or seeding. Most domestic clubs contribute no direct evidence. |
| Composite index | Match evidence is combined with other indicators, such as player attraction or reputation. | A broader assessment of the league's standing. Component weights determine the meaning of the result. |

## Club ratings and statistical models

### Opta Power Rankings

[Opta's July 2026 explainer](https://theanalyst.com/articles/power-rankings-your-club-ranked) says the men's model processes over 3.3 million matches since 1990. A club's underlying rating is the sum of four terms: club, league, country, and continent. A match always updates the two club terms. It also updates only the highest group boundary crossed: an English top-flight versus second-tier match can update the league terms; an England versus Spain match updates the country terms; an England versus Brazil match updates the continent terms. On the last example, league and country terms stay put. Clubs elsewhere in the affected groups can move in published strength even if they did not play. The hierarchy lets results move a group faster, but cannot add evidence where no comparison exists.

When xG is available, Opta computes an Elo change for each plausible scoreline, weights the changes by the scoreline probabilities derived from xG, then combines that expected change (20%) with the actual-score change (80%). A scores-only match uses 100% actual score. In Opta's West Ham versus Manchester City 1-1 example, West Ham gains 4.65 underlying Elo on the result alone and 2.57 after including xG. The inputs and treatment of missing xG matter when comparing eras or leagues. Opta also publishes a power transformation and min-max scaling to 0 to 100. When the transformation, scale endpoints, or population change, the same underlying Elo gap may map to a different displayed gap. The explainer does not supply an exact replay: group update multipliers, initialization and eligibility rules, model version and input histories, and transformation parameters would need verification.

The [June 2025 league article](https://theanalyst.com/articles/strongest-leagues-in-the-world-opta-power-rankings-june-2025) averages displayed club ratings for an incoming season roster in Europe and also ranks the top ten clubs per league. Brazil and the Netherlands reverse order under those two summaries. The article's average is a separate calculation from the league term inside the model. For historical use, keep the roster, summary, version, and scale definition with each observation; the claimed length of Opta's input history does not establish public availability of historical snapshots.

### ClubElo

The [archived system page](https://web.archive.org/web/20250429220436/http://clubelo.com/System) documents a logistic Elo expectation with a 400-point scale, base `K = 20`, and result values of 1, 0.5, and 0. A country's home advantage adapts to observed home teams' rating changes. The margin adjustment uses the square root of the margin with a normalization over possible margins so the expected exchange for a win or loss agrees with the base calculation. A two-leg tie is treated as an aggregate with a `sqrt(2)` multiplier on the total exchange; the historic away-goals rule counted as a half-goal margin. The first leg moves ratings according to how it changes the expectation for the tie. Published match odds use a result histogram; a logistic expected score alone does not give separate win, draw, and loss probabilities.

An [older developer article](https://web.archive.org/web/20150513002456/http://clubelo.com/Articles/RatingSystem.html) describes transferring extra points to all clubs in affected leagues after European matches and initializing newly covered promoted clubs from relegated-club ratings. The 2025 archived system explainer leaves the details of league adjustments and starting values blank. The [currently served results](https://clubelo.com/ENG) show home advantage, prior rating gap, and separate game and post-game gaps with uncertainty ranges. The current engine's calibration, priors, and exact propagation should not be assumed to match either older description. Treat dates that redirect to the live page as missing; see [the snapshot check](#premier-league-versus-la-liga-ten-completed-seasons-in-clubelo).

### Euro Club Index

[Gracenote and Hypercube](https://www.euroclubindex.com/methodology/) describe a European top-flight club rating. They seed relative strengths at 1 July 2007 using three seasons of domestic results and the results of continental entrants. Their method lists league and national cup matches, Champions League, Europa League, and UEFA Super Cup. It assumes match performance varies normally around team strength and incorporates home advantage to estimate home win, draw, and away win probabilities. The rating update uses a zero-sum `K × (actual result − expected result)` on a scale from -1 to 1, where expected result is `P(home win) − P(away win)`. The explainer's example uses `K = 35`: with an expected result of 0.51, a home win gains about 17 points, a draw loses 18, and an away win costs the home team 53. The separate match odds product adds Euro Player Index information; those published odds are not necessarily the expectation used to update the club index. The current match inventory, turnover rules, and full parameter history were not verified.

### FootballDatabase

The [published method](https://www.footballdatabase.com/methodology) is `new = old + K × G × (actual − expected)`. The expectation is logistic on a 400-point scale with a 100-point home allowance. `G` is 1 for a draw or one-goal margin, 1.5 for two goals, and `(11 + margin) / 8` from three goals. Domestic top-tier matches in England, Italy, Spain, and Germany use `K = 30`; some use 25, 20, 15, or 10, and unlisted leagues use 5. The published tables also use different weights for international competitions and stages, including 60 for a Club World Cup, Champions League, or Libertadores final. New promoted teams enter with a league-specific starting rating, from 1,500 in England to 1,250 in leagues with `K = 5`. Thus league reputations affect the starting level, and different `K` values affect how fast each club moves. The documented use of matches mainly since 2009 and provisional results below 30 matches does not establish a historical snapshot archive or lower-division coverage.

### World Club Ratings

[World Club Ratings](https://world-football-elo-ranking.com/methodology) replays finished men's senior matches from API-Football with Glicko-2. A club starts at 1,500, rating deviation (RD) 350, and volatility 0.09. The rating freezes during inactivity while RD widens after a 14-day floor. The rules include a 65-point home advantage, zero at neutral venues, goal-margin and competition multipliers, wins after extra time, draws for shootouts, and no friendlies. A club appears after 10 counted matches and an RD of 110 or less. The weekly edition uses the Monday UTC kickoff cutoff. This separates score and data-supported precision, but a small RD can be driven by many domestic matches; it is not evidence of a globally calibrated league. A fully reproducible run would still need the provider's actual input feed and replay settings.

### beyondELO

[beyondELO](https://beyondelo.com/methodology) publishes a European example that combines competition- and round-specific update sizes, club-specific home advantage, a diminishing goal-margin adjustment, and uncertainty. Higher own uncertainty makes a club move faster and higher opponent uncertainty reduces the value of a result. Opponents can have different update sizes. Inter-league results affect a shared league strength; unequal club updates can also produce small net changes from domestic matches. League changes flow into club ratings as those clubs play rather than all at once. This gives a second reference for how group movements are allocated through time. Its public explainer and [benchmark comparison](https://beyondelo.com/blog/clubelo-vs-beyondelo-football-elo-ratings-compared) describe the provider's design and coverage; they do not establish accuracy outside its European comparison set.

### FiveThirtyEight Soccer Power Index

The [archived SPI methodology](https://web.archive.org/web/20230529093930/https://fivethirtyeight.com/methodology/how-our-club-soccer-predictions-work/) defines attack and defence in expected goals scored and conceded against an average opponent at a neutral venue. Preseason estimates use prior-season SPI and Transfermarkt valuations. Its documented 2018 version averages adjusted goals, shot xG, and non-shot xG into match performance; adjusted goals account for game state. Opponent-adjusted performance updates the ratings, so an unconvincing win can lower a rating. Forecasts combine the teams' attack and defence, venue and match importance, then use two Poisson distributions with increased probability for draws.

Its league calibration is especially relevant. It first reconstructs **domestic** team ratings. For inter-league matches in the previous five years, it compares the actual score with the expectation from domestic ratings. It fits relative league effects from the residuals using Massey's method and pulls thinly observed estimates toward league market-value estimates, with the extent depending on the amount of external evidence. It then replays ratings with league effects applied to cross-league matches. The league term is in goals; the published club SPI is a different number. The replay shows why a historical series needs an as-of cutoff: applying a league calibration learned later to earlier seasons would create a retrospective estimate, even if the underlying results are old. The original [CSV links in the SPI data dictionary](https://github.com/fivethirtyeight/data/tree/master/soccer-spi) redirected to ABC News when checked. The [25 June 2023 archive capture](https://web.archive.org/web/20230625093532/https://projects.fivethirtyeight.com/soccer-api/club/spi_matches.csv) returned the expected CSV header and sampled match rows with pre-match ratings. A benchmark still needs its file coverage and vintage verified.

## Lessons from newer systems

Checked **22 December 2026**. Accuracy figures are the authors' own and were not reproduced here.

| System | How it compares leagues | What it reports | Lesson for this project |
| --- | --- | --- | --- |
| [Modified Glicko, 2026 preprint](https://arxiv.org/html/2611.15378v1) | About 1.2 million club matches from 252 leagues. Clubs start at a level estimated for their league. Parameters fitted before 2021 and tested from 2021. | Removing the league starting level raised log loss on international matches by 0.044, about its whole advantage over Elo there. It raised domestic loss by only 0.0005. | The league level is what makes leagues comparable, and domestic accuracy barely reveals whether it is right. |
| [nfelo clubs](https://github.com/nfelo/nfelo.github.io/blob/main/docs/club-methodology.md) | Separate club, tier, association, and confederation terms. A cross-border result within a confederation moves the clubs by 85% and the associations by 15%. Evidence has a 730-day half-life. | Tuned on 2018 to 2022, tested from 2023. Published ratings are reduced for uncertainty. | An open static site with layered terms and published hashes is practical on free hosting. |
| [B-CLAD, 2026 workshop paper](https://dtai.cs.kuleuven.be/events/MLSA26/papers/MLSA26_paper_380.pdf) | Bayesian attack and defence with competition effects and promotion shocks, over 18 competitions. | On all 2,549 test matches it was level with Dixon-Coles (log loss 1.002 against 1.001). It did better on UEFA matches (0.961 against 0.980) and promoted teams (0.940 against 0.970), with better calibration. | The closest published match to our lead model. Its benefit appears between leagues and after promotion, not in the overall average. |
| [Fokus](https://fokus.ing/blog/how-we-model-football-team-strength) | Separates league strength from scoring pace and pulls thinly observed leagues toward the average. Squad market values align confederations. | It says matches between confederations are too few to do this alone. | Model pace separately. We show the missing evidence instead of filling it with market values. |
| [Riot's esports rankings](https://lolesports.com/en-US/news/introducing-lol-esports-global-power-rankings-powered-by-aws) | Blends 80% team and 20% league Elo. | A fixed blend for regions that meet at a few events a year. | The same problem occurs outside football. A fixed blend is simple but does not express uncertainty. |

**What the studies tested and rejected.** These save repeating the work:

- The Glicko authors found that separate promotion and relegation settings for each league inflated some leagues, so they use one shared value. A strict rule that conserves points when new clubs enter made calibration worse. For national teams, weighting by match importance, discounting settled matches, and scaling by goal difference did not help.
- B-CLAD's results were stable when UEFA matches counted 1 to 5 times as much. A weight of 1 was best on UEFA accuracy; 3 gave slightly better overall accuracy and UEFA calibration.
- [Csurilla and Csató (2026)](https://arxiv.org/html/2609.21674) found that Elo and Transfermarkt values forecast UEFA matches almost equally well, with a modest gain from combining them. The ranking of models stayed stable without second legs and final league-phase matchdays.
- [Gerken et al. (2026)](https://doi.org/10.1080/01605682.2025.2612140) studied whether Elo can compare teams that never meet. Per the abstract, it can; betting-odds input was most accurate, and keeping ratings consistent across leagues helped when data were limited. The full paper is paywalled and was not read.

**League calibration is the check worth copying.** The Glicko paper compares actual with expected points for each league's clubs in international matches. Across 142 leagues the average miss was 0.042, against 0.040 expected from luck alone. Japan's clubs still did better than forecast by about three noise levels, so a good average can hide a misplaced league.

**What remains open for this project to do better.**

- **Whole leagues.** The Glicko project's league rating is a weighted average of the top eight clubs. Opta publishes [all-club, top-ten, and top-five averages](https://theanalyst.com/articles/strongest-football-leagues-in-the-world-opta-power-rankings), which shows how much the choice matters.
- **Visible limits.** In the Glicko project's [published league file](https://github.com/andreyshelopugin/SportsRatings), 84 of 250 leagues had no international match in the last three seasons, yet 244 are marked comparable. Its test also accepts links through promotion and relegation, which this project does not treat as enough on its own.
- **Ranges.** None of the systems above was found to publish a rank range for each league. A 25 December 2026 search found two sites that publish league uncertainty. The [Beaumont Index](https://beaumontindex.com/rankings/leagues/) gives 229 leagues an 80% band and a rank range, and withholds an exact rank where the evidence is weak; its rating also uses squad strength, player moves and an optional manual correction. [Betalzer](https://betalzer.com/power-ranking/) gives 24 linked leagues margins of about 95% and ranks nine unlinked leagues only internally. Any accuracy figures are the sites' own and were not checked here.

**Reuse.** The Glicko repository is marked MIT, but its match data come from Flashscore and are shared for noncommercial research. Treat it as a reference, not an input. nfelo's code is MIT; its data sources carry their own terms.

## Confederation and FIFA rankings

### UEFA men's coefficients

Under the [men's association rules](https://www.uefa.com/nationalassociations/uefarankings/country/about/), each season's association total is the points from its entrants divided by their number, with a special denominator rule for unfilled entitled places. Wins and draws score two and one, usually half in qualifying and qualifying playoffs. League phase places and knockout progression add competition-specific bonuses. Official ratified results count; shootout kicks do not. An association's five-season coefficient sums the individual seasons and determines access. [Men's club coefficients](https://www.uefa.com/nationalassociations/uefarankings/club/about/) are a separate calculation with club-specific minimums and a floor based on the association. Two associations' entrants can score differently with equal records if they faced different competitions, reached different rounds, or played under different formats.

### AFC

Appendix 1 of the [2025 entry regulations for 2026/27](https://assets.the-afc.com/downloads/miscellaneous-regulations/AFC-Club-Competitions---Entry-Regulations-%28Edition-2025%29Apr30upd.pdf) and [2026 entry regulations for 2027/28 onwards](https://assets.the-afc.com/downloads/miscellaneous-regulations/AFC-Club-Competitions---Entry-Regulations-%28Edition-2026%29-.pdf) uses eight relevant seasons with weights 1.0 to 0.3 in steps of 0.1 and skips 2020. Starting in 2024/25, the system uses regulation-time results, with three points per win and one per draw in the main stages, plus participation bonuses and a smaller qualifying scale. For the main stages, AFC adjusts Champions League Two and Challenge League points for their maximum obtainable points relative to Elite, then applies tier factors of two-thirds and one-third. For each association, preliminary points are summed, whereas main-stage points are averaged across participating clubs in those stages. Slots are allocated using East and West rankings. The [2021 entry manual](https://assets.the-afc.com/downloads/miscellaneous-regulations/Entry-Manual-for-AFC-Club-Competition-Edition-2021.pdf) used a four-season window. Changes in the score and window mean a historical comparison must identify the rule edition as well as the year.

### Concacaf

The [2023 club method](https://www.concacaf.com/news/how-does-the-concacaf-club-ranking-system-work/) replays results since 2017 from regional competitions, domestic first divisions, and qualifying domestic cups. Its public update is `old + F × (actual − expected)`, with results 1, 0, or -1, home advantage at the club's own stadium, and example weights of 10 for the top continental competition, 5 for regional cups, and 2.5 for domestic matches. In a two-leg knockout, the round result counts for 50% and the individual matches for 25% each; individual results are taken before penalties. The explainer gives a league-wide adjustment to top-flight clubs linked to 10% of their league clubs' international gains or losses. A promoted club takes the rating slot of a relegated club. In qualifying domestic cups, some second-tier teams share a division score rather than carrying independently estimated ratings. The 2023 explainer also gives separate progression-only Club World Cup bonus rules; that document predates the 32-team format.

The [Concacaf league index](https://www.concacaf.com/rankings/league/) instead takes only international matches and computes expectations **from league scores**. The Champions Cup (Champions League in the 2023 explainer) is worth twice the regional cups. That means two clubs with very different ability can represent the same league rating in separate league-index updates. This is useful entrant evidence for MLS and Liga MX, but does not cover the domestic lower half by construction. The launch-era formula does not fully disclose the expectation curve, initialization, or historical model revisions.

### CONMEBOL

The [2026 Libertadores manual, section 2.5, printed pages 56 to 59](https://cdn.conmebol.com/wp-content/uploads/2025/12/CL-2026-Manual-de-Clubes-ESP-Jun.pdf) adds two club point totals for Libertadores and Sudamericana. For both, the latest 10 editions count at 100% down to 10%; older editions earn a separate historical coefficient with fixed points for specified achievements. Within the recent window, a Libertadores win from the group stage earns 80 base points and the title 1,000; the Sudamericana equivalents are 48 and 600. The Libertadores component also awards a recent domestic champion bonus of up to 50 per year, split when there are multiple champions. The [published 2026 table](https://www.conmebol.com/noticias/ranking-de-clubes-conmebol-2026) separates historical and performance columns and is used for draw pots. The longevity term makes it possible for a club to retain ranking strength from achievements well outside the current era. This is a seeding choice, not an estimate of the contemporary quality of an entire domestic league.

### CAF

[CAF's 2024/25 association announcement](https://www.cafonline.com/caf-champions-league/news/caf-announces-key-caf-interclub-202425-information-including-dates-member-associations-new-ranking) gives two entrants in each men's tournament to its 12 highest-ranked associations. For club seedings, the [historical draw procedure](https://www.cafonline.com/caf-champions-league/news/draw-procedures-for-interclubs-group-phase) awarded Champions League stage points from six for the winner to one for fourth in its group, and Confederation Cup points from five to 0.5, weighted 5 to 1 by recency. The [2025 CAF ranking](https://www.cafonline.com/news/egypt-s-al-ahly-top-list-of-caf-clubs-rankings-for-2025-ahead-of-interclub-draws-on-saturday) publishes club totals; the [2026/27 Confederation Cup draw](https://www.cafonline.com/caf-confederation-cup/news/explainer-draw-procedures-for-totalenergies-caf-confederation-cup-202627-preliminary-rounds) confirms a five-year ranking period but makes an earlier-results exception for Primeiro de Agosto for that draw. The old stage table shows the method family. It does not establish the precise weights in every later table or an opponent-adjusted measure of league depth.

### OFC and FIFA Club World Cup

The [2025 OFC men's Champions League entry rules](https://www.oceaniafootball.com/cms/wp-content/uploads/2025/05/Regulations-of-the-OFC-Mens-Champions-League-2025.pdf) describe qualification and domestic eligibility. The [men's OFC Pro League](https://www.oceaniafootball.com/preferred-clubs-announced-for-historic-ofc-professional-league) provides another set of direct regional matches, with different club selection rules. A comparable OFC domestic league rating was not verified.

[FIFA's men's 2025 Club World Cup qualifying ranking](https://inside.fifa.com/fifa-rankings/fifa-club-world-cup/2025) used four seasons of each confederation's premier club competition. The standard method awards three points per win, one per draw, and three per stage reached; UEFA used a specified Champions League coefficient variant. Champions, regional quotas, and a country cap with a champions exception affect selection. The 2025 tournament matches can connect confederations, but the qualifying points are separate regional totals and do not place them on a common strength scale.

## Annual awards, composites, and national teams

- **IFFHS:** An [archived 2013 explanation](https://web.archive.org/web/20210615024111/https://iffhs.com/posts/190) describes domestic league, domestic cup, and international results. It attributes the ordering to leading clubs and breaks out English and Spanish teams' cup contributions. The [2025 award](https://web.archive.org/web/20260120040227/https://iffhs.com/posts/4862) publishes another annual world table. The evidence checked does not establish the exact club inclusion rule, stage weights, denominator, or cross-confederation scaling across both years. Treat the tables as published rankings; there is no verified way here to recalculate or compare their point gaps across editions.
- **Kickalgor:** The [league index](https://www.kickalgor.com/football-leagues/) advertises half performance, roughly one-third attraction, and one-sixth reputability. Its [technical logs](https://www.kickalgor.com/the-ka-logs/) give `(3 × ICLP + 2 × FI2 + NFRI) / 6` for the international club league points, league attraction, and national reputability components respectively. The downstream measures reuse upstream continental and reputability inputs, so the headline percentages need not capture the total influence of a signal. The semiannual tables include lower divisions and extend back to 2016/17. They are examples of how a broader index evolves; historical comparison needs the component values and rule versions. A performance forecast would need a separate validation target.
- **World Football Elo Ratings:** [World Football Elo Ratings](https://eloratings.net/about) ranks men's national teams. The international competition weights and home/goal-margin adjustments inspired FootballDatabase, but the observations are national-team games. A national team's players can be dispersed across many domestic leagues. Its position cannot establish the quality of its home league or measure domestic league depth.

## What the historical comparisons actually show

### Men's UEFA annual association coefficients, 2015/16 to 2025/26

These are single-season results from three non-overlapping blocks of the [2020](https://kassiesa.net/uefa/data/method5/crank2020.html), [2021](https://kassiesa.net/uefa/data/method5/crank2021.html), and [2026](https://kassiesa.net/uefa/data/method5/crank2026.html) coefficient archives. They are entrant results under the rules of each season.

| Season | England | Spain | Germany | Italy | France |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2015/16 | 14.250 | 23.928 | 16.428 | 11.500 | 11.083 |
| 2016/17 | 14.928 | 20.142 | 14.571 | 14.250 | 14.416 |
| 2017/18 | 20.071 | 19.714 | 9.857 | 17.333 | 11.500 |
| 2018/19 | 22.642 | 19.571 | 15.214 | 12.642 | 10.583 |
| 2019/20 | 18.571 | 18.928 | 18.714 | 14.928 | 11.666 |
| 2020/21 | 24.357 | 19.500 | 15.214 | 16.285 | 7.916 |
| 2021/22 | 21.000 | 18.428 | 16.214 | 15.714 | 18.416 |
| 2022/23 | 23.000 | 16.571 | 17.125 | 22.357 | 12.583 |
| 2023/24 | 17.375 | 16.062 | 19.357 | 21.000 | 16.250 |
| 2024/25 | 29.464 | 23.892 | 18.421 | 21.875 | 17.928 |
| 2025/26 | 28.680 | 22.093 | 21.785 | 19.000 | 18.321 |

Spain led England by 9.678 points in 2015/16 and still led in the five-season total through 2019/20. England led the five-season total through 2020/21 and most individual seasons since, while Italy led these five associations in 2023/24. The Conference League began in 2021/22, and the [new men's UEFA format](https://www.uefa.com/uefachampionsleague/news/0268-12157d69ce2d-9f011c70f6fa-1000--new-format-for-champions-league-post-2024-everything-you-ne/) began in 2024/25. Compare ordering within each season before reading higher raw points across that break as football improvement. The series supports a shift in **continental entrant results** and does not show when English league-wide depth passed Spanish depth.

### Premier League versus La Liga: ten completed seasons in ClubElo

Each gap is **Premier League minus La Liga**, in Elo points, using the completed-season rosters. The all-club mean gives each of the 20 clubs an equal role in this example. The top and bottom are selected by rating, so the bottom three need not be the relegated clubs. The four summaries show what the same set of 40 club ratings says about different parts of the leagues.

| Season | Rating snapshot | All-club mean gap | Median gap | Bottom-three mean gap | Top-club gap |
| --- | --- | ---: | ---: | ---: | ---: |
| 2016/17 | 1 June 2017, archive | -26.1 | -43.5 | -10.6 | -162.7 |
| 2017/18 | 1 June 2018, archive | -15.4 | -43.3 | +26.7 | -53.6 |
| 2018/19 | 1 June 2019, archive | +31.2 | +13.7 | -29.4 | +43.9 |
| 2019/20 | 1 August 2020, archive | +14.5 | +18.2 | -17.7 | +33.4 |
| 2020/21 | 1 June 2021, archive | +57.5 | +66.0 | +18.4 | +74.7 |
| 2021/22 | 1 June 2022, archive | +47.3 | +69.9 | +3.1 | +52.0 |
| 2022/23 | 15 June 2023, archive | +90.3 | +119.4 | +47.9 | +170.8 |
| 2023/24 | 1 June 2024, archive | +50.6 | +65.4 | +3.3 | +63.0 |
| 2024/25 | [1 June 2025, ClubElo site](https://clubelo.com/2025-06-01) | +60.3 | +79.5 | +18.0 | +2.0 |
| 2025/26 | [1 June 2026, ClubElo site](https://clubelo.com/2026-06-01) | +74.7 | +91.0 | +28.3 | +26.0 |

- **2016/17 to 2018/19:** The archived all-club mean moved from a Spanish lead of 26.1 to an English lead of 31.2. In 2018/19 the English mean, median, and top club led, while Spain's bottom-three mean was 29.4 points higher. The reversal at the whole-roster level preceded a consistent English advantage at the bottom in these snapshots.
- **2019/20 to 2023/24:** England led on both the mean and median in each archived snapshot. Its bottom-three lead was much less consistent or pronounced. In 2023/24 the mean gap was 50.6 and the bottom-three gap just 3.3.
- **2024/25 and 2025/26:** The currently served ClubElo snapshots show an English mean advantage of 60.3 and then 74.7. In 2024/25 the top clubs differed by only 2.0. Each comparison reflects that season's actual membership, so increases at the bottom do not establish that the same clubs improved.

**Archive and coverage check.** The first eight rows use [Adam Gábor's pinned archive of ClubElo ratings](https://github.com/xgabora/Club-Football-Match-Data/blob/25882a58a736daf7ece3781940eac17ae1117a66/data/EloRatings.csv), joined to the `E0` and `SP1` rosters in the [companion fixture file](https://github.com/xgabora/Club-Football-Match-Data/blob/25882a58a736daf7ece3781940eac17ae1117a66/data/Matches.csv). Each league-season had 20 clubs, exactly 380 unique scored fixtures, and one rating per rostered club. The August 2020 and mid-June 2023 snapshots follow domestic seasons that ended after the normal cutoff. The last two rows use the 20 clubs shown at Level 1 on the requested date on ClubElo, with displayed integer ratings. Some older dated URLs redirected to the live page and were rejected. The last two rows are a separate source vintage: for 1 June 2025, the archive's mean across the matched La Liga roster was 1,694.8 versus 1,771.4 on the currently served page. The cause of the difference was not established, so the 2023/24 to 2024/25 change in this table is not a continuous measurement. The archive also labels its rows after 1 June 2025 as provisional reconstructions; those were excluded. These are reference ratings from one model family, not independent estimates or a project ranking.

### Men's South American entrants

[CONMEBOL's 2026 review of Brazilian and Argentine results](https://gol.conmebol.com/libertadores/es/news/brasil-26-argentina-25-palmeiras-dio-vuelta-una-ventaja-historica-en-la-conmebol-libertadores) records eight consecutive Brazilian Libertadores wins from 2019 to 2026 by four clubs: Flamengo, Palmeiras, Fluminense, and Botafogo. This documents success across more clubs than a single-club streak, while still observing only the title winners. A Brazil versus Argentina league-strength series would also need the rest of the continental draw and the domestic distributions.

## Implications for the project

The [22 December correction](PLAN.md#path-correction-22-december-2026) applies these, with an explicit league level and ranges as the core.

1. **Compare the full league roster.** Keep the top, middle, and bottom visible so a strong result in one part of the league cannot stand in for the whole league. Separately track domestic parity and audience or market strength.
2. **Keep the historical scale readable.** Compare completed-season memberships at explicit cutoffs, and track the underlying change or gap to a stable reference alongside the rank. Label format changes, promoted and relegated clubs, and changes in source or model version. Keep retrospective reconstructions separate from archived publications and prevent future matches from informing earlier as-of estimates.
3. **Check the strength of the links.** Report domestic completeness, external match count and diversity, dependence on individual clubs, and rank uncertainty separately. Compare an international-only entrant benchmark with results-based whole-league candidates. Treat prior-driven estimates as such even if mathematically precise.
4. **Test advanced data on the same dates and clubs.** A broad score-based model can be evaluated everywhere licensed results exist; xG, player inputs, and valuations can be checked on overlapping samples for added value. Changes in coverage and performance should not be conflated.
