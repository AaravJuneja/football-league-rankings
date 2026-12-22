# Whole Table

Research on men's domestic football league strength. Every eligible club counts equally, and estimates come with uncertainty ranges. The goal is to cover smaller markets, lower tiers, and about a decade of history where the match evidence supports it.

**Status (22 December 2026):** the research repository is public for [Hack Club SLOP](https://slop.hackclub.com/). No rankings site has been released. In a first check of nine European divisions, the estimates were too uncertain to separate about half the pairs.

[Match results updated daily](https://github.com/AaravJuneja/whole-table/tree/live-results) · [Report a problem](https://github.com/AaravJuneja/whole-table/issues/new?template=report-a-problem.yml)

**Next:** finish [validating the model](EXPERIMENTS.md#european-model-preregistration) for the experimental comparison of nine European divisions. The [release plan](PLAN.md#first-release) explains when a division gets a shared comparison or a domestic profile.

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
