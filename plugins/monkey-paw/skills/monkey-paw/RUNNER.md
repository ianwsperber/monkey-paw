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

Only for an explicit matched comparison of a completed 0.3 study, use the following command. It verifies the source and creates a separate directory, holding discovery, evidence, question order, reviews, accepted links and constraints fixed. It elicits new estimates and reports exploratory changes in changes.csv. An explicitly requested independent comparison instead starts a fresh run and freezes it before looking at previous work.

```sh
python3 -B "$PAW" match "$STUDY" --live --provider "$PROVIDER" --model "$MODEL" --effort "$EFFORT"
```

## Reading results

- report.md and the offline index.html summarize checkpoint states, endpoint probabilities, early signals and exploratory outcomes. Use a modern browser with DecompressionStream support. The checkpoint panel and the simulated exploratory questions are separate estimates. Selecting a simulated history conditions on observations. It does not force a policy intervention.
- checkpoints.csv shows cumulative narrow and inclusive broad forecasts and the chance remaining if each event has yet to occur. paths.json holds the two complete panels. Conditional tables use the early anchor day. The final cumulative probability minus the current cumulative probability, divided by the remaining probability mass, gives the later chance after a quiet interval. No exponential hazard is imposed.
- signals.csv gives one-signal updates. Correlated signals cannot be multiplied together. forecasts.csv includes both estimates, disagreement, direct and alternative values, and branch-implied gaps where applicable. Probabilities are fractions except for columns marked pct or pp. Copy benchmark.csv outside the frozen outputs before recording outcomes.
- coverage.json, quality.json, network.json, audit.json and the constraints files document review decisions, unconnected tests, timing checks and projection changes. Raw and reviewed NPZ files store first qualifying interval ends, with 32767 for absence. Review the assumptions behind terminal relationships.
- complete.json records hashes. calls.csv indexes the private prompts and responses under calls/. Do not publish raw work without permission.
