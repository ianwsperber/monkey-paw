# Full research engine

Run `python3 -B "$PAW" run --help` for arguments. PAW is the absolute path to `engine/paw.py`. Each invocation of `run --live` creates a unique directory under `studies/` in the current working directory. The launcher never selects a prior study by topic. Do not install it in a results directory.

## Execution

- Use `--provider codex` or `--provider claude` with a full model ID supported by the local CLI. Both seats default to that model. Each call starts in a new temporary directory. The sessions can share model biases. Codex must report the requested reasoning effort. Claude may only expose the requested setting. Model aliases can fail the identity check.
- Specify `--effort medium` or another supported level only when requested. A second provider requires explicit authorization and both `--collaborator` and `--collaborator-model`. The same effort applies to both. Default concurrency is eight. Changing `--parallel` changes the queue width only.
- Dates are ISO calendar dates. An intraday cutoff needs a timezone, for example `2026-01-01T09:00:00Z`. It cannot fall on a later calendar day than the start. The engine checks publication dates and asks the verification worker to check availability at the cutoff. Source metadata alone cannot establish historical availability. Live search is unsuitable for a blind historical benchmark.
- Use a horizon of at least two days. Day 1 is the first forecast date. A by-test is cumulative, an at-test measures a state, and a during-test measures a specific interval. Later publication does not extend the observation window.

## Recovery and comparisons

```sh
python3 -B "$PAW" resume "$STUDY" --live
python3 -B "$PAW" check "$STUDY"
```

Resume reuses validated worker records. It dispatches missing calls only. Malformed responses get up to two corrective retries per invocation. Failures are retained in invalid/ when available. Provider failures stop the run. Preserve the folder and report the exact error if recovery fails. Use the release that created the study. A check is offline and replays every required recorded response, both world arrays and generated outputs. It cannot verify the truth of a source or detect every form of fabrication. Do not move a study into a differently named directory.

Only for an explicit matched comparison of a completed 0.4 study, use the following command. It verifies the source and creates a separate directory, holding discovery, recall lists and coding, measurement definitions, evidence, question order, quality reviews, accepted links and constraints fixed. It elicits new estimates and reports exploratory changes in changes.csv. An explicitly requested independent comparison instead starts a fresh run and freezes it before looking at previous work.

```sh
python3 -B "$PAW" match "$STUDY" --live --provider "$PROVIDER" --model "$MODEL" --effort "$EFFORT"
```

## Reading results

- report.md and the offline index.html summarize checkpoint states, endpoint probabilities, early signals and exploratory outcomes. Use a modern browser with DecompressionStream support. The checkpoint panel and the simulated exploratory questions are separate estimates. Selecting a simulated history conditions on observations. It does not force a policy intervention.
- checkpoints.csv shows cumulative narrow and inclusive broad forecasts and the chance remaining if each event has yet to occur. paths.json holds the two complete panels. Conditional tables use the early anchor day. The final cumulative probability minus the current cumulative probability, divided by the remaining probability mass, gives the later chance after a quiet interval. No exponential hazard is imposed.
- signals.csv gives one-signal updates. Correlated signals cannot be multiplied together. forecasts.csv includes both estimates, disagreement, direct and alternative values, and branch-implied gaps where applicable. Probabilities are fractions except for columns marked pct or pp. Copy benchmark.csv outside the frozen outputs before recording outcomes.
- coverage.json, quality.json, network.json, audit.json and the constraints files document review decisions, unconnected tests, timing checks and projection changes. Raw and reviewed NPZ files store first qualifying interval ends, with 32767 for absence. Review the assumptions behind terminal relationships.
- complete.json records hashes. calls.csv indexes the private prompts and responses under calls/. Do not publish raw work without permission.

## Counterfactual comparisons in 0.4

The opening and alternative must specify the difference being measured. A whole policy regime versus removing it is a different question from adding one provision versus leaving prior rules in force. Fix initial history, the observation standard and the dates. Allow subsequent reactions to evolve separately. Report the actual contrast and flag things it cannot isolate.

- **Effects.** Open Effects in index.html or use effects.csv. The same binary outcome has two direct estimates, a signed change in percentage points and a probability multiple where defined. Each seat's change is available. Decision checkpoints use the nested panel probabilities. A premise that determines the outcome can generate a large mechanical difference. Either reviewer can flag an unfair or definitional comparison. Curated highlights include only usable, comparable exploratory questions, with one representative per family. Every estimate remains searchable. Filtering simulated histories does not change these comparisons.
- **Magnitudes.** The planner links each focus to observable tests in magnitudes.json. Comparable quantities have a fixed unit, time window and population. Each seat reports a mean and 10th, 50th and 90th percentiles for each world, or abstains with reasons. Only the two means are averaged. Pooled effects require both seats. magnitudes.csv is created when a quantity is proposed. Quantiles of the difference would require assumptions about joint outcomes.
- **Timing.** timing.csv holds the two cumulative probability curves. effects.json includes per-world non-attainment, median intervals when reached, and waiting times. The mean uses interval midpoints. It counts days of waiting from day 1, with an event on day 1 contributing zero days and a miss contributing the entire window. Positive change means later under the opening. The lower and upper limits allow any day inside a bin. They do not measure uncertainty in the probabilities. The possible fractions earlier and later allow every pairing consistent with the two grouped distributions. A missed deadline ranks after all observed dates. Two misses tie. There is no assumption of independence or identical ranks.
- **Separating timing from incidence.** Among successes alone, the groups can differ. Multiply the difference in their mean dates by the average success probability to obtain speed_days. The remaining part, incidence_days, equals the change in miss probability times the gap between the day after the deadline and the average of the two success dates. These terms sum to the full waiting-time change when both arms have some successes. If timing is unavailable the field stays blank. A state or interval measurement has no inferred first occurrence.
- **Discovery.** Before research, 36 isolated sessions each generate 24 ideas from the opening alone. Two reviewers independently cite leads for anonymized tests on those lists. hits counts lists matched by both and either counts the union. Discovery bits equal −log₂((hits + 0.5) / (lists + 1)). Zero hits cannot establish novelty. The raw lists and citations are in recall.json and recall-matches.json. The overlooked view requires no hits from either reviewer and agreement on the sign of the effect. In the report those outcomes are ordered by the smaller of the two absolute changes.
- **Revision.** Once an exact question exists, two isolated estimates without the research packet are frozen before its evidence-informed pricing. The blind sessions receive the premise and a batch of anonymous questions. The change in percentage points and Jensen–Shannon divergence in bits compare pooled Bernoulli estimates. Even an identical prompt can yield different answers. Revision alone does not identify which evidence caused an update.

## Large reports in 0.4.1

A study can exceed the provider's message limit after prices and simulations are frozen. Above one million serialized characters the reporting stage divides the catalog by test ID, keeping each test, its effect and every associated measurement together. Each briefing worker also receives the shared evidence, panel, critique, rankings and focus. The final writer receives all briefs and the raw rows they cite. If those rows still exceed capacity, the writer gets every brief and a numerical index of the cited forecasts and quantity means rounded to six decimals. Each test points to its brief. Full precision and uncertainty remain in the original data. Inspect briefs.json to audit coverage and selection. The engine stops if one test plus shared material, or the combined cited rows, exceeds capacity. No test is removed from the original study.

A stopped 0.4.0 study with an oversized synthesis request and no accepted synthesis can use 0.4.1 on a preserved copy. Verify every pre-existing file hash and use 0.4.1 for subsequent resume and check. The patch leaves earlier prompts and probabilities alone. Existing single-call reports replay with their original input.
