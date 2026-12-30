# Historical scoring

Three retrospective studies supply 60 binary questions. Eight remain unresolved. The archived forecaster was Claude Opus 4.6 at medium effort, [released](https://www.anthropic.com/news/claude-opus-4-6) before all three events. Sessions ran without file or internet tools. A separate session wrote each new question bank without seeing the pivots or results. A curator selected events and dates retrospectively. Stored answer records include rationales and source links.

| Mean squared probability error | Direct mean | One pivot | Two pivots |
| --- | ---: | ---: | ---: |
| Hungary, 13 resolved | .190 | .210 | .218 |
| ECB, 19 resolved | .176 | .203 | .245 |
| Olympic men's hockey, 20 resolved | .169 | .170 | .182 |
| Equal-event mean | .178 | .194 | .215 |

Direct is the average of four separately elicited estimates. One pivot uses a test selected from the question bank, a review and estimates on both branches. Two pivots uses two chronological tests chosen from the premise alone, estimates the second conditional on the first and prices the endpoints in all four histories. These methods differ in inputs and effort. One ECB pivot misstated the April meeting date. The actual decision and the literal test both resolved No. Some endpoints were decided before the second pivot, so the comparison here uses only forecasts made at the opening.

The sample is small and questions within an event are correlated. These are useful regression tests. Once seen, they are not independent evidence for changes tuned to them. A newer model may know the history even with browsing disabled.

## Score a candidate

1. Supply only `questions.json` in a fresh environment. Generate probabilities for all 60 questions, including those that may prove difficult to resolve. Use decimal fractions and keep every ID. Save a JSON object keyed by case, then test ID, for example `{"ecb":{"Q01":0.35}}` for one entry.
2. Freeze those predictions, then run `python3 benchmarks/score.py --predictions local/candidate.json`. Run without arguments to check the stored results. Earlier forecasts are saved to ten decimal places.
3. Inspect the paired questions where the methods differ. Lower scores are better. Brier is mean squared error. Natural log loss clips probabilities to [0.001, 0.999]. The scorer skips null outcomes, averages questions within each case and then weights cases equally.

For custom banks use two files with the same layout. In `questions.json`, every case includes a `questions` object keyed by test ID. In `answers.json`, map each case and test ID to an object with `outcome` equal to 0, 1 or null. Include a reason and sources for audit. The three stored reference probabilities are optional in custom banks. Keep a record of the study definitions, model snapshot, information available at the opening, unresolved rulings and any deviations.

See [the surprise audit](surprise/README.md) for ranked revisions, unaided discovery and event-held-out calibration tests.
