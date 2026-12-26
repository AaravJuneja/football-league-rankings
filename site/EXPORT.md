# Release export, version 1

The model writes one JSON file and the site reads it. The site formats figures and never fits, ranks, or combines ranges. Every field here appears on a page or decides what a page may show.

## Conventions

- **Shares** are fractions from 0 to 1 at full precision. The site shows them as percentages. A win counts 1, a draw 0.5, a loss 0, at 90 minutes.
- **Estimate** is `{ "value", "low", "high" }`: the posterior median and the central 90% range.
- **Dates** are `YYYY-MM-DD`. **IDs** are lowercase words joined by hyphens.
- A figure that is not published is absent, with a `reason`. It is never zero, null, or a placeholder number.
- Unknown fields, versions and states stop the build.

## Top level

| Field | Content |
| --- | --- |
| `version` | `1` |
| `kind` | `"example"` for invented data, `"release"` for a checked export, `"findings"` for a run that failed a release-wide check. Each build command refuses the other kinds. |
| `season` | `"2024/25"` |
| `inputsFrom`, `cutoff`, `computedOn` | First match date used, last match date used, and the date of the fit. |
| `model` | `{ "commit", "inputManifest", "draws" }` |
| `divisions` | Every division in the opponent pool, in alphabetical order by name. |
| `pairs` | One entry for each unordered pair of divisions. |
| `checks` | Release-wide checks. |
| `accuracy` | Results of the forecast test. |
| `sources` | Credits. |

## Division

| Field | Content |
| --- | --- |
| `id`, `name`, `country`, `tier` | Identity. |
| `state` | `"placed"`, `"domestic"`, or `"not_rated"`. |
| `reason` | A reader-facing sentence. Required unless `state` is `"placed"`. |
| `rank` | `{ "best", "worst", "of" }`. Only when placed. `of` counts the placed divisions. |
| `figures` | Absent when not rated. See below. |
| `clubs` | `[{ "id", "name", "estimate", "newcomer" }]`, alphabetical. `estimate` is absent when not rated. `newcomer` means the club was in none of the nine divisions the season before. |
| `evidence` | See below. |
| `checks` | Checks that apply to this division alone. |
| `finalTable` | See below. |

**`figures`** has `scale`:

- `"shared"`, when placed: `whole`, `median`, `top`, `middle`, `bottom` and `spread`, each an estimate, plus `thirds: { "top", "middle", "bottom" }` with the number of clubs in each. All are expected points shares against the same pool of nine rosters. Spread is the highest club figure minus the lowest.
- `"own"`, for a domestic profile: `top`, `middle`, `bottom`, `spread` and `thirds`. Club figures are expected shares against the other clubs in the same division, minus that division's median, so they can be negative. They cannot be compared with any other division, and `whole` and `median` are absent.

**`evidence`**

| Field | Content |
| --- | --- |
| `domestic` | `{ "expected", "used", "notes" }`: regular-season matches in the release season and a sentence for each one left out. |
| `window` | `{ "from", "to" }`: the seasons the links cover. |
| `direct` | `{ "matches", "ownClubs", "latest" }`: matches against the other eight divisions. `latest` is absent when there are none. |
| `opponents` | `[{ "name", "division", "uefa", "cup" }]`: match counts for each of the other divisions met. `division` is its ID. |
| `outside` | UEFA matches against clubs outside the nine divisions. |
| `largest` | `{ "clubs", "matches", "share" }`: the names of the most-linked club or clubs, matches per club, and that club's share of `direct.matches`. Absent when there are none. |

**`finalTable`** is either `{ "status": "verified", "rows", "source", "notes" }` or `{ "status": "withheld", "reason" }`. A row is `{ "position", "club", "played", "won", "drawn", "lost", "goalsFor", "goalsAgainst", "adjustment", "points" }`, where `club` is the club ID and `adjustment` is the signed points change, usually 0. `source` is `{ "name", "url" }`.

## Pair

`{ "a", "b", "status", "gap", "aAhead", "bAhead" }`, with `a` before `b` alphabetically by ID.

- `status` is `"a_stronger"`, `"b_stronger"`, `"not_separated"`, or `"withheld"`.
- `gap` is the estimate of A's whole-roster figure minus B's. `aAhead` and `bAhead` are the fractions of the same joint draws with each one ahead; a tied draw counts for neither. All three are absent when withheld.
- If either division is not placed, the pair is `"withheld"`.
- One league is stronger only when it is ahead in at least 95.5% of draws. The site reads `status` and never derives it from ranges.

## Check

`{ "id", "name", "status", "summary", "values" }`, where `status` is `"pass"`, `"fail"`, or `"review"`, and `values` is `[{ "label", "value", "limit" }]` with display-ready strings and an optional `limit`.

Each required check appears exactly once:

| Scope | Required `id` |
| --- | --- |
| Release | `known-answers`, `log-loss-elo`, `log-loss-base-rates`, `calibration-uefa`, `calibration-thirds` |
| Every division | `starting-strength`, `direct-links`, `link-removal` |
| Second tiers only | `calibration-cup` as well |

A release build stops if a release-wide check is missing, repeated, or not `"pass"`, or if the same is true of a required check for a placed division. Each `link-removal` value names the cut and the number of matches it dropped, which differs from the direct-link counts in `evidence`. It gives the shift in points and the standardized sensitivity shift, with the `limit` that applies. The standardized value divides the shift by the square root of the increase in posterior variance after the cut. It is not a test statistic. When that increase is no more than twice its simulation error, the value is undefined and only the shift in points is given. The limit is then 10 points, including twice the simulation error of the shift.

## Accuracy

| Field | Content |
| --- | --- |
| `seasons` | `["2022/23", "2023/24", "2024/25"]` |
| `scores` | `[{ "group", "matches", "model", "elo", "baseRates" }]`: mean log loss. Groups are all cross-division matches, UEFA matches, domestic cup matches, league matches, and the cup matches of each second tier. An optional `note` marks a group that is reported but decides nothing. |
| `differences` | `[{ "against", "value", "byMatch", "byPairSeason" }]`: model minus benchmark across all cross-division matches, with two 90% intervals as `{ "low", "high" }`. Negative favours the model. |
| `calibration` | `[{ "group", "kind", "results", "observed", "expected", "standardized" }]`: `kind` is `"uefa"`, `"third"`, or `"cup"`. Points shares, and the residual in standard deviations. A group that cannot be tested has no `standardized` value and has a `reason`. A group with no matches has `results` 0, a `reason`, and none of the three figures. |
| `limits` | `{ "uefa", "third", "cup" }`: the simulated limit for the largest absolute residual in each family, at full precision. Both second tiers share the `cup` limit. A family with no limit is absent. The checks show the same limits rounded. A release build needs one UEFA row for each top tier, one cup row for each second tier, and the `top`, `middle` and `bottom` thirds. It stops if a UEFA row, a third, or the cup row of a placed division is untested or exceeds its limit. |

## Findings

`bun run findings <findings.json>` publishes a failed run. The format is the same, with these differences:

- At least one release-wide check is `"fail"`, and each forecast check must agree with the figures in `accuracy`.
- Every division is `"not_rated"` and every pair is `"withheld"`, so the file cannot hold a strength estimate.

## Source

`{ "name", "url", "licence", "licenceUrl", "credit", "use" }`. `licence` and `licenceUrl` are absent when the source has no open licence.
