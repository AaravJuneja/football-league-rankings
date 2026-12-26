# League-effects comparison: frozen inputs

Frozen before fitting on 14 December 2026 under the [pre-registered protocol](EXPERIMENTS.md#league-effects-versus-elo-pre-registration-14-december-2026). The primary comparison uses 6,950 input results and 201 held-out results across nine divisions. The 486 matches against clubs outside the panel enter only the specified sensitivity run.

## Fixtures and exclusions

| Primary inputs | 2024/25 | 2025/26 | Source |
| --- | ---: | ---: | --- |
| Premier League | 380 | 380 | Pinned England country text |
| Championship | 552 | 552 | Pinned England country text |
| La Liga | 380 | 380 | Pinned Spain country text |
| Segunda | 462 | 461 | Pinned Spain country text, 453 and 131 rows; Football Charts v2026.10, 9 and 330 rows |
| Bundesliga | 305 | 306 | Pinned Germany country text |
| Serie A | 379 | 380 | Pinned Italy country text |
| Ligue 1 | 305 | 305 | Pinned European country text |
| Primeira Liga | 304 | 306 | Pinned European country text |
| Eredivisie | 305 | 303 | Pinned European country text |
| EFL Cup, FA Cup, Copa del Rey | 10 + 16 + 11 | 0 | [Stage 1 manifest](EXPERIMENTS.md#stage-1-input-manifest) |
| Champions League, Europa League, Conference League | 113 + 40 + 7 | 4 + 4 + 0 | [Batch 2 ledger](PILOT.md#uefa-match-inventory), including 7 and 8 same-division fixtures |
| **Total** | **3,569** | **3,381** | |

Domestic source pins and licences are in [Batch 1](PILOT.md#inputs-and-reuse) and [Batch 2](PILOT.md#domestic-results-and-rights). All 18 regular-season schedules match the complete set of ordered home and away pairings before exclusions. Segunda fills use the unique regular-season Football Charts row for the ordered pair after collapsing identical date and score records. Of the 330 included 2025/26 fills, 156 used a different played date from the unscored OpenFootball fixture. LaLiga's [Ceuta versus Córdoba report](https://www.laliga.com/en-GB/match/temporada-2025-2026-laliga-hypermotion-ad-ceuta-fc-cordoba-cf-25) is an example of a fixture postponed before it started. Championship replacements for abandoned attempts against Portsmouth, Sheffield Wednesday, and [Ipswich](https://www.bbc.com/sport/football/articles/cy4j74ll4xwo) are counted once at the date of the full match. See [Batch 1](PILOT.md#top-two-divisions-ten-completed-seasons) for the first two sources.

| Season | Excluded regular-season fixture | Basis |
| --- | --- | --- |
| 2024/25 | Union Berlin versus Bochum | [Awarded after the interrupted 1-1](https://www.bundesliga.com/en/bundesliga/news/dfb-rules-in-favour-of-bochum-win-union-berlin-lighter-hit-player-appeal-30346) |
| 2024/25 | Montpellier versus Saint-Étienne | [Ended early, score ratified](https://ligue1.com/fr/articles/l1_article_2277-discipline-toutes-les-decisions-du-2-avril-l1-2425) |
| 2024/25 | Fiorentina versus Inter | [Resumed on 6 February](https://www.legaseriea.it/en/media/serie-a/fiorentina-vs-inter-will-be-finished-today-73176a2) |
| 2024/25 | Heracles versus Groningen | [Resumed on 28 January](https://eredivisie.nl/nieuws/heracles-almelo-fc-groningen-wordt-op-28-januari-uitgespeeld/) |
| 2024/25 | Nacional versus Benfica | [Resumed on 19 December](https://www.fpf.pt/pt/News/Todas-as-Not%C3%ADcias/Not%C3%ADcia/news/47592) |
| 2024/25 | Nacional versus Porto | [Resumed on 12 January](https://www.fcporto.pt/pt/noticias/20250108-pt-cd-nacional-fc-porto-antecipado-para-domingo) |
| 2025/26 | Ceuta versus Almería | [Stopped at half-time](https://rfef.es/sites/default/files/sanciones/Segunda_Division_J_13_0.pdf?cb=3234816e) and [completed 26 November](https://www.laliga.com/en-GB/match/temporada-2025-2026-laliga-hypermotion-ad-ceuta-fc-ud-almeria-13) |
| 2025/26 | Ajax versus Groningen | [Resumed on 2 December](https://eredivisie.nl/nieuws/ajax-fc-groningen/) |
| 2025/26 | Sparta Rotterdam versus NEC | [Resumed on 17 February](https://eredivisie.nl/nieuws/sparta-rotterdam-n-e-c-nijmegen-gestaakt-duel-dinsdagavond-uitgespeeld/) |
| 2025/26 | NAC Breda versus Heerenveen | [Completed the next day at the visitor's stadium](https://eredivisie.nl/nieuws/wedstrijd-nac-breda-sc-heerenveen-definitief-gestaakt/) |
| 2025/26 | Nantes versus Toulouse | [Ended early, score ratified](https://ligue1.com/fr/articles/l1_article_5189-discipline-toutes-les-decisions-l1-270526) |

Regular-season exclusions and published score counts are separate. The table lists confirmed exceptions found in the audit; source results and venues were only spot-checked against organizer records. Play-offs and domestic cups outside the named input and target sets are outside the denominator. The outside-club sensitivity uses 236 earlier and 250 later UEFA fixtures. Counts by pilot division are in [Batch 2](PILOT.md#direct-and-indirect-links); counts by competition (Champions League, Europa League, Conference League) are 72, 104, 60 and 78, 96, 76, respectively.

The minimum counts for the league-effect groups occur at the 1 July 2025 checkpoint and first weekly fit, before the first 2025/26 input. Minimums for England, Spain, Germany, Italy, France, Portugal, and the Netherlands are **958, 853, 305, 379, 305, 304, 305** for home advantage, including English and Spanish cups, and **932, 842, 305, 379, 305, 304, 305** for domestic draws. The UEFA home parameter has **157** nominal-home inputs and the pooled UEFA-and-cup draw parameter has **197** inputs. Counts are nondecreasing in later weekly fits. Even the largest competition removal leaves 51 nominal-home UEFA inputs and 90 pooled draw inputs.

## Holdouts

- **U: 161 UEFA fixtures, zero exclusions.** 103 Champions League, 48 Europa League, 10 Conference League. The right-hand number in each cell of the [Batch 2 matrix](PILOT.md#direct-and-indirect-links) gives the count for that league pair. The three finals are neutral and 158 fixtures use nominal home. Seven-day timing uses the local match date. There are 160 scores from fixtures ending in regulation and one extra-time final, [Paris Saint-Germain versus Arsenal](https://www.uefa.com/uefachampionsleague/match/2047742--paris-vs-arsenal/), a draw at 90 minutes. No target is a second leg that went to extra time.
- **C: 40 domestic cup fixtures, zero exclusions.** Sources are the [Batch 1 cup references](PILOT.md#links-observed-across-tiers). The 31 regulation scores, seven draws established by extra time in a one-leg tie, and two draws established by kicks without extra time are counted below. The [FA Cup semi-final](https://www.thefa.com/news/2026/apr/25/emirates-fa-cup-semi-final-20260425) is neutral at Wembley; the other 39 use nominal home. Organizer spot checks include [Wrexham versus Chelsea](https://www.thefa.com/news/2026/mar/07/emirates-fa-cup-5r-wrap-20260307) and the [start of extra time for Huesca versus Osasuna](https://www.laliga.com/en-GB/match/temporada-2025-2026-copa-del-rey-sd-huesca-ca-osasuna-5). Primera Federación holdouts remain separate.

| Competition | Counts by round | Regulation score / extra-time draw / kicks without extra time |
| --- | --- | ---: |
| FA Cup | Third 8, fourth 4, fifth 3, quarter-finals 1, semi-finals 1 | 13 / 4 / 0 |
| EFL Cup | Second 4, third 3, fourth 1 | 6 / 0 / 2 |
| Copa del Rey | Round of 32: 9, round of 16: 5, quarter-finals 1 | 12 / 3 / 0 |

## Division rosters and identities

Each season has 178 clubs. For 2025/26, use the 2024/25 roster minus the named departures plus the named entrants. Parentheses identify the other tracked division in a transfer; clubs without a parenthetical leave or enter the tracked panel. Club labels in these tables come from the pinned domestic text files.

| Division | 2024/25 regular-season roster |
| --- | --- |
| Bundesliga | 1. FC Heidenheim 1846, 1. FC Union Berlin, 1. FSV Mainz 05, Bayer 04 Leverkusen, Borussia Dortmund, Borussia Mönchengladbach, Eintracht Frankfurt, FC Augsburg, FC Bayern München, FC St. Pauli 1910, Holstein Kiel, RB Leipzig, SC Freiburg, SV Werder Bremen, TSG 1899 Hoffenheim, VfB Stuttgart, VfL Bochum 1848, VfL Wolfsburg |
| Championship | Blackburn Rovers FC, Bristol City FC, Burnley FC, Cardiff City FC, Coventry City FC, Derby County FC, Hull City AFC, Leeds United FC, Luton Town FC, Middlesbrough FC, Millwall FC, Norwich City FC, Oxford United FC, Plymouth Argyle FC, Portsmouth FC, Preston North End FC, Queens Park Rangers FC, Sheffield United FC, Sheffield Wednesday FC, Stoke City FC, Sunderland AFC, Swansea City AFC, Watford FC, West Bromwich Albion FC |
| Eredivisie | AFC Ajax, Almere City FC, AZ, FC Groningen, FC Twente '65, FC Utrecht, Feyenoord Rotterdam, Fortuna Sittard, Go Ahead Eagles, Heracles Almelo, NAC Breda, NEC, PEC Zwolle, PSV, RKC Waalwijk, SC Heerenveen, Sparta Rotterdam, Willem II Tilburg |
| La Liga | Athletic Club, CA Osasuna, CD Leganés, Club Atlético de Madrid, Deportivo Alavés, FC Barcelona, Getafe CF, Girona FC, Rayo Vallecano de Madrid, RC Celta de Vigo, RCD Espanyol de Barcelona, RCD Mallorca, Real Betis Balompié, Real Madrid CF, Real Sociedad de Fútbol, Real Valladolid CF, Sevilla FC, UD Las Palmas, Valencia CF, Villarreal CF |
| Ligue 1 | AJ Auxerre, Angers SCO, AS Monaco FC, AS Saint-Étienne, FC Nantes, Le Havre AC, Lille OSC, Montpellier HSC, OGC Nice, Olympique de Marseille, Olympique Lyonnais, Paris Saint-Germain FC, Racing Club de Lens, RC Strasbourg Alsace, Stade Brestois 29, Stade de Reims, Stade Rennais FC 1901, Toulouse FC |
| Premier League | AFC Bournemouth, Arsenal FC, Aston Villa FC, Brentford FC, Brighton & Hove Albion FC, Chelsea FC, Crystal Palace FC, Everton FC, Fulham FC, Ipswich Town FC, Leicester City FC, Liverpool FC, Manchester City FC, Manchester United FC, Newcastle United FC, Nottingham Forest FC, Southampton FC, Tottenham Hotspur FC, West Ham United FC, Wolverhampton Wanderers FC |
| Primeira Liga | AVS, Boavista FC, Casa Pia AC, CD Nacional, CD Santa Clara, CF Estrela da Amadora, FC Arouca, FC Famalicão, FC Porto, GD Estoril Praia, Gil Vicente FC, Moreirense FC, Rio Ave FC, SC Farense, Sport Lisboa e Benfica, Sporting Clube de Braga, Sporting Clube de Portugal, Vitória Guimarães |
| Segunda | Albacete, Burgos CF, CD Castellón, CD Eldense, CD Mirandés, CD Tenerife, Cádiz CF, Córdoba CF, Deportivo La Coruña, Elche CF, FC Cartagena, Granada CF, Levante UD, Málaga CF, Racing Ferrol, Racing Santander, Real Oviedo, Real Zaragoza, SD Eibar, SD Huesca, Sporting Gijón, UD Almería |
| Serie A | AC Milan, AC Monza, ACF Fiorentina, AS Roma, Atalanta BC, Bologna FC 1909, Cagliari Calcio, Como 1907, Empoli FC, FC Internazionale Milano, Genoa CFC, Hellas Verona FC, Juventus FC, Parma Calcio 1913, SS Lazio, SSC Napoli, Torino FC, US Lecce, Udinese Calcio, Venezia FC |

| Division | Departures after 2024/25 | Entrants for 2025/26 |
| --- | --- | --- |
| Bundesliga | Holstein Kiel, VfL Bochum 1848 | 1. FC Köln, Hamburger SV |
| Championship | Burnley (Premier League), Cardiff City, Leeds United (Premier League), Luton Town, Plymouth Argyle, Sunderland (Premier League) | Birmingham City, Charlton Athletic, Ipswich Town (Premier League), Leicester City (Premier League), Southampton (Premier League), Wrexham |
| Eredivisie | Almere City FC, RKC Waalwijk, Willem II Tilburg | FC Volendam, SBV Excelsior, Telstar 1963 |
| La Liga | CD Leganés (Segunda), Real Valladolid (Segunda), UD Las Palmas (Segunda) | Elche CF (Segunda), Levante UD (Segunda), Real Oviedo (Segunda) |
| Ligue 1 | AS Saint-Étienne, Montpellier HSC, Stade de Reims | FC Lorient, FC Metz, Paris FC |
| Premier League | Ipswich Town (Championship), Leicester City (Championship), Southampton (Championship) | Burnley (Championship), Leeds United (Championship), Sunderland (Championship) |
| Primeira Liga | Boavista FC, SC Farense | CD Tondela, FC Alverca |
| Segunda | CD Eldense, CD Tenerife, Elche CF (La Liga), FC Cartagena, Levante UD (La Liga), Racing Ferrol, Real Oviedo (La Liga) | AD Ceuta FC, CD Leganés (La Liga), Cultural Leonesa, FC Andorra, Real Sociedad B, Real Valladolid (La Liga), UD Las Palmas (La Liga) |
| Serie A | AC Monza, Empoli FC, Venezia FC | Cremonese, Pisa, Sassuolo |

**Join rules.** Match case-, accent-, and punctuation-normalized names within an association, using explicit alias groups for distinct forms. Drop trailing English `FC` and `AFC`, map `and` and `&` together, and resolve `AFC Bournemouth` to Bournemouth. Keep reserve suffixes, including Real Sociedad B. Changes such as `FC St. Pauli 1910` to `St. Pauli`, `RCD Espanyol de Barcelona` to `RCD Espanyol`, and `Stade Rennais FC 1901` to `Rennes` do not change identities. Join by season-specific division membership and preserve AS Monaco in Ligue 1. There are zero unresolved panel identities in the selected rows. The local map contains distinct season, division, source, club, and label records: 356 from country text, 50 from the Stage 1 manifest, 230 from the UEFA ledger including outside clubs, and 51 from the cup references. Football Charts labels are matched by explicit Segunda aliases before joining the fills.

## Bridge exclusions for sensitivity runs

| Division | Club or tied clubs | Fixtures removed |
| --- | --- | ---: |
| Bundesliga | Borussia Dortmund | 9 |
| Championship | Preston North End, Plymouth Argyle | 6 |
| Eredivisie | Feyenoord, PSV | 20 |
| La Liga | Barcelona | 12 |
| Ligue 1 | Paris Saint-Germain | 14 |
| Premier League | Arsenal | 12 |
| Primeira Liga | Benfica | 11 |
| Segunda | Almería, Elche | 4 |
| Serie A | Inter | 12 |

The three additional runs remove 107 Champions League, 39 Europa League, or 7 Conference League fixtures between different pilot divisions. All runs retain the club rosters and domestic matches.

## Checksums

Match-level inputs, target rows, and aliases from sources with unresolved reuse rights are local under `.pilot-local/method-comparison/`. The committed inventory identifies the frozen files without redistributing them.

| File | SHA-256 |
| --- | --- |
| `primary-inputs.csv` | `8cbd5967378668693e6bbe2d2e83137bbb9421c8a93fa41d195ccd5e44e56493` |
| `outside-inputs.csv` | `134c34505c83651680e427102db109e1fe186f562d3130eb94e50285f5a5e02f` |
| `target-u.csv` | `99871532dde0da3bb0e8b3dde7f1ef2a34c68115b158ecb2c127746698a35305` |
| `target-c.csv` | `4b640330f28de768e36ed020606fa82bad7e28700170cdc50b795bf0d2aee103` |
| `rosters.json` | `4c999564cc836a89cf107ecdbd35341414c16fc57e54db28f6d82346a2df1baf` |
| `aliases.json` | `87fe7cb64633b24c5561bb51d463a18ff6ddc997f0648420b1209b4b84c980c8` |
| `exclusions.json` | `0361f35d94a21193783a27d4661c76705a6b761f3571acbcc5bfd6dec10ae39b` |
| `date-changes.json` | `cff68a9c1e6eae1ef6dbf8b3a553f1c09dd9ac878640545b7a9e54e023e5b414` |

## Expanded European development freeze, 22 December 2026

This is a separate retrospective freeze for the [revised experiment](PLAN.md#revised-sequence). It covers 2020/21 to 2024/25 and leaves the two-season files above intact. It supplies fixture structure for known-answer simulation and warm-up for rolling origins; it does not contain the 2025/26 evaluation target or prospective 2026/27 results.

- **Sample:** 896 club-seasons in the nine pilot divisions. The fit sample has 17,097 regular-season domestic matches, 197 direct domestic cup ties between tracked tiers, 2,076 UEFA main-competition matches and 424 UEFA qualifying matches. UEFA games between two outside clubs remain in the network. Four awarded, two unplayed and two split-date UEFA fixtures and 15 non-regulation domestic results are recorded separately. Domestic play-offs and cup ties outside the selected cross-tier pairs are out of scope.
- **Score, identity and venue:** use the played date, 90-minute goals, competition-season rosters and verified UEFA club identities. Keep provisional home designations, confirmed alternate grounds and neutral venues separate. The [reconciliation](PILOT.md#five-season-reconciliation-and-development-freeze-22-december-2026) records the sources, corrections, ground evidence and limits. Promotion links are continuity evidence, separate from head-to-head results.
- **Qualifying sensitivity:** `fixtures-without-qualifying.csv` removes exactly 424 fixtures. That removes 36 direct matches against outside clubs and 388 outside-club versus outside-club matches in 2024/25. It leaves every earlier season and the 153 direct 2024/25 pilot-division links unchanged. Neither cut equalizes club selection across seasons.
- **Revisions:** the local manifest lists each OpenFootball path, Git revision and SHA-256, the fixed Football Charts input hash, and hashes for the crosswalk, venue and verification ledgers. The manifests and rows contain adapted data and stay local under `.pilot-local/europe-history/development-v1/`. Publication rights remain a separate gate.

| Local file | SHA-256 |
| --- | --- |
| `fixtures.csv` | `e095ebe4f4d1cbf8c3270f6a03e2784d32da86980a916056863518f26ee559fd` |
| `fixtures-without-qualifying.csv` | `fa2483a354c3276d369e81eff79c791942bc4dcb662a4528f7b0c61d48fad4ae` |
| `rosters.csv` | `ae4faee5ff854c01ea6f4930a5c4e17c6cb21295b7027cf16559bab27ad0670c` |
| `excluded.csv` | `32af43d7a3ffa8d58b59f8dee4ea499f12efa21daf1d1e1e50384d6091f0f95d` |
| `manifest.json` | `3bee7aad743a1a2e13d2ff34126696e750deb07e28cc4cee74278df2375b05a3` |

### Separate 2025/26 forecast targets

The 2025/26 export contains 3,373 regular-season matches, the 161 direct UEFA matches from holdout U, and the 40 cross-tier cup ties from holdout C. All 178 season roster entries join to the same club keys used in the five-season freeze. The join reconciles the two 2024/25 rosters club by club and keeps continuity for returning clubs, including Cremonese and Sassuolo. The target export retains the frozen home designations and outcomes without reusing the older experiment's 2025/26 training split. It excludes UEFA outside-club and same-division matches. Those results do not enter the expanded fit or the 2024/25 publication sample.

**Stage correction for the revised experiment.** Holdout U includes both legs between Nice and Benfica, on 6 and 12 August 2025. [UEFA lists both in the third qualifying round](https://www.uefa.com/uefachampionsleague/news/029b-1e3069454cdf-6efa559be902-1000--champions-league-qualifying-results-dates-how-it-worked#third-qualifying-round). The frozen schedule gets the stage right but labels the phase `main`. The loader uses `qualifying` for those legs, so the revised season-start sample has 159 direct UEFA targets and 3,572 targets overall. The legs remain available separately in the frozen schedule. The file hashes and the earlier verdict are unchanged.

The schedule and the outcomes are separate files. This allows the simulation and forecast code to read the realized fixture network without using target results. The retrospective schedule contains who qualified and advanced, and uses the final played dates and classifications. It cannot establish prospective performance. Data remain local under `.pilot-local/europe-history/development-targets-2025-v1/`.

Run `python3 -m model.inputs` from the checkout to check both pinned manifests and list the four season-start splits. The loader verifies the roster and fixture files it uses. It selects the historical fixture structure from `fixtures.csv` and never opens the separate 2025/26 `outcomes.csv`. The command omits qualifiers from training; the split function can include them for the designated sensitivity check.

| Local file | SHA-256 |
| --- | --- |
| `schedule.csv` | `dce7ee77fd50648009adde83c5ee7da10ffab56911e8565d408333b3882b3479` |
| `outcomes.csv` | `2d0cffc926884a8f4606f85abb04a6c9e303959c552ea64c643204d21868eb13` |
| `rosters.csv` | `faf9f7bd5f754c1e0232b13def1e6680107bfb0a78ec40976d8d0359717c87c3` |
| `manifest.json` | `15ae426890f2fa5706f1b6c09962ef398347280890d1dbc1e370b91b415fb1fc` |

## Input corrections, 25 December 2026

A [source recheck](PILOT.md#later-domestic-source-audit-25-december-2026) found errors in the frozen files. The files and hashes above are unchanged. The corrected copies are local and follow the [revised eligibility rule](EXPERIMENTS.md#s0-input-amendment-25-december-2026): a match counts once, on the day it finished, if regulation time was played to the end, even across two dates.

| Frozen file set | Correction | Corrected copy |
| --- | --- | --- |
| Five-season history, `development-v1` | Exclude Alcorcón versus Zaragoza (2020/21) and Bochum versus Mönchengladbach (2021/22). Restore the 13 split matches below. Move Zaragoza versus Andorra to 20 January 2024. | `development-v3`: 19,805 fixtures, 19,381 without qualifying, 12 exclusions |
| 2025/26 targets, `development-targets-2025-v1` | Add the four split matches below. Move Sporting Gijón versus Leganés to [2 March 2026](https://www.cdleganes.com/lega-earns-a-point-at-el-molinon-0-0), when it finished, and Cádiz versus Almería to [8 February 2026](https://www.laliga.com/partido/temporada-2025-2026-laliga-hypermotion-cadiz-cf-ud-almeria-25). Record [Moreirense versus AVS](https://resultados.fpf.pt/Match/GetMatchInformation?matchId=2346667) and [Casa Pia versus Rio Ave](https://resultados.fpf.pt/Match/GetMatchInformation?matchId=2346673) as draws. | `development-targets-2025-v4`: 3,578 fixtures, 3,377 of them domestic |

**Split matches restored to the history, with the date each finished**

| Season | Matches |
| --- | --- |
| 2020/21 | Paris Saint-Germain versus İstanbul Başakşehir ([9 December 2020](https://www.uefa.com/news-media/news/0264-110c3247d6b4-6187b8a7e84f-1000--uefa-statement-paris-saint-germain-vs-istanbul-basaksehir/)) |
| 2021/22 | Vitesse versus Sparta Rotterdam (19 April 2022) |
| 2022/23 | Slovácko versus Köln ([28 October 2022](https://www.srf.ch/sport/fussball/internationale-ligen/internationale-fussball-news-einen-tag-nach-nebel-abbruch-koeln-feiert-spaeten-sieg)); Groningen versus NEC (25 April 2023); Groningen versus Ajax (16 May 2023) |
| 2023/24 | Ajax versus Feyenoord (27 September 2023); AZ versus NEC and RKC versus Ajax (both 6 December 2023); Udinese versus Roma (25 April 2024) |
| 2024/25 | Nacional versus Benfica (19 December 2024); Nacional versus Porto (12 January 2025); Heracles versus Groningen (28 January 2025); Fiorentina versus Inter (6 February 2025) |

Sources for the domestic matches are in the [season references](PILOT.md#regular-season-fixtures) and the [exclusions table](#fixtures-and-exclusions).

Granada versus Athletic Club (11 December 2023) and [Santa Clara versus Benfica](https://www.slbenfica.pt/en-us/agora/noticias/2021/01/03/direto-futebol-jogo-santa-clara-benfica-12-jornada-liga-nos) (4 January 2021) were also split. Both were already in the freeze and stay in.

**Split matches added to the 2025/26 targets:** Ceuta versus Almería (26 November 2025), Ajax versus Groningen (2 December 2025), Sparta Rotterdam versus NEC (17 February 2026), and NAC Breda versus Heerenveen (11 May 2026). Sources are in the [exclusions table](#fixtures-and-exclusions). NAC stays the home side because about 82 of the 90 minutes were played in Breda. Nantes versus Toulouse never finished and stays out.

- **Rosters** are byte-identical in both corrected sets. Without the two qualifying legs, the 2025/26 season-start sample has 3,576 targets.
- **Two-season comparison:** its frozen `primary-inputs.csv` contains the same 2025/26 date and outcome errors. It keeps the single-sitting rule, under which Sporting Gijón versus Leganés is excluded. A [replay with those corrections](EXPERIMENTS.md#input-correction-check-25-december-2026) leaves the verdict unchanged.
- **Simulation network:** the history changes alter the fixtures used by S0, so S0 was repeated on the corrected network. It [passed](EXPERIMENTS.md#s0-input-amendment-25-december-2026), and so did S2 and S3. All three were run [once more](EXPERIMENTS.md#identity-amendment-26-december-2026) after the identity correction below.
- **Superseded copies:** the local `development-v2` and `development-targets-2025-v2` and `v3` were never used in a formal run.

| Corrected manifest | SHA-256 |
| --- | --- |
| `development-v3/manifest.json` | `7635b52ab31759182a53459334e409d32a4d5fd458549e662be2fc1ec6b49217` |
| `development-targets-2025-v4/manifest.json` | `dfcc1bfcb74995d9809e05ca1f7035123486ac1ccfd31ebfa51fa38ae57a6f20` |

## Identity correction, 26 December 2026

A check of the 1 July rosters found two clubs with two identifiers each. The freeze kept OpenFootball's renamed labels as separate clubs. The files above are unchanged. The corrected copies are local and keep the later identifier, which the 2025/26 targets already use.

| Club | Earlier identifier, now joined | Identifier kept | Rows changed |
| --- | --- | --- | --- |
| Strasbourg | `FRA:rcstrasbourg`, 2020/21 to 2022/23 | `FRA:rcstrasbourgalsace` | 3 roster rows, 114 matches |
| Estoril | `POR:gdestoril`, 2021/22 and 2022/23 | `POR:estorilpraia` | 2 roster rows, 68 matches |

- **Checked for others:** clubs keep one identifier through all 30 promotions and 30 relegations between the tracked English and Spanish divisions. Every UEFA club ID maps to one club. A search for similar names within each country, and for clubs that leave a division as a namesake arrives, found no further split.
- **Unchanged:** match count, dates, scores, divisions, row order and labels. `development-targets-2025-v5` has the same three data files as `v4`. Only its manifest changes, to point at the new history.
- **Finished work:** the two-season comparison uses a separate map with one identifier per club, so it is not affected.

| Corrected manifest | SHA-256 |
| --- | --- |
| `development-v4/manifest.json` | `48cef0ce99a97557b22f523657024de787243f2597f621ac624e6f0fe67de387` |
| `development-targets-2025-v5/manifest.json` | `44cb77447e243eb83a2c2b8394d6820a7094ebcee10c2f16f7a7c69d647fbffc` |
