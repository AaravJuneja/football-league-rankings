# Whole Table

Research on men's domestic football league strength. Every eligible club counts equally, and estimates come with uncertainty ranges. The goal is to cover smaller markets, lower tiers, and as much history as the match evidence supports.

**Site:** [league.squeakyfiddlepro.me](https://league.squeakyfiddlepro.me/)

**Status (26 December 2026):** the site reports a failed release check, so it shows no rankings. The research repository is public for [Hack Club SLOP](https://slop.hackclub.com/). An [early approximation](EXPERIMENTS.md#how-wide-are-the-ranges) could not separate about half the pairs among nine European divisions. The revised model has since passed its [simulations with invented results](EXPERIMENTS.md#known-answer-checks), and passed them [again](EXPERIMENTS.md#identity-amendment-26-december-2026) after a fix to two clubs that the data had split in two. On 508 matches between divisions from 2022/23 to 2024/25, its forecasts had a lower pooled log loss than Elo and simple base rates. They still [failed one release check](EXPERIMENTS.md#result-the-release-check-failed-26-december-2026): over the three seasons together, clubs in the top third of every division did better than forecast. Under the rules set beforehand, no rankings come from this run.

[OpenLigaDB match snapshots, checked daily](https://github.com/AaravJuneja/whole-table/tree/live-results) · [Report a problem (needs a GitHub account)](https://github.com/AaravJuneja/whole-table/issues/new?template=report-a-problem.yml)

**Next:** find out why the forecasts missed and register a revised model with its own simulations. An experimental comparison of the nine European divisions will be published only if that model passes its release-wide checks. The [release plan](PLAN.md#first-release) explains when a division gets a shared comparison or a domestic profile, and the [to-do list](PLAN.md#to-do-from-26-december-2026) shows what comes next.

| Document | What it covers |
| --- | --- |
| [DESIGN.md](DESIGN.md) | Working identity, how weak evidence is shown, the evidence each league-season must carry, visual direction, and the project decisions taken so far. |
| [FINDINGS.md](FINDINGS.md) | Phase 1 conclusions in the original A to P order, including La Liga, the peer leagues, and the global comparison problem. |
| [PLAN.md](PLAN.md) | The current path, the first release, the evidence needed to close each decision, and the public documentation commitments. |
| [PILOT.md](PILOT.md) | Competition-season coverage, source rights, and match links checked in the offline pilot. |
| [EXPERIMENTS.md](EXPERIMENTS.md) | Frozen methods, input manifests, and findings from the offline ranking experiments, plus the December review. |
| [DATA.md](DATA.md) | Provider terms, public records, coverage checks, open datasets, and ten separate sourcing assessments. |
| [METHODOLOGY.md](METHODOLOGY.md) | The lead model, which factors to add or leave out, how clubs become a league figure, and the release checks. |
| [RANKING-SYSTEMS.md](RANKING-SYSTEMS.md) | How existing rankings calculate scores, link leagues, and handle historical comparisons. |
| [HOSTING.md](HOSTING.md) | The free hosting direction and the alternatives, all without billing. |

Keep Git sources in `refs/<owner>/<repo>/`, which is ignored by this repository. The pilot links to the commit for each pinned input. For example, run `git clone --depth=1 --revision=abfaeddc2ee3d14f99ecc163c9ddb46cb4d67cef https://github.com/openfootball/champions-league.git refs/openfootball/champions-league` for the UEFA files. Local copies are for research; example data and ratings carry their own reuse and attribution requirements.
