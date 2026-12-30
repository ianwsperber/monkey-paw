# Did the biggest revisions materialize?

**Nine of eleven upward surprises happened in the eight dated-evidence cases. Zero of five happened in a separate pivot-only stress test.** These are selected questions in small, correlated retrospective studies. Use a large revision to prompt inspection. Keep the probability visible.

[Plan frozen before ranking](PLAN.md) · [Question wording and blind votes](recall.json) · [Forecasts, rulings and sources](rulings.json) · [Dated inputs](controls.json) · [All ranked rows](results/historical.csv) · [Scores by case](results/historical.json)

## What we tested

The archive preserves 129 fixed questions across eight events. The original offline Claude Opus 4.6 sessions had no tool access. We used their saved probabilities, verified the original input and forecast checksums and retained seven unresolved rulings. An unaided model priced each named question. A structured arm reasoned over a pivot with a small curated packet of earlier evidence. The control ran structured reasoning without that packet. Another 60 tests come from the [separate pivot experiment](../README.md). The newer model did no retrospective forecasting.

For each event take the three largest changes from a prompted prior, with one entry per existing overlap family. Select before resolving and never backfill unknown labels. For an increase, count Yes. For a decrease, count No. Also compare the average probability assigned to that answer before and after research. The Brier and natural log losses always use the literal outcome. They are lower for better predictions. The table gives equal weight to each event. There are three resolved tests per event here.

| Selection | Direction correct | Up and Yes | Down and No | Prior → revised probability of that direction | Prior → revised Brier |
|---|---:|---:|---:|---:|---:|
| Jensen–Shannon divergence | 17/24 | 9/11 | 8/13 | 35.8% → 66.9% | .444 → .273 |
| Absolute percentage points | 16/24 | 8/9 | 8/15 | 36.3% → 67.7% | .367 → .236 |
| Shared change with the control | 15/24 | 6/8 | 9/16 | 42.3% → 65.2% | .263 → .236 |
| Highest probability in the revised direction | 16/24 | 8/10 | 8/14 | 75.5% → 87.6% | .308 → .271 |
| Divergence on the three pivot banks | 2/9 | 0/5 | 2/4 | 43.7% → 61.1% | .161 → .314 |

The first two lists share 20 of 24 questions. Use signed percentage points for a concise explanation. Keep the divergence ranking available to audit sensitivity to changes near zero and one. The lists have different difficulty, so compare each loss with its own prior. The pivot banks have a different model procedure, task mix and baseline. They are a warning against generalization, not a randomized comparison.

All seven top-divergence upward revisions from below 50% materialized. Three were Oscar winners. Artemis Q05 rose from 3% to 84.68% for observing a total eclipse and resolved Yes. The same team's distance record (Q03) fell from 90% to 32.24% and also resolved Yes. In Sanriku Q09 the forecast of a warning or advisory persisting to midnight rose from 68% to 92.75% and resolved No. See the original [ruling notes](rulings.json). These are scores against archived labels, without new fact checking.

## Did the forecaster think of it unaided?

Two isolated Codex GPT-6.3 Astra high reviewers used the v0.4 matching routine. They saw the premise, dates, anonymous tests and two 12-idea lists. They saw no prices or answers. The reviewers share a model and may know the history. A strict miss requires **neither** to find a specific lead on either list. This shorter proxy is easier to miss than the live study's 36 lists of 24.

Of 122 resolved questions, two probabilities were unchanged. Of the other 120, 85 were strict misses. The changed direction was correct on 47/85 misses and 18/35 others. With the looser criterion of no matching list in common, it was 47/86. On the 24 headline revisions, 12 of 18 strict misses moved in the right direction. These comparisons give little reason to treat rarity in brainstorming as a confidence bonus. Among all 34 increased strict misses, 25 occurred. Their mean forecast was 49.3%. The subset was selected retrospectively from a curated question bank, so no general correction follows.

## What survived iteration?

| Estimate on all 122 rulings | Equal-event Brier | Log loss | Events improving both vs informed |
|---|---:|---:|---:|
| Unaided | .3022 | .8985 | 2/8 |
| Structured without packet | .2797 | .8458 | 4/8 |
| Informed | **.2466** | **.7257** | — |
| Halfway to informed | .2621 | .7607 | 3/8 |
| Update only when both structured estimates move the same way | .2602 | .7767 | 4/8 |
| Weight learned on all other events | .2482 | .7295 | 0/8 |

The fitted weight minimizes event-average Brier along the segment from unaided to informed. Holding out the entire event prevents borrowing its labels. Equally weighting overlap families gave .2542 informed vs .3177 unaided. Excluding Iran gave .2530 vs .3179. Even assigning all unknowns against the informed forecast left a .0519 Brier advantage over unaided. On the [pivot banks](results/pivot.json) the held-out weight went to zero and recovered the direct baseline. No update rule cleared the adoption test across the evidence cases. Keep the original estimates.

An [exploratory follow-up](results/controls.json) separated the input changes. Structured reasoning without notes gave 13/24 correct directions on its largest revisions. Adding dated notes to that procedure gave 16/24 and improved Brier on four of eight events. Only three events also had a direct forecaster with the very same notes. There, adding structure changed Brier from .3104 to .3108 and log loss from .8998 to .9165. The apparent overall gain could largely reflect access to useful evidence. The packets were selected retrospectively. Some outcomes, including Iran, were already known to the curator.

This tests **revisions** and **recall**. No single observed history supplies the unobserved alternative needed to score causal uplift. The historical banks were chosen separately from the brainstorming lists and do not measure every discovery or false alarm. For a prospective check, lock the entire list and the headline selections before resolution, then publish both misses and hits.

## Reproduce

Run `python3 -B benchmarks/surprise/evaluate.py` from the repository root. It uses the public fixtures only. The [builder](../../tools/historical_inputs.py) is for maintainers with the original local archive and frozen coding records. Log loss clips at .001 and .999. Ties to 12 decimal places use test ID. Family weighting divides an event equally over groups and a group equally over resolved members. Sensitivity bounds keep the fitted weights fixed. Null outcomes remain in the selections.

## Freeze an actual v0.4 forecast

After the engine's offline check, run the first command below. Publish the register in version control before resolving any questions. Retain the exact effects.json alongside it. A separate adjudicator gets the premise, observation dates and a copy of blind.csv with no prices or ranks. They should preserve the questions and fill only outcome (0, 1 or blank), source and reason. Leave unresolved items blank and document the limitation. Use the second command with the last **fully elapsed** day. The scorer requires dated windows to have closed even for apparent early successes.

```sh
python3 benchmarks/surprise/register.py STUDY local/register
python3 benchmarks/surprise/register.py STUDY local/register --rulings local/filled.csv --through YYYY-MM-DD
```

The register covers the exploratory tests in both versions' forecasts.csv. It excludes the separate decision panel, signals and branch-implied endpoint forecasts. Each ranking in lock.json covers the full eligible list with one test per engine family. Top three and top ten are fixed views, never quotas on discovery. Engine families can miss duplicates across batches. The revision ranking uses absolute percentage points with ties broken by ID. Divergence is a sensitivity check. The overlooked-effect ranking requires both reviewers to miss all lists and both seats to agree on the effect direction. Order those by the smaller absolute shift. The effect ranking takes absolute differences regardless of agreement. Rulings score the opening probabilities against the prompted priors. Direction always refers to the revision, even in effect-selected subsets. Ties contribute to proper scores but have no direction.

For downstream readers, summary.json separates three ideas.

- **Effect** shows the alternative, the scenario and one signed difference in percentage points or the original measurement unit. Unsupported comparisons have no headline difference. An opposite-sign warning preserves disagreement.
- **Waiting** shows the difference in expected time through the deadline, including failures to arrive. The range allows all dates within each time bin. It measures date ambiguity only. A positive value means longer under the scenario. If the range crosses zero, avoid directional claims.
- **Why inspect this** shows whether neither reviewer saw the lead on any unaided list, and how far research moved the prompted prior in percentage points. Neither increases the forecast automatically.

The full study retains distributions, citations, panel disagreement, attainment, timing among successes, decomposition, bounds and sensitivity rankings. The compact export changes no probability or user interface.

The compact view also flags `cumulative_conflict` when two by-tests share the same wording and start day but a later direct estimate is lower in either world. Run `python3 benchmarks/surprise/clocks.py STUDY` to see the affected pairs. This checks consistency across different rows, independently of the simulator's within-row timing and accepted hard constraints. It cannot find all rephrasings. Inspect the definitions before interpreting a series. The warning leaves all original probabilities and ranks intact.
