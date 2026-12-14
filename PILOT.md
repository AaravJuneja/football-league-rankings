# Pilot coverage and rights inventory

The [research plan](PLAN.md#pilot-before-the-full-audit) defines four batches. **Checked** means the stated claim was reconciled with an organizer or independent record. **Partial** means some evidence is in hand, with the limits stated. **Not found** means a search did not locate the specified open input. **Not checked** means the check has yet to be run. These are audit statuses, separate from the [publication states](DESIGN.md#interface-vocabulary).

## Batch 1: England and Spain, 14 December 2026

**Inventory closed.** The four top-two divisions have a candidate input for every regular season from 2016/17 to 2025/26. The two Primera Federación groups have candidate inputs for both target seasons. The strongest open cup inventory is 2024/25. Organizer records corroborate formats and specific results or corrections as cited; this was not a match-by-match reconciliation against every organizer. No league positions have been estimated.

### Inputs and reuse

| Input | Licence and role |
| --- | --- |
| OpenFootball [England](https://github.com/openfootball/england/tree/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34) and [Spain](https://github.com/openfootball/espana/tree/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd) | **Checked:** each repository publishes its data under CC0 1.0. No share-alike condition in that licence. The season directories contain the cited Football.TXT files. Upstream rights were not checked row by row. |
| OpenFootball [football.json](https://github.com/openfootball/football.json/tree/3b8066e9c5825a84536185b8f11482cee3c7cb97) | **Checked:** CC0 1.0 export of Football.TXT, with its own gaps and older snapshots. Use it to inspect fields and versions, not as independent corroboration. |
| [Football Charts v2026.10](https://doi.org/10.5281/zenodo.23348754) | **Checked:** the bulk file is marked CC BY 4.0. Credit Football Charts, link the licence, and note changes when sharing adapted rows. The licence has no share-alike requirement. The publisher says it compiles public sources; row-level upstream rights and independence from OpenFootball were not established. The separately marketed API is outside this check. |
| Organizer and public reference records | **Partial:** used to verify formats, identities, and selected match outcomes. Karel Stokkermans's [RSSSF England 2025/26](https://www.rsssf.org/tablese/eng2026.html) permits copying that document with acknowledgment; no separate grant for a normalized feed and its derivatives was established. The [2025/26 Copa del Rey season article](https://en.wikipedia.org/wiki/2025%E2%80%9326_Copa_del_Rey) is a secondary verification source; its [site terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) address attribution and share-alike for reused article text. The public checks below do not redistribute either source's fixture file. ClubElo remains a local benchmark, separate from these match inputs. |

### Top two divisions: ten completed seasons

The cells count unique ordered home and away pairs with a numeric score, from the pinned country files unless noted. The denominator is the double round-robin schedule: 380 for 20 clubs, 552 for 24, and 462 for 22. The roster size and full pair set matched every regular-season file, even where listed fixtures lacked scores. Administrative awards are included in the scored count and identified separately. **Partial** applies throughout: the pair count was checked against the format, but the official score of every fixture was not independently reconciled. Play-offs are kept separate.

| Season | Premier League | Championship | La Liga | Segunda | Championship play-offs | Segunda play-offs |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 2016/17 | 380/380 | 552/552 | 380/380 | 462/462 | **Not found** in pinned file, 0/5 | **Not found** in pinned file, 0/6 |
| 2017/18 | 380/380 | 552/552 | 380/380 | 462/462 | **Not found** in pinned file, 0/5 | **Not found** in pinned file, 0/6 |
| 2018/19 | 380/380 | 552/552, 1 award | 380/380 | 462/462, 21 awards | **Not found** in pinned file, 0/5 | **Not found** in pinned file, 0/6 |
| 2019/20 | 380/380 | 552/552 | 380/380 | 462/462 | **Not found** in pinned file, 0/5 | **Not found** in pinned file, 0/6 |
| 2020/21 | 380/380 | 552/552 | 380/380 | 462/462 | **Not found** in pinned file, 0/5 | **Not found** in pinned file, 0/6 |
| 2021/22 | 380/380 | 552/552 | 380/380 | 462/462 | **Partial**, 5/5 | **Not found** in pinned file, 0/6 |
| 2022/23 | 380/380 | 552/552 | 380/380 | 462/462 | **Partial**, 5/5 | **Not found** in pinned file, 0/6 |
| 2023/24 | 380/380 | 552/552 | 380/380 | 462/462 | **Partial**, 5/5 | **Not found** in inspected files, 0/6 |
| 2024/25 | 380/380 | 552/552 | 380/380 | 453/462 OpenFootball; 462/462 Football Charts | **Partial**, 5/5 | **Partial**, 0/6 open rows; organizer results located |
| 2025/26 | 380/380 | 552/552 | 380/380 | 131/462 OpenFootball; 462/462 Football Charts | **Partial**, 5/5 played; one semi-final winner was expelled | **Partial**, 6/6 Football Charts; regulation and extra time require separation |

- **Expected fixture counts.** [OpenFootball's England scope](https://github.com/openfootball/england/tree/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34) documents 20 and 24 clubs, and the [EFL regulations](https://images.gc.eflservices.co.uk/526ac020-67b3-11f0-9ba4-015464ec39cd.pdf) describe its league schedule and play-off format. The [EFL finals archive](https://www.efl.com/competitions/sky-bet-play-offs/about-the-play-offs/championship-play-off-finals/) independently identifies all ten finals. [LaLiga's calendar](https://www.laliga.com/en-GB/news/discover-the-complete-laliga-hypermotion-2025-26-calendar) sets 42 Segunda matchdays and [its play-off account](https://www.laliga.com/noticias/ascensos-primera-division-24-25) explains the two-legged semi-finals and final.
- **Awards.** [Brentford confirms](https://www.brentfordfc.com/en/news/bolton-wanderers-v-brentford-update_390178) that the 2018/19 Bolton fixture was never played and was awarded 0-1. In 2018/19 Segunda the pinned file marks 21 Reus results as awarded; [Málaga's report](https://www.malagacf.com/en/news/kilometre-39-a-win-without-playing) confirms one award and the underlying expulsion. These seasons contain 551 and 441 scored fixtures, respectively, after excluding the identified awards. A result that counted in the standings does not supply an on-pitch score.
- **Format and export gaps.** The JSON export has no Championship file in 2016/17 or 2017/18 and no Segunda file from 2021/22 to 2023/24. The pinned country text contains all five of those regular seasons. In 2025/26 the JSON has only 353/380 Premier League, 518/552 Championship, and 365/380 La Liga regular-time scores against the full text files. In 2024/25 the nine Segunda blanks are in [matchday 42](https://www.laliga.com/en-GB/laliga-hypermotion/results/2024-25/gameweek-42); the Football Charts candidate has all 462 pairs. For 2025/26, the organizer's [final round](https://www.laliga.com/en-GB/laliga-hypermotion/results/2025-26/gameweek-42) has all 11 results while the text archive has none in that round.
- **Duplicates and fixture stages.** Football Charts has 509 Segunda rows for 2025/26. After treating `Dep. A Coruna` and `Dep. La Coruna` as the same club, 41 regular-season rows duplicate the same pair, date and score. The remaining 462 regular-season results and six June play-off results match the stage counts. The CSV has no stage or result-status column. For the Championship that year, it carries 558 rows: 552 regular results, four play-off rows and two abandoned attempts listed with scores. The later matches replace the abandoned [Charlton versus Portsmouth](https://www.cafc.co.uk/news/new-date-set-portsmouth-fixture) and [Blackburn versus Sheffield Wednesday](https://www.bbc.com/sport/football/articles/cm28xex4p42o) attempts. OpenFootball includes the missing Southampton versus Middlesbrough semi-final leg. The [EFL's final ruling](https://www.efl.com/news/2026/may/20/efl-statement--southampton-football-club/) changed who advanced; preserve that separately from the played result.
- **Score fields and dates.** Every counted scored row has a nonnegative integer score. OpenFootball's JSON records half-time separately when present and can explicitly separate 90 minutes, extra time and kicks in play-offs. In 2024/25, the Premier League and La Liga JSON have 364/380 and 359/380 half-time values, respectively. Football Charts reports `ft_result` and `ht_result`, without separate extra-time, shootout, or administrative scores. LaLiga's [2024/25 play-off report](https://www.laliga.com/en-US/news/real-oviedo-secure-a-historic-promotion) illustrates a 2-1 regulation score and a 3-1 score after extra time in the same match. Keep dates from the actual match, including rescheduled fixtures, rather than inferring them from matchday numbers.

### Primera Federación and domestic cups

| Competition | Season | Expected and scored | Identity or score-semantic check |
| --- | --- | --- | --- |
| Primera Federación Group 1 | 2024/25 | **Partial:** 380/380 regular; 20 clubs | Football Charts `primera1`, unique ordered pairs; [RFEF calendars](https://rfef.es/es/noticias/definidos-los-calendarios-completos-en-primera-federacion) verify group structure. Reserve teams stay distinct. |
| Primera Federación Group 2 | 2024/25 | **Partial:** 380/380 regular; 20 clubs | Football Charts `primera2`, unique ordered pairs; same organizer check. |
| Primera Federación Group 1 | 2025/26 | **Partial:** 398 rows, 380/380 after deduplication; 20 clubs | `AD Merida` and `Merida AD` appear on the same date against the same opponent with the same score 18 times. The [official group calendar](https://rfef.es/sites/default/files/2025-07/Calendario_Primera_Federacion_G1_2025-2026.pdf) identifies one AD Mérida team. |
| Primera Federación Group 2 | 2025/26 | **Partial:** 380/380 regular; 20 clubs | Football Charts `primera2`, unique ordered pairs; [RFEF rules and final-round results](https://rfef.es/es/noticias/resumenes-punto-y-final-la-temporada-regular-de-primera-federacion) identify teams including Sevilla Atlético and Atlético Madrileño as distinct from the senior first teams. |
| Primera Federación promotion play-offs | 2024/25 and 2025/26 | **Partial:** 12 legs per season expected, no verified open play-off input in the inspected group files | RFEF [2024/25 first-round draw](https://rfef.es/es/noticias/fijado-el-calendario-y-los-horarios-de-los-playoffs-de-ascenso-de-primera-federacion), [2025/26 semi-finals](https://rfef.es/es/noticias/horarios-y-televisiones-de-las-semifinales-de-los-playoffs-de-ascenso-segunda-division) and [finals](https://rfef.es/es/noticias/horarios-y-televisiones-de-las-finales-de-los-playoffs-de-ascenso-segunda-division) set four two-leg ties then two two-leg ties. Cross-group evidence is separate from regular-season coverage. |
| FA Cup proper | 2024/25 | **Partial:** OpenFootball 123/123 as scheduled by format, no qualifying rounds included | [FA format](https://thefa.com/news/2024/apr/18/emirates-fa-cup-format-calendar-update-increased-premier-league-grassroots-funding-20241804) has no replays from first round proper. Text includes extra time and shootouts; verify the 90-minute field independently. |
| FA Cup proper | 2025/26 | **Partial:** 123/123 scored in RSSSF; equivalent open bulk file not found | [FA archive](https://thefa.com/competitions/thefacup/results-archive) corroborates the final. The lower-tier qualifying denominator is not checked. |
| EFL Cup | 2024/25 | **Partial:** OpenFootball 93/93 as scheduled by format | 92 entrants and a two-legged semi-final round. Shootouts annotated in the pinned text; regulated score and venue checks remain partial. |
| EFL Cup | 2025/26 | **Partial:** 93/93 scored in RSSSF; equivalent open bulk file not found | [EFL format](https://www.efl.com/news/2025/june/12/carabao-cup-format-confirmed-for-2025-26-season/) adds two preliminary matches within the 92-entrant tournament. Check archive extra-time labels against cup rules. |
| Copa del Rey | 2024/25 | **Partial:** OpenFootball 126/126 as scheduled by format, including the ten preliminary matches | One extra leg in each semi-final. The text marks shootout and extra-time scores; the first numeric score can be a shootout, and the 90-minute score needs separate extraction. |
| Copa del Rey | 2025/26 | **Partial:** 137/137 scored in the public season article; equivalent open bulk file not found | RFEF documents [126 entrants](https://rfef.es/es/noticias/no-pierdas-detalle-de-la-gran-final-con-el-dosier-oficial-de-la-copa), [ten two-leg preliminary ties](https://rfef.es/es/noticias/el-sueno-para-los-20-equipos-de-la-previa-ya-tiene-horarios), and [two two-leg semi-finals](https://rfef.es/es/noticias/definida-la-ruta-con-destino-sevilla). Organizer scores checked on selected links. |

### Links observed across tiers

**Partial.** Joined both clubs in each 2024/25 OpenFootball cup match to the corresponding regular-season rosters. For England, ignored inconsistent trailing `FC` and `AFC` where the remaining names matched uniquely. For Spain, matched short forms such as `RC Celta` to `RC Celta de Vigo` and `SD Ponferradina` to `Ponferradina`. Reserve suffixes remained part of the identity. Counts are matches between the listed tiers, not all cup matches or a judgment of rankability.

| Cup, 2024/25 | Direct links observed |
| --- | --- |
| FA Cup proper | 16 Premier League versus Championship matches |
| EFL Cup | 10 Premier League versus Championship matches |
| Copa del Rey | 11 La Liga versus Segunda; 6 La Liga versus Primera Federación (4 Group 1, 2 Group 2); 9 Segunda versus Primera Federación (7 Group 1, 2 Group 2). The 15 third-tier links involved 11 different third-tier clubs. |

**2025/26 verification pass.** The counts below use the public cup records named above and season-specific tier membership. This extends the link inventory; the public sources are still verification references for the pilot.

| Cup, 2025/26 | Direct links observed |
| --- | --- |
| FA Cup proper | **Partial:** 17 Premier League versus Championship matches. Four list extra time. The semi-final between Manchester City and Southampton was at neutral Wembley; the nominal home team is not evidence of home advantage. |
| EFL Cup | **Partial:** 8 Premier League versus Championship matches. Two were decided on kicks, both 1-1 at 90 minutes. The [EFL's cup rules](https://www.efl.com/documents/efl-handbook.pdf) send level ties in rounds one to five straight to a shootout, despite the archive's extra-time label. |
| Copa del Rey | **Partial:** 15 La Liga versus Segunda; 8 La Liga versus Primera Federación (5 Group 1, 3 Group 2); 9 Segunda versus Primera Federación (6 Group 1, 3 Group 2). Group 2 had six direct matches from four clubs, up from four matches in 2024/25. |

**Regulation and venue examples.** [Wrexham versus Nottingham Forest](https://www.thefa.com/news/2026/jan/09/emirates-fa-cup-third-round-wrap-wrexham-forest-20260109) was 3-3 at 90 minutes and after extra time, then 4-3 on kicks at Wrexham. [Ourense versus Oviedo](https://www.laliga.com/en-GB/match/temporada-2025-2026-copa-del-rey-ourense-cf-real-oviedo-3) was 2-2 at 90 minutes and 4-2 after extra time at O Couto. [Cartagena versus Valencia](https://www.laliga.com/en-GB/match/temporada-2025-2026-copa-del-rey-fc-cartagena-valencia-cf-4) was 1-1 at 90 minutes and 1-2 after extra time at Cartagonova. **Not checked:** regulation-time scores and actual venues for every cup link, including any ground changes. Use the counts to test sample concentration, and verify those fields before fitting to the affected matches.

**Checked examples of continuity.** For 2024/25 to 2025/26, the [EFL confirmed Leeds and Burnley](https://www.efl.com/news/2025/april/21/leeds-united-and-burnley-secure-promotion-to-the-premier-league/) and records Sunderland's play-off win. [LaLiga confirmed](https://www.laliga.com/en-GB/news/laliga-reconoce-a-los-clubes-que-ascendieron-la-pasada-temporada-2024-25) Levante, Elche and Real Oviedo moving into tier 1 and four clubs moving from tier 3 into tier 2, including Real Sociedad B. These are season-bound roster transitions, separate from the cup match links. **Not checked:** a full transition and identity inventory for every season, or which links survive removal of the most influential club. European tournament links are in Batch 2.

## Batch 2: UEFA network, 14 December 2026

**Inventory closed.** Across the two seasons, 815 played UEFA matches involved at least one club from the seven pilot top flights: 314 between two different pilot leagues, 486 against clubs outside the panel, and 15 between clubs in the same pilot league. Every pair of pilot top flights met directly in each season. The Championship and Segunda supplied no UEFA entrants in this window; their cross-tier match links come from Batch 1.

### Domestic results and rights

The denominator is an ordered home and away round robin: 306 in the 18-club leagues and 380 in Serie A. Each pinned country text file showed every pairing once. The tables below count recorded scores, including decisions retained by the organizer. They distinguish interrupted or awarded outcomes from ordinary 90-minute scores. Play-offs, where applicable, are outside the regular-season denominators and were **not checked** as a separate series.

| League | 2024/25 country text | 2025/26 country text | Export or format issue |
| --- | --- | --- | --- |
| Bundesliga | **Partial**, 306/306 including one award | **Partial**, 306/306 | Pinned 2025/26 JSON has 294/306 scores; the country text has all 306. Football Charts has 307 rows and 19 clubs, so its label does not define the regular-season roster. |
| Serie A | **Partial**, 380/380 | **Partial**, 380/380 | Pinned 2024/25 JSON has 370/380 scores, with all ten missing in round 38. The country text and Football Charts both have 380 scored pairs. The pinned 2025/26 JSON has 344/380. |
| Ligue 1 | **Partial**, 306/306 including one result from a match ended early | **Partial**, 306/306 including one result from a match ended early | Pinned 2025/26 JSON has 282/306 scores. Football Charts has 309 rows and 21 club labels, so its file needs roster and stage checks before use. |
| Primeira Liga | **Partial**, 306/306 | **Partial**, 306/306 | Pinned 2025/26 JSON has 287/306 scores. Football Charts v2026.10 has no 2024/25 top-flight rows and has 308 rows and 19 clubs in 2025/26. |
| Eredivisie | **Partial**, 306/306 | **Partial**, 305/306 in the archive; **Checked** correction for the last missing fixture | Pinned 2025/26 JSON has 295/306 scores. Football Charts has 318 rows and 24 club labels, so the match inventory needs stage and identity checks. |

- **Checked score semantics.** The [Bundesliga ruling](https://www.bundesliga.com/en/bundesliga/news/dfb-rules-in-favour-of-bochum-win-union-berlin-lighter-hit-player-appeal-30346) upheld Union Berlin versus Bochum as 0-2 for standings after 1-1 on the pitch. The LFP ratified [Montpellier versus Saint-Étienne at 0-2](https://ligue1.com/fr/articles/l1_article_2277-discipline-toutes-les-decisions-du-2-avril-l1-2425) and [Nantes versus Toulouse at 0-0](https://ligue1.com/fr/articles/l1_article_5189-discipline-toutes-les-decisions-l1-270526) after both games ended early. In the Netherlands, the [league ordered the remainder](https://eredivisie.nl/nieuws/wedstrijd-nac-breda-sc-heerenveen-definitief-gestaakt/) of NAC Breda versus Heerenveen played at the visitor's ground; [NAC confirms a final score of 2-0](https://www.nac.nl/nieuws/winst-in-twee-delen-voor-gedegradeerd-nac). This is one completed fixture with two venues and dates, although the pinned text marks it cancelled. Lega Serie A confirms [Napoli's 2-0 final-round win](https://www.legaseriea.it/serie-a/news/l-anno-scorso-il-napoli-vinceva-lo-scudetto), one of the ten blank JSON rows.
- **Checked source declarations.** Pinned [Germany](https://github.com/openfootball/deutschland/tree/c34532ab6950aa0089ef1c736ffdb8c818c3356f), [Italy](https://github.com/openfootball/italy/tree/a2397b0ffd9cbbb609c77950f9e496de28f4db99), [France, Netherlands and Portugal](https://github.com/openfootball/europe/tree/63df627f3c87ce71708f016522ea236cf74332c3), and [football.json](https://github.com/openfootball/football.json/tree/3b8066e9c5825a84536185b8f11482cee3c7cb97) declare CC0. Text archives for all five include 2023/24; older pair counts and row provenance were **not checked**. The [Football Charts](https://doi.org/10.5281/zenodo.23348754) comparison is for the fixed CC BY 4.0 download, not its API. Organizer pages verify the listed exceptions; their bulk reuse was **not checked**.

### UEFA match inventory

UEFA's [competition format](https://www.uefa.com/uefachampionsleague/news/0290-1bae12b1cac5-290efb63f023-1000--champions-league-europa-league-and-conference-league-lea/) gives 144 league phase games in the Champions League and Europa League and 108 in the Conference League. Each has 45 further fixtures: 16 knockout play-offs, 16 round-of-16 legs, eight quarter-finals, four semi-finals and one final. UEFA confirms [189 for Europa League](https://www.uefa.com/uefaeuropaleague/history/seasons/2026/) and [153 for Conference League](https://www.uefa.com/uefaconferenceleague/history/seasons/2026/) proper in 2025/26. Qualifiers are separate.

| Season | Competition | Qualifying: listed / played | Proper: expected / scored | With a pilot club | Coverage status |
| --- | --- | ---: | ---: | ---: | --- |
| 2024/25 | Champions League | 90/90 | 189/189 | 185 | **Partial**, both stages in OpenFootball and the reference file |
| 2024/25 | Europa League | 80/80 | 189/189 | 144 | **Partial**, both stages in OpenFootball and the reference file |
| 2024/25 | Conference League | 256/254 | 153/153 | 67 | **Partial**, both stages in both sources; both Dnipro-1 versus Puskás Akadémia legs were awarded and outside the panel |
| 2025/26 | Champions League | 92/92 | 189/189 | 185 | **Partial**, both stages in OpenFootball and the reference file |
| 2025/26 | Europa League | 82/82 | 189/189 | 148 | **Partial**, qualifiers in both sources; proper available in the reference file |
| 2025/26 | Conference League | 256/256 | 153/153 | 86 | **Partial**, qualifiers in both sources; proper available in the reference file |

**Sources and rights.** The [pinned OpenFootball UEFA repository](https://github.com/openfootball/champions-league/tree/abfaeddc2ee3d14f99ecc163c9ddb46cb4d67cef) declares CC0 and has numeric results for every listed row in the inspected files. It includes the two 2024/25 Conference League awards that [UEFA lists for Dnipro-1](https://www.uefa.com/uefaconferenceleague/clubs/2609193--dnipro-1/matches/); no on-pitch evidence is assigned to them. The 2025/26 `el.txt` and `conf.txt` files are absent at that pin. The complementary source is Risto Manchev's [UEFA Club Competition Results Since 2020, version 1](https://www.kaggle.com/datasets/riste99/uefa-club-competition-results-since-2020), a Wikipedia-derived CC BY-SA 4.0 compilation. Its `european_matches.csv` SHA-256 is `5ee26454a3129bc0db31416b9e7d137bc2679a50fbb973863c5eb27cec1a4732`. The aggregate comparisons below are recorded separately from the adapted match ledger, which stays local pending a publication rights decision.

**Per-match checks.** The local ledger has one key per season, date, competition and club pair. It records the stage, both association codes, season-specific domestic membership, stadium and venue basis, and regulation score. The 815 rows all have date, stadium and regulation score fields; 22 were marked as having gone to extra time. The six finals are neutral by rule; the reference file flags 15 further fixtures as relocated or neutral. A venue without that flag remains provisional. Spot checks: UEFA lists [Shakhtar versus Crystal Palace in Kraków](https://www.uefa.com/uefaconferenceleague/match/2048099--shakhtar-vs-crystal-palace/matchinfo/) and [Dynamo Kyiv versus Crystal Palace in Lublin](https://www.uefa.com/uefaconferenceleague/match/2046303--dynamo-kyiv-vs-crystal-palace/matchinfo/). Its [Fiorentina versus Jagiellonia report](https://www.uefa.com/newsfiles/uefaeuropaconferenceleague/2026/2047737_FR.pdf) confirms a 0-3 regulation loss and a 2-4 loss after extra time; the first-leg score explains why extra time was needed. A row-by-row venue and score reconciliation against UEFA remains **partial**.

### Direct and indirect links

The matrix counts played fixtures between the top-flight rosters for each pair. Each cell is **2024/25 / 2025/26**, with each match counted once. `ENG`, `ESP`, `GER`, `ITA`, `FRA`, `POR`, and `NED` correspond to the seven named leagues below. Domestic membership determines the league, even when an archive labels a club's location differently; AS Monaco belongs to Ligue 1. The 15 same-league matches are outside the matrix.

| League | ESP | GER | ITA | FRA | POR | NED |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ENG | 12 / 20 | 8 / 11 | 9 / 10 | 13 / 14 | 3 / 8 | 8 / 7 |
| ESP | | 8 / 10 | 12 / 5 | 8 / 11 | 6 / 6 | 4 / 4 |
| GER | | | 10 / 11 | 7 / 8 | 6 / 6 | 4 / 5 |
| ITA | | | | 6 / 5 | 9 / 4 | 10 / 2 |
| FRA | | | | | 4 / 6 | 4 / 4 |
| POR | | | | | | 2 / 4 |

Club totals, concentration and latest date use matches against a different pilot league or an outside club. Each outside match is direct evidence about its participants and a potential link to other leagues through shared opposition. Keep those opponents' associations separate. Counting the same outside club appearing against two pilot leagues finds 42 such clubs in 2024/25 and 44 in 2025/26, covering all 21 league pairs each season. That is connectivity evidence; it does not require treating every club from an outside association as one league or adding those leagues to the model.

| League | Season | Direct pilot links | Outside matches / associations | Own clubs | Largest own club contribution | Latest cross-league match |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Premier League | 2024/25 | 53 | 36 / 19 | 7 | Chelsea, 15/89 (16.9%) | 2025-05-28 |
| Premier League | 2025/26 | 70 | 43 / 18 | 9 | Crystal Palace, 17/113 (15.0%) | 2026-05-30 |
| La Liga | 2024/25 | 50 | 35 / 18 | 7 | Real Betis, 17/85 (20.0%) | 2025-05-28 |
| La Liga | 2025/26 | 56 | 39 / 18 | 8 | Rayo Vallecano, 15/95 (15.8%) | 2026-05-27 |
| Bundesliga | 2024/25 | 43 | 37 / 17 | 8 | Dortmund, 14/80 (17.5%) | 2025-04-17 |
| Bundesliga | 2025/26 | 51 | 32 / 15 | 7 | Freiburg, 15/83 (18.1%) | 2026-05-20 |
| Serie A | 2024/25 | 56 | 35 / 17 | 8 | Inter, 15/91 (16.5%) | 2025-05-31 |
| Serie A | 2025/26 | 37 | 37 / 16 | 7 | Fiorentina, 14/74 (18.9%) | 2026-04-16 |
| Ligue 1 | 2024/25 | 42 | 27 / 15 | 7 | Paris Saint-Germain, 15/69 (21.7%) | 2025-05-31 |
| Ligue 1 | 2025/26 | 48 | 29 / 17 | 7 | Paris Saint-Germain, 15/77 (19.5%) | 2026-05-30 |
| Primeira Liga | 2024/25 | 30 | 30 / 14 | 5 | Vitória and Braga, 14/60 each (23.3%) | 2025-03-13 |
| Primeira Liga | 2025/26 | 34 | 30 / 17 | 5 | Braga, 20/64 (31.25%) | 2026-05-07 |
| Eredivisie | 2024/25 | 32 | 36 / 15 | 6 | Ajax, 18/68 (26.5%) | 2025-03-13 |
| Eredivisie | 2025/26 | 26 | 40 / 22 | 6 | AZ, 18/66 (27.3%) | 2026-04-16 |

The [method comparison input freeze](EXPERIMENT-INPUTS.md#fixtures-and-exclusions) identified additional fixtures completed on two dates in Serie A, Primeira Liga, Eredivisie, and Segunda. They remain in the inventory of recorded results but are excluded from that experiment under its pre-registered score rule.

### Remaining batches

- **Batch 3, the Americas and Club World Cup: Not checked** in the batch inventory.
- **Batch 4, Asia, Africa, and Oceania: Not checked** in the batch inventory.
