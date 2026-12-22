# Research and decision plan

**Phase 1:** complete. See [FINDINGS.md](FINDINGS.md) for the results and [README.md](README.md) for the document index. The current path is the [22 December correction](#path-correction-22-december-2026) below. Where an older section disagrees with it, the correction applies. Building and deploying a regularly updated site at no cost is the project goal; each build or deployment step starts only when requested. Nothing here authorizes spending, trials, or contact with providers.

## Path correction, 22 December 2026

A review of the work so far, the [stored experiment](EXPERIMENTS.md#post-hoc-review-22-december-2026), and [newer public systems](RANKING-SYSTEMS.md#lessons-from-newer-systems) found that the evidence work is sound but the route from it to a league comparison was not.

| What was off | Evidence | Correction |
| --- | --- | --- |
| **Plain Elo was treated as a placement candidate.** | It kept 149 to 192 points of a 200-point starting shift. Its small movement when links are removed shows that it barely uses them. | Plain Elo is a forecasting benchmark only. A [hierarchical league-effect model](METHODOLOGY.md#lead-model-and-challengers) leads the research. |
| **The forecast gates could hardly be passed.** | With two equally good models, the chance of passing was about 10% for each margin at the sample sizes used. | Use [release checks](METHODOLOGY.md#release-checks) sized to the available evidence, across several seasons. |
| **No candidate reports uncertainty.** | The experiment stored point estimates, while the design requires ranges. | Every candidate must produce ranges. No range, no release. |
| **Movement after removing links was read as failure.** | The shifts were in line with what losing that much evidence should cause. | Compare movement with the model's stated uncertainty. |
| **The window was too short, and useful links were left out.** | One more season of links cut the median uncertainty between two divisions from 129 to 91 Elo-equivalent points; adding outside opponents cut it to 74. | Use more seasons and put outside opponents in the main network. |
| **Context research ran ahead of the core model.** | Lineups, injuries, and altitude have detailed rules, while league spread, scoring pace, and the headline calculation were still open. | Finish the core model first. Context factors wait in a [ranked list](METHODOLOGY.md#factors-to-add-test-or-leave-out). |

**What stays:** the whole-league question with equal club weights, thirds, the four publication states, placement from match links only, the audited inputs, the frozen experiment verdicts, and withholding positions the evidence cannot support.

### Revised sequence

Each step ends with a result that can change the next one.

1. **Extend the European inputs.** The [five-season reconciliation](PILOT.md#five-season-reconciliation-and-development-freeze-22-december-2026) covers all nine domestic divisions, their UEFA competitions, the two English cups and Copa del Rey. The [development freeze](EXPERIMENT-INPUTS.md#expanded-european-development-freeze-22-december-2026) retains outside opponents and records what is known about identities and venues. Compare the main-competition-only sample to test the effect of adding qualifying coverage in 2024/25.
2. **Rebuild the model with uncertainty.** Start from the existing league-effect model, then add the core factors in the order given in [METHODOLOGY.md](METHODOLOGY.md#factors-to-add-test-or-leave-out). Before relying on real results, simulate leagues with known strengths on the real fixture network and check that the ranges contain the truth as often as they claim.
3. **Evaluate over several seasons.** Refit at the start of 2022/23 through 2024/25 using only earlier matches. Evaluate 2025/26 separately and locally because reuse remains unresolved. These are development seasons. Follow the [simulation and forecast registration](EXPERIMENTS.md#european-model-preregistration) before scoring.
4. **Compute the league comparison.** Apply the [whole-roster calculation](METHODOLOGY.md#from-club-strengths-to-a-league-comparison) and fill the [evidence ledger](DESIGN.md#what-every-league-season-must-carry) for all nine divisions.
5. **Build the first release:** an experimental European comparison, described below.
6. **Track future matches.** Freeze the released model and register a future cutoff. Record forecasts before kickoff, starting with eligible 2026/27 matches and continuing into later seasons if needed. This confirmation must pass before the "experimental" label comes off.
7. **Expand by evidence.** Finish the open [Batch 3](PILOT.md#batch-3-americas-and-club-world-cup-14-december-2026) checks and place the Americas regionally first. Then do Batch 4. A worldwide scale comes last, because it rests on the fewest matches.

### First release

- **What it shows:** the nine audited European divisions compared across their whole rosters, with ranges, thirds, and the matches the comparison rests on. It is labelled **Experimental** and states that ranges overlap.
- **Second tiers:** the Championship and Segunda appear on the shared scale only if they pass the release checks on cross-tier matches. Otherwise they get domestic profiles.
- **Observed league tables are supporting pages,** not the product. A set of league tables does not compare leagues. Publish a table only when it matches the organizer's final record, with points adjustments sourced.
- **Open data decision:** 2024/25 is the release candidate because its UEFA matches are complete in CC0 files. The [2025/26 review](DATA.md#202526-uefa-reuse-review) found a complete CC BY-SA source for the Europa League and Conference League main stages but did not resolve reuse for public estimates. The 2025/26 matches remain available for local retrospective evaluation.
- **Public corrections:** link to the [GitHub Issues form](https://github.com/AaravJuneja/football-league-rankings/issues/new?template=report-a-problem.yml). Use a plain title while Soundings is on hold pending clearance.
- **Refresh:** [GitHub Actions](HOSTING.md#scheduled-match-results) fetches current match data. A refresh does not validate a ranking, and only checked static builds go to Cloudflare.

If the ranges are too wide to separate most leagues, publish that finding with the ranges. Do not narrow them with market values or reputation.

## Direction decided 14 December 2026

The project direction, identity, and presentation rules are recorded in [DESIGN.md](DESIGN.md#7-project-decisions-recorded-with-this-brief), including the working name Soundings (not cleared), the publication states, ranges instead of bare ordinals, no prior-only positions, the ten-season window, confirmed-result freshness, open-data pilot inputs, and a noncommercial first release. Contacting providers and opening accounts each need separate authorization.

### Pilot before the full audit

This is the original pilot order, kept as the record of what was audited and why. The [revised sequence](#revised-sequence) sets what happens next.

Sections 2 and 3 run first on a pilot slice, using only openly licensed or public-domain inputs and public official records, worked offline. The pilot is chosen to exercise every publication state, not to preview a release list.

| Purpose | Competitions |
| --- | --- |
| Cross-tier links and the La Liga case study | La Liga, Segunda, Primera Federación (both groups), Copa del Rey |
| Ten-season history against the ClubElo reference | Premier League and Championship, with La Liga and Segunda; FA Cup and EFL Cup as English cross-tier links |
| UEFA network | Bundesliga, Serie A, Ligue 1, Primeira Liga, Eredivisie, and UEFA club competitions |
| Bridge-rich regional case | MLS, Liga MX, 2025 Leagues Cup |
| South America | Brasileirão Série A and B, Argentina's top flight, Libertadores and Sudamericana |
| Sparse Asian links | J1, J2, Bhutan Premier League, AFC club competitions |
| Expected domestic profiles | Ghana and Kenya top flights; New Zealand national championship and Fiji, with OFC competitions |
| Intercontinental links | 2025 FIFA Club World Cup |

Seasons: the two most recent completed seasons for every pilot competition, plus the full ten-season window for the English and Spanish tiers 1 and 2.

Sequence:

1. **Coverage and rights inventory, in batches.** For each pilot competition-season: source, licence and share-alike terms, expected versus scored fixtures, score semantics, identity problems, and the match links available (direct, cross-tier, and continuity recorded separately). Work in the batches below and record each in a new `PILOT.md` under a dated heading; when a batch closes, carry settled source findings into DATA.md. Mark every cell with one status, so gaps are never silent:
   - **Checked:** reconciled against an official record or a second independent source.
   - **Partial:** some of the cell was reconciled; the note says which part.
   - **Not found:** looked for and not available in an open source.
   - **Not checked:** not yet examined.

   | Batch | Scope |
   | --- | --- |
   | 1 | England tiers 1 and 2, FA Cup, EFL Cup; Spain tiers 1 and 2 and Copa del Rey. Ten seasons for the leagues, two for the cups. Primera Federación, two seasons. |
   | 2 | Remaining UEFA top flights in the pilot and UEFA club competitions, two seasons. |
   | 3 | MLS, Liga MX, 2025 Leagues Cup; Brazil Série A and B, Argentina's top flight, Libertadores and Sudamericana; 2025 Club World Cup. |
   | 4 | J1, J2, Bhutan, AFC club competitions; Ghana and Kenya; New Zealand, Fiji, OFC competitions. |

   A batch closes when every cell has a status, not when every cell is checked. Within a batch, take readily available evidence first and leave the rest marked rather than stalling on it.
2. **Baseline methods offline.** The [continuity experiment](EXPERIMENTS.md#stage-1-results-14-december-2026) kept the rule that promotion and relegation cannot place a division alone. Stage 2 of that experiment is closed; reserve the 2025/26 cross-tier cup matches for the next method comparison. That comparison, plain Elo against a draw-aware model with explicit league and tier effects, was [pre-registered](EXPERIMENTS.md#league-effects-versus-elo-pre-registration-14-december-2026) on the nine audited divisions. In the [results](EXPERIMENTS.md#league-effects-comparison-results-14-december-2026), Elo stayed the formal baseline: the league-effect model forecast better on average and was far less sensitive to starting values, but its intervals exceeded the margins, and it moved much more when bridges were removed. The [22 December review](EXPERIMENTS.md#post-hoc-review-22-december-2026) keeps that verdict on record and changes what follows from it: the league-effect model leads, and Elo remains as a forecasting benchmark. The 2024/25 and 2025/26 inputs and holdouts are now development data. The warm-up needed before the first historical season remains a separate check. Fitting beyond Europe waits until the European model passes its release checks. Use ClubElo as a local reference and preserve its source break.
    - **Match-context feasibility is complete.** The [2017/18 test](EXPERIMENTS.md#rotation-feasibility-results-14-december-2026) did not advance a rotation term. The secondary domestic compression result needs independent evidence, especially on cross-division matches. Keep rotation as a placement uncertainty.
    - **The prospective holdout.** Use fixtures after the cutoff in step 6 of the revised sequence. Audit the nine divisions' fixtures like Batches 1 and 2. Lineup scouting is optional and does not hold up the core model. If it is done, on the cross-tier cup and UEFA matches between pilot divisions, check official starting XIs and when they were first available. For regular starters who do not start, check dated reports for the [availability categories](METHODOLOGY.md#availability-suspensions-injuries-and-eligibility), including international duty. Record both sides even where coverage is missing. Freeze the fixture ledger and pre-register any context or minutes test before fitting or scoring. An optional J1 and J2 check covers only whether official disciplinary and registration information is published.
    - **Batches 3 and 4 also audit the match links.** Record squad comparability and calendar alignment, and scout actual venue altitude for the CONMEBOL sample. Use the [match-link checks](METHODOLOGY.md#checks-on-matches-linking-leagues) before fitting either baseline outside Europe.
3. **Evidence ledgers.** Fill the [evidence ledger](DESIGN.md#what-every-league-season-must-carry) for every pilot league-season and assign each a provisional state. At least one league should land in each state; if none land outside "placed worldwide", the thresholds are too loose.
4. **Review.** Check the ledgers against DESIGN.md, then decide which provider gaps justify the outreach in section 2 and what capacity section 4 must size.

## 1. Define the eligible competitions and the question

- Cover senior men's domestic leagues. Define how to handle regional divisions, split seasons, playoffs, multinational leagues, reserve and affiliate teams, expansion clubs, and amateur tiers.
- Make the headline comparison about the entire league. Include all eligible clubs in the season roster and test ways of comparing their strength against common opposition. Show the spread and the top, middle, and bottom of each league in the detail. Weighting is decided: every eligible club counts equally, with thirds and the median shown beside the headline. The [lead calculation](METHODOLOGY.md#from-club-strengths-to-a-league-comparison) is each roster's expected result against a common pool of opponents; it stays provisional until it has been evaluated. Domestic parity and financial resources are separate questions.
- Freshness is decided as updates after confirmed results, and the product does not use the word "live". Compare daily, matchday, and per-result publication against measured latency and capacity to set the target. In-play ratings are out of scope for the first release; any later in-play work needs its own evidence and decision.
- Placement rests on match links, direct or through other leagues; promotion continuity cannot place a division alone. Seasons in progress are profiled from the first round with an as-of date. See [DESIGN.md](DESIGN.md#what-counts-as-a-connection) for both policies.

**Decision gate:** document inclusion rules, reference date and roster membership, the meaning of a comparison, and when a position will be withheld. A reader must be able to distinguish insufficient evidence from a low rank. The publication states and their presentation are settled in [DESIGN.md](DESIGN.md#interface-vocabulary); the evidence thresholds for each state come from section 3, so this gate defines the states and section 3 sets where the lines fall.

## 2. Audit a representative competition panel

Use an agreed panel before contacting providers. Start with the big five European top flights, Portugal and the Netherlands, English and Spanish lower divisions, Brazil and Argentina's pyramids, MLS and Liga MX, Japan and Bhutan, multiple African leagues, Fiji and New Zealand. Include men's intercontinental competitions and regional qualifiers as comparison evidence. These are audit targets, not a release list.

- Target about ten completed seasons in the first historical comparison: 2016/17 to 2025/26 for August to May calendars and the matching ten calendar years elsewhere, where the evidence supports it. Use each competition's calendar and mark later coverage starts or gaps. Audit the current season and sample older, truncated, and format-change seasons. Record the expected fixture count from the competition, then verify match identities, valid outcomes, regulation scores, corrections, and coverage of optional fields on the same set.
- Include deliberately difficult cases: missing final rounds, abandoned/resumed games, awarded results, regional phases, double headers or replays, and shared names for first and reserve teams. Document the verdict and the sources used to resolve each example.
- Measure the actual latency to first correct and confirmed post-match scores over multiple matchdays, including lower-profile fixtures and time zones. Separate errors, empty data, delayed data, and upstream duplication.
- After the pilot identifies which gaps matter, and with separate authorization for the contact, obtain written answers covering public rankings and charts, noncommercial or commercial publication as applicable, caching, archival retention, mixing vendors, attribution, public downloads, and use after cancellation. Document what may be reproduced publicly.

**Decision gate:** compare [sourcing options](DATA.md#ten-sourcing-assessments) on usable scores, score semantics, field fill, latency, rights, and total entitlement cost. Leave untested matches and unconfirmed rights explicitly open. Paid data quotes remain research; hosting is restricted to no-billing options.

## 3. Audit external links and compare methods

- Map the observed comparison network over time: continental cups, intercontinental matches, domestic cross-tier cups, and promotion continuity. Identify disconnected groups, stale links, single-club bottlenecks, and domestic leagues that are only joined through elite representatives.
- Evaluate simple results-only methods and stronger alternatives on chronological holdouts. Check how much the relative ordering moves when removing a tournament, the dominant bridge club, older matches, or proxy priors. Examine lower tiers and rare intercontinental matches separately.
- Test advanced inputs only on matched observations, against a score-only baseline. Require honest time-of-availability for lineups, transactions, and corrections. Examine predictive calibration and rank stability as separate outcomes.
- Treat rotation, priority, aggregate state, venue, travel, rest, score noise, squad change, missing coverage, and narrow anchors with the controls and the one-module-at-a-time adoption rule in [METHODOLOGY.md](METHODOLOGY.md#rotation-selection-and-match-context). The headline stays competitive strength with every eligible club counted equally. Reference-lineup strength is a separate research quantity, used only where lineup coverage is complete, and never mixed onto the same scale.
- Record the league profiles a candidate can defend, including domestic data quality, external anchoring, and rank uncertainty. If cross-region evidence is insufficient, publish a regional comparison where supported and leave the global position open. If regional evidence is insufficient too, publish the domestic profile where the results support it.
- Compare the [existing ranking methods](RANKING-SYSTEMS.md) on the question each was built to answer. For a historical series, check whether club strength, membership, format, evidence, or the score scale changed. Separate dated publications from reconstructions and assess uncertainty in each season under the [historical comparison criteria](METHODOLOGY.md#historical-comparisons).

**Decision gate:** choose a method only after comparing bridge robustness, cross-league prediction, coverage, interpretability, and reproducibility. [METHODOLOGY.md](METHODOLOGY.md#release-checks) sets the checks for an experimental release. Forecast accuracy alone does not qualify a method, because a model can forecast domestic matches well while placing a league badly. A candidate is publishable only if it can fill the [evidence ledger](DESIGN.md#what-every-league-season-must-carry) for every league-season it covers, including rank ranges and the effect of removing the largest bridge.

## 4. Confirm no-billing capacity

- Estimate workload separately for public reads, confirmed-result checks, corrections, historical backfills, and repeat fitting. Distinguish one-time work from recurring work. Include metadata calls, retries, payload size, and normal peak matchdays.
- Recheck the exact no-payment-method account path, current quotas, terms for the intended public use, and failure behavior for each [hosting candidate](HOSTING.md). Use a provider subdomain when a custom domain would require a new purchase.
- Compare local work, static publishing, and hosted scheduling against the chosen cadence. Record whether quota exhaustion yields stale results, disabled jobs, suspended projects, data loss, or delayed publication. No paid plan, auto-recharge, or billing-backed feature is in scope.

**Decision gate:** establish that the promised workload fits the documented and measured free allowances. If it does not, adjust the cadence or coverage promise before selecting a host.

## 5. Late-stage head-to-head comparisons

Toward the end of the project, add two comparison views: **club versus club** and **league versus league** across entire rosters. They draw on the published ratings and the evidence ledger. Whether they need further sources or display permissions, for example to list individual matches, is decided when they are built, under the same rights review as the rest of the product. They do not change the pilot scope. The rules are in [DESIGN.md](DESIGN.md#head-to-head-comparisons):

- Results the clubs actually played and model estimates are shown separately, each with dates. Estimates carry uncertainty.
- An estimate across leagues appears only when both sides are on the same scale, worldwide or within the same region. Otherwise the view shows each side on its own scale and says why there is no estimate.

The [pre-registered method comparison](EXPERIMENTS.md#league-effects-versus-elo-pre-registration-14-december-2026) scores 90-minute forecasts on a sample of matches between divisions, mostly involving qualifiers and cup entrants from nine European divisions. It is a first piece of the calibration evidence these views need. It does not validate every club pairing, lower-placed clubs, other regions, or full-roster league comparisons.

**Decision gate:** build only after a method has passed the section 3 gate and publication thresholds exist. The estimator must output win, draw, and loss probabilities with uncertainty for any two clubs on a shared scale, and a full-roster expected result between two leagues. Those probabilities must be checked on held-out matches across the range of pairings the views would offer, including lower-placed clubs where such matches exist, and pairings without that evidence stay withheld. The match lists need sources the project may display.

## Public GitHub documentation

Use the pattern seen in [doubletake's README](https://github.com/rexdotsh/doubletake) and its [separate production findings](https://github.com/rexdotsh/doubletake/blob/main/docs/production-app-findings.md): a reader can get the result up front and follow links to methods, underlying evidence, and caveats. [Nudge](https://github.com/rexdotsh/nudge) shows the value of documenting behavior with concrete examples. [bin's `AGENTS.md`](https://github.com/rexdotsh/bin/blob/main/AGENTS.md) is a separate example of recording contributor-facing repository conventions.

- Keep the README short and navigable. Grow [DATA.md](DATA.md) and [METHODOLOGY.md](METHODOLOGY.md) as evidence becomes available rather than letting findings disappear into discussions or a long README.
- Document coverage, licences, reproducible examples, and how to dispute a result, team identity, or ranking. Publish the provenance of comparable evidence. Use redistributable inputs for public examples when full upstream inputs cannot be published.
- Add run instructions, maintenance and contribution guidance, and a dated release or change record when those procedures exist. Document verified no-billing behavior and limitations. Avoid empty placeholders or claims about work that has not shipped.
- Keep code and data licences distinct. A public repo or licence for original code does not authorize release of a provider's payloads, marks, or model inputs.

## Decision status

| Decision | Status |
| --- | --- |
| Purpose and research scope | Public strength comparison of senior men's domestic leagues, including smaller markets and lower tiers where supported. |
| Hosting budget | Free only, with no billing enabled. |
| Repo visibility | Public on GitHub for [Hack Club SLOP](https://slop.hackclub.com/) as of 22 December 2026. Keep upstream clones and local input ledgers out of the repository. |
| Lead method | Hierarchical league-effect model with ranges. Elo with explicit league terms is the challenger; plain Elo is a forecasting benchmark only. |
| First release | Experimental comparison of the nine audited European divisions, with ranges. Observed tables are supporting pages. |
| Ranking target | Compare entire leagues, every eligible club weighted equally, with top, middle, and bottom thirds and the median shown beside the headline. Lead calculation: expected result against a common opponent pool, provisional. |
| Historical scope | About a decade of season-by-season analysis in the first comparison: 2016/17 to 2025/26 or the matching calendar years, with shorter histories where evidence is thinner. Current ratings remain in scope. |
| Weak external evidence | Four publication states: placed worldwide, placed in a region (confederation by default), domestic profile, not rated. Positions shown as ranges. Positions that would rest only on priors are withheld. See [DESIGN.md](DESIGN.md#7-project-decisions-recorded-with-this-brief). |
| Freshness | Updated after confirmed results; no in-play ratings in the first release; "live" is not used. Latency target open, pending measurement. |
| Connections and seasons in progress | Placement rests on direct or indirect match links; continuity alone cannot place a division. Seasons in progress are profiled from the first round with an as-of date. Thresholds open. |
| Use and identity | Noncommercial first release. Working name Soundings, not cleared; a clearance desk check precedes any public use. |
| Pilot inputs | Openly licensed and public-domain data, offline. Provider contact deferred until the pilot and separately authorized. |
| Third-party ratings | Local validation and research citation only; not republished in the product without permission. |
| Rotation and match context | Headline target unchanged (competitive strength). The 2017/18 audit did not support a rotation term. Lineup and availability work is deferred until the core model passes its checks. A lineup-aware candidate requires complete coverage; otherwise the comparison uses the results-first fit. Availability (suspensions, eligibility, confirmed injuries) is a separate audited input. It is used to predict who plays, and tested for anything it adds once the eleven is known. Statuses stay distinct, nothing is applied with hindsight, and there is no universal handicap. See the [availability audit](METHODOLOGY.md#availability-suspensions-injuries-and-eligibility). Thresholds open. |
| Head-to-head views | Club versus club and league versus league, added late in the project. Results actually played and estimates are kept apart; no estimate across scales the evidence does not connect. Build after the method and threshold gates. |
| Eligible competitions and publication thresholds | Open, pending the pilot, data, and comparison-network audits. |
| Host | Direction: static files on [Cloudflare Workers](HOSTING.md#direction-for-the-first-release), Free plan, no billing. Nothing has been deployed. |
| Source licences, provider, and software stack | Open, pending verified entitlements, rights, evidence, and capacity. Direction: fit offline and publish precomputed static files. |
