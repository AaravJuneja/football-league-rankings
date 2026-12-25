# Phase 1 findings: Global domestic football league strength

**Evidence checked through 14 December 2026.** The main European case study uses completed 2024/25 seasons. Later sources are dated. Counts described as inspections are from public records; coverage, plans, refresh claims, and advertised limits are provider statements unless identified otherwise. Phase 1 did not include an authenticated paid-feed audit, multi-provider latency measurement, executed contract review, or worldwide completeness census.

## A. Executive summary

- **Final scores are the most widely obtainable input.** The broadest documented public historical file found contains 1,237,935 matches from 207 top flights and 20 international tournaments through 2023. Other files add recent scores and lower divisions. A fixture listing does not establish that all final scores are present.
- **External evidence sets the limit on comparability.** Domestic results estimate differences within a league. Cross-league matches and cross-tier cups connect groups. Clubs changing division add continuity, which cannot place a division alone. Ratings may still rely heavily on one club or one tournament even when the graph is connected.
- **League depth matters.** The strongest Spanish and English clubs were nearly level in one dated club-rating snapshot. England led much more clearly at the median. Different measures of league strength therefore give different answers.
- **Advanced data is uneven.** xG, player minutes, and transfers are relevant where defined consistently. Making those fields universal requirements would exclude leagues with otherwise useful results.
- **No-billing hosting is credible for a public site and bounded updates.** Full global backfills, continuous in-play updates, and frequent statistical refits are separate, unmeasured workloads.

## B. Football data provider landscape

[DATA.md](DATA.md#commercial-and-freemium-providers) compares API-Football, Sportmonks, Sportradar, Opta, Data Sports Group, Goalserve, Hudl, FootyStats, football-data.org, and other alternatives. Schedules, live scores, and event detail have different coverage and access even within the same provider. The shortlist must be compared by the same competition, season, and field, with separate checks for archive, display, source-mixing, and derived-rating rights.

## C. Data coverage assessment

[Public record checks](DATA.md#competition-season-checks) cover men's competitions in Europe, South America, Africa, Asia, and Oceania. A first audit of tens of carefully chosen leagues is realistic. There is no verified count for how many worldwide simultaneously have complete current scores, sufficient external links, and permission for public use. FIFA's [2023 survey](https://inside.fifa.com/news/fifa-publishes-professional-football-report-2023) covers 211 member associations and reports men's professional clubs in 135 countries. It is useful for defining a search universe, not a denominator for match coverage.

## D. Existing ranking systems

UEFA, AFC, Concacaf, CONMEBOL, and CAF publish regional entrant or club measures with different rules and objectives. Opta is the closest published global analogue. ClubElo and Euro Club Index illustrate club-based approaches; FootballDatabase, World Club Ratings, IFFHS, Kickalgor, and the archived SPI offer further comparisons. See [what each system measures](METHODOLOGY.md#existing-ranking-systems). Their numeric scales are not interchangeable.

The [provider-by-provider audit](RANKING-SYSTEMS.md) documents the calculations, inputs, publication limits, and what could be replayed. Its [historical comparisons](RANKING-SYSTEMS.md#what-the-historical-comparisons-actually-show) include eleven seasons of UEFA entrant coefficients, ten seasons of Premier League versus La Liga ratings with a source break, and South American title history.

## E. Academic research review

The papers reviewed support simple results-based benchmarks, time-varying strength, explicit treatment of draws and home advantage, and uncertainty that reflects the match network. They do not establish a universally preferred football ranking model. In [Ley et al.](https://arxiv.org/html/1705.09575#S4), the best bivariate and independent Poisson models scored 0.1953 and 0.1954 on ranked probability score in the Premier League sample. The sample skipped the first five rounds, when newly promoted clubs were especially difficult to rate. The [literature and its limits](METHODOLOGY.md#research-evidence) inform the separate domestic and cross-league evaluations.

## F. La Liga case study

The [ClubElo snapshot dated 1 June 2025](https://clubelo.com/2025-06-01) uses the completed 2024/25 top-flight club lists, including relegated clubs. These are calculations from the historic snapshot currently served, not a preserved copy of what visitors saw on that date. The lowest three are selected by rating, not league finish.

| League | Clubs | Highest Elo | Median Elo | Mean of lowest three | Lowest Elo |
| --- | ---: | ---: | ---: | ---: | ---: |
| Premier League | 20 | 2,002 | 1,825.5 | 1,657.3 | 1,626 |
| La Liga | 20 | 2,000 | 1,746.0 | 1,639.3 | 1,579 |
| Bundesliga | 18 | 1,971 | 1,736.0 | 1,636.7 | 1,623 |
| Serie A | 20 | 1,947 | 1,696.0 | 1,598.3 | 1,579 |
| Ligue 1 | 18 | 1,976 | 1,714.0 | 1,576.0 | 1,556 |
| Primeira Liga | 18 | 1,852 | 1,542.5 | 1,441.3 | 1,431 |
| Eredivisie | 18 | 1,823 | 1,522.0 | 1,402.7 | 1,393 |

England's lead was **79.5 Elo at the median** and **18.0 across the lowest three**. Tottenham and Bournemouth bracketed England's median; Valencia and Girona bracketed Spain's. Mallorca finished tenth on 48 points, while Leganés went down with 40, one behind Sevilla. The relegated clubs averaged 0.77 domestic points per match in [Spain](https://fbref.com/en/comps/12/2024-2025/2024-2025-La-Liga-Stats) versus 0.52 in [England](https://www.premierleague.com/en/tables/premier-league/2024-25). Those figures describe the survival races, not head-to-head ability across leagues.

Spain had strong but mixed results among its entrants: Madrid eliminated [Manchester City 6-3 on aggregate](https://www.uefa.com/uefachampionsleague/match/2044482--real-madrid-vs-man-city/) and lost to [Arsenal 5-1](https://www.uefa.com/uefachampionsleague/match/2044855--real-madrid-vs-arsenal/); Barcelona lost [7-6 to Inter](https://www.uefa.com/uefachampionsleague/match/2044859--inter-vs-barcelona/) in the semifinal; Betis lost the Conference League final [4-1 to Chelsea](https://www.uefa.com/uefaconferenceleague/match/2044464--real-betis-vs-chelsea/). Domestic cups reach further down: fourth-tier Pontevedra beat [Villarreal 1-0](https://rfef.es/es/noticias/ya-se-conoce-los-28-clubes-clasificados) and [Mallorca 3-0](https://rfef.es/en/noticias/pontevedra-rayo-vallecano-and-getafe-go-through). Cup selection, home advantage, and rotation limit the inference.

[LaLiga's adjusted audiovisual distributions](https://assets.laliga.com/assets/2025/12/22/xlarge/57100a8fe4a08ddda87e963ff425eb5c.jpeg) list €157.92m for Madrid, €156.45m for Barcelona, €108.17m for Atlético, and €39.93m for Leganés. [Deloitte](https://www.deloitte.com/uk/en/services/consulting/research/annual-review-of-football-finance-europe-premier-league.html) estimates Madrid and Barcelona at about 52% of all La Liga club revenue. League averages conceal that concentration. Player development and style are separate dimensions: [Opta](https://theanalyst.com/articles/young-players-european-leagues-clubs-stats) reports 11.5% of minutes for players aged 21 or younger in 2024/25, [CIES](https://football-observatory.com/IMG/sites/b5wp/2025/wp518/en/) counted 76 Barcelona-trained players active in its 49-league sample, and [Getafe's direct play](https://theanalyst.com/articles/getafe-jose-bordalas-tactics-la-liga) illustrates variation within Spain.

## G. Major league comparisons

| Association | UEFA 2024/25 coefficient | UEFA 2025/26 coefficient | Deloitte 2024/25 club revenue |
| --- | ---: | ---: | ---: |
| England | 29.464 | 28.680 | €8.10bn |
| Spain | 23.892 | 22.093 | €4.11bn |
| Germany | 18.421 | 21.785 | €4.25bn |
| Italy | 21.875 | 19.000 | €3.01bn |
| France | 17.928 | 18.321 | €2.16bn |
| Portugal | 16.250 | 20.500 | |
| Netherlands | 15.250 | 9.979 | |

Sources: [UEFA 2024/25](https://www.uefa.com/uefachampionsleague/news/0297-1d507af6baee-830bfe269d09-1000--2025-26-uefa-champions-league-newcastle-and-villarreal-se/), [UEFA 2025/26](https://www.uefa.com/uefachampionsleague/news/02a2-1fdbe9a25733-8d37ff5f9226-1000--2026-27-uefa-champions-league-liverpool-and-real-betis-se/), [entrant reconciliation](https://kassiesa.net/uefa/data/method5/ccoef2026.html), [Deloitte 2026, chart 2](https://www.deloitte.com/content/dam/assets-shared/docs/industries/financial-services/2026/deloitte-annual-review-of-football-finance-2026.pdf). Both UEFA columns are single seasons; the [five-season figure through 2025/26](https://kassiesa.net/uefa/data/method5/crank2026.html) puts Italy at 99.946 and Spain at 97.046.

- Manchester United finished 15th domestically and beat Athletic Club [7-1 on aggregate](https://www.uefa.com/uefaeuropaleague/match/2044835--man-utd-vs-athletic-club/); 17th-place Tottenham won the [Europa League](https://www.uefa.com/uefaeuropaleague/news/0290-1bbed698826a-30134da51557-1000--europa-league-all-the-2024-25-results/). Their European evidence broadens the sample past the strongest English finishers, but it says little directly about promoted clubs.
- Spain, Germany, and Italy change order by measure. Germany was ten Elo points behind Spain at the median in the June snapshot and 0.308 behind in its later annual UEFA coefficient. Italy had eight clubs at 1,800 Elo or above to Spain's five, despite a lower median. [PSG beat Inter 5-0](https://www.uefa.com/uefachampionsleague/match/2044466--paris-vs-inter/) in the final even though Ligue 1 had a much lower median than England.
- Benfica [beat Atlético 4-0](https://www.uefa.com/uefachampionsleague/match/2041946--benfica-vs-atleti/) and PSV eliminated [Juventus 4-3](https://www.uefa.com/uefachampionsleague/match/2044483--psv-vs-juventus/). Leading clubs in Portugal and the Netherlands overlap with strong clubs elsewhere even though their domestic medians were lower. [Academy output](https://football-observatory.com/IMG/sites/b5wp/2025/wp518/en/) and [transfer balances](https://football-observatory.com/IMG/sites/b5wp/2025/wp533/en) capture their development and export role.
- [Opta's 11 June 2025 league comparison](https://theanalyst.com/articles/strongest-leagues-in-the-world-opta-power-rankings-june-2025) used incoming 2025/26 rosters with one Spanish club still undecided. It gave England 92.6, Spain and Italy 87.0, Germany 86.3, and France 85.5. Brazil was above the Netherlands on the all-club mean, and the Netherlands was above Brazil for the top ten. MLS was 12th and Saudi Arabia 29th across all clubs; Saudi Arabia rose to 17th on a top-ten measure. These are dated model outputs.

## H. Global comparison problem

Match models built on strength differences cannot independently position disconnected components. [METHODOLOGY.md](METHODOLOGY.md#how-leagues-are-connected) records the main links and their limitations. The 2025 men's Club World Cup, 2025 Leagues Cup, and AFC regional competitions provide actual cross-league observations, but venue, qualification, geography, and club selection constrain interpretation.

## I. Potential ranking methodologies

Compare a coefficient benchmark, Elo or Glicko-style results models, draw-aware pairwise models, score models, and a dynamic hierarchical alternative on common evidence. Evaluate player and xG features on matched samples. Keep the mean, median, upper and lower ends, and competitive balance distinct. The [candidate methods](METHODOLOGY.md#candidate-methods) and [evaluation](METHODOLOGY.md#evaluation) remain open; Phase 1 sets no weights or fixed ranking thresholds.

## J. Live ranking considerations

Confirmed post-match updates can cover more leagues than in-play updates. Keep match confirmation, retrieval time, publication time, and last external anchor distinct. Document changes from corrections, membership changes, and model revisions. An in-play feature would require its own match-state model and coverage validation. See [freshness and revision policies](METHODOLOGY.md#freshness-and-revisions).

## K. Data quality and reliability

Italy's 2024/25 file in the OpenFootball JSON export has 380 fixtures and 370 final scores; the pinned country text has all 380. The [official Bundesliga table](https://www.bundesliga.com/en/bundesliga/table/2024-2025) also records a different form of discrepancy: Union Berlin and Bochum played to 1-1, and the result was entered in the table as an awarded 0-2. [OpenFootball](https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/de.1.json) preserves the awarded flag. Compare completeness, score semantics, identity, revisions, source independence, and rights separately. See the [audit criteria](DATA.md#quality-and-rights-audit).

## L. Recommended data strategy

[Ten sourcing assessments](DATA.md#ten-sourcing-assessments) distinguish broadest, free, open-source combination, paid combination, historical, live, advanced, player/squad, lower-division, and non-European options. The highest-value evidence is a competition-season entitlement list reconciled to real records and supported by explicit rights for the intended use.

## M. GitHub and open-source discoveries

The [dataset inventory](DATA.md#open-data-repositories) records versions, observed files, licences, and failure cases. Local sources add meaningful coverage that global catalogues obscure. Open code does not make associated data open. The [documentation plan](PLAN.md#public-github-documentation) describes what will make the intended public project auditable.

## N. Cloudflare Workers considerations and other no-billing options

[HOSTING.md](HOSTING.md) compares Cloudflare Free and other free hosts, databases, schedulers, and local tooling. Static publishing, final-result checks, and full statistical fitting have different limits. A no-billing public site is realistic at bounded scope; the capacity for a worldwide refresh or full refit has not been measured.

## O. Unresolved questions

The remaining questions are the eligible league universe, the headline definition of strength beyond the [first release](PLAN.md#first-release), where it is settled, how rankings respond to removing key links, downstream publishing rights, achievable freshness, the value of advanced features, and which workloads fit no-billing limits. [PLAN.md](PLAN.md) ties each to a piece of evidence and a decision gate.

## P. Final research conclusions

The evidence supports a broad league-strength ranking that exposes the difference between domestic completeness and external anchoring. Use observed results to compare club distributions, explain the strength of each cross-league connection, and withhold precise world positions where the data are insufficient. Provider, methodology, and hosting decisions should follow the coverage, rights, validation, and workload evidence.
