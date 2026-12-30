# What the v0.4 checks found

Run `python3 benchmarks/compare_effects.py` from the project root. It reads [numerical snapshots](effect-inputs.json) and reproduces [these results](effect-results.json) offline. No paid calls or private studies are required. The tests measure sensitivity to method choices. They do not resolve the unobserved counterfactual.

## Does the choice of rank matter?

Use the same 76 Cuba questions and evidence at two different model settings. Pool the two forecasts in each run. Count the common outcomes at several depths.

| Rank by | First 5 | First 10 | First 20 |
| --- | ---: | ---: | ---: |
| Absolute percentage-point change | 4 | 8 | 17 |
| Absolute log ratio, positive probabilities only | 4 | 9 | 17 |
| Smaller absolute change when both forecasters agree on direction | 4 | 8 | 18 |

All three are fairly stable on this sample. A ratio loses events with a zero baseline and can favor tiny denominators. Keep point change as the default, offer relative rankings, and use shared direction and the smaller move to highlight overlooked effects. A zero denominator gets a blank multiple. Changes implied by the premise can be large without being informative. In a new study forecasters flag those cases and the engine excludes them from the curated highlights. The archived ranking experiment uses the original estimates without these new flags.

## When is an apparent miss misleading?

Use 268 US and 254 Taiwan topics from the earlier recall experiment. A hit requires two reviewers to identify a specific lead on the same list. For each prefix of the original 88 lists, count topics with zero hits that later turn up among the final 36 lists. These are historical samples from two providers. The last 36 lists are disjoint from each prefix. The catalogs were developed retrospectively, so the test is exploratory.

| Initial lists | US missed, then recalled | Taiwan missed, then recalled | US mean squared error | Taiwan mean squared error |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 30 | 28 | .00577 | .01457 |
| 12 | 14 | 10 | .00286 | .00622 |
| 36 | 6 | 4 | .00130 | .00408 |
| 52 | 3 | 3 | .00115 | .00296 |

Mean squared error compares each topic's raw hit rate with its final-sample hit rate. Adding 24 lists after the first 12 reduced the number of misses that resurfaced by 14. Another 16 reduced it by four. We chose 36 independent 24-idea lists as a repeatable measurement panel. It is separate from the open-ended search and imposes no cap on discoveries. The historical half-count smoothing performed worse as a predictor here. We display counts first and retain smoothing only to express finite discovery surprise in bits. The prompts, coders and model mix can differ in new runs. Zero recall is weak evidence of novelty.

## Can the measurement distinguish delay from disappearance?

Generate 150 pairs of synthetic event-time distributions at each horizon. Vary modes, dispersion and non-attainment independently. Take 200 observations per arm, including misses. Compare the true difference in average waiting time capped at the horizon with estimates from grouped dates. The table gives mean absolute measurement error in days.

| Days forecast | Earlier intervals | Refined intervals | Discarding misses |
| ---: | ---: | ---: | ---: |
| 90 | 4.40 | 2.15 | 15.78 |
| 365 | 20.02 | 0.95 | 69.16 |
| 1,096 | 26.85 | 0.70 | 190.82 |
| 1,826 | 92.72 | 1.51 | 294.60 |

Discarding misses estimates a different quantity. That column shows how far it can move from the full-population answer. Keep both estimates. All simulated mean differences lay inside the reported interval bounds. Tests also exhaust 625 small pairings with ties, grouped dates and right censoring. These calculations give the engine known masses. Real models may estimate finer bins poorly. No observed gain in live forecast accuracy follows from this exercise.

## Reproduction notes

`tools/effect_fixture.py` extracts only numeric records from local archives. Cuba rows contain the two runs in chronological order, each with two seat pairs of opening and alternative percentages. Each recall row contains hit counts in the first 2, 12, 36 and 52 lists, then in the final 36. The random generator for date experiments is seeded by horizon length. Keep the snapshots out of the portable skill.
