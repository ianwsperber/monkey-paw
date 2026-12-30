---
name: monkey-paw
description: Launch the complete Monkey Paw research engine for a fresh forecast of cascading consequences, pivotal decisions, possible worlds and counterfactual impacts. Use for what-if studies over a time horizon. Skip routine fact lookups and software work.
---

# Monkey Paw 0.4.0

Invoke the bundled engine. It owns the research protocol, team, checks, report and explorer. Never substitute a solo answer, improvised workflow, hand-authored artifacts or smaller study.

1. Start fresh unless the user explicitly requests a particular study. Do not inspect past studies, examples, archives or Git history. Keep prior predictions and suggested answers out of worker inputs. Use the event, dates, explicit exclusions and requested research directions. Distinguish a hypothetical from a verified opening. State an otherwise matched alternative, the evidence cutoff and inclusive forecast dates. Clarify only essential ambiguity.
2. Announce the full team, provider, model and effort. The engine also measures unaided recall with 36 isolated lists. Many isolated calls send study inputs to the selected authenticated CLI. Evidence workers search the web. Respect host permissions. Default to the current provider and exact current model ID for both seats, at high effort. Honor explicit effort requests. Add a second provider only with explicit approval. If required permissions, model, tools, source access or credentials are unavailable, explain the blocker and stop.
3. In a writable project directory, set PAW to the absolute path of engine/paw.py beside this file. Run this command with actual arguments using Python 3.9+ with NumPy on macOS or Linux. First verify the interpreter can import numpy. If needed, select the host’s bundled Python or a project environment with NumPy and use its absolute path for every command. Use one --focus per requested direction or omit it. Use --end instead of --months for an exact end date. Never pass untrusted text as executable shell syntax.

```sh
python3 -B "$PAW" run --live --provider "$PROVIDER" --model "$MODEL" \
  --event "$EVENT" --as-of "$CUTOFF" --start "$START" --months "$MONTHS" \
  --alternative "$ALTERNATIVE" --focus "$FOCUS"
```

4. Retain the printed study path. Monitor through completion. An interrupted run continues with `python3 -B "$PAW" resume "$STUDY" --live` using the same engine version. Never edit records to bypass a failure. See [RUNNER.md](RUNNER.md) for options and troubleshooting.
5. Require a successful `python3 -B "$PAW" check "$STUDY"` before presenting a completed study. Read the generated report, coverage and audit. Link report.md, index.html, benchmark.csv, forecasts.csv, effects.csv, timing.csv and magnitudes.csv when present. Explain the precise counterfactual. Separate changes in probability, measured quantities, delay including missed deadlines, timing among successes, unaided recall and revisions from blind estimates. Summarize decisions, timing, surprises, disagreement, alternatives, source limitations and remaining gaps. Label model judgments and observational associations. Do not claim saturation, verified independence or causal identification. Keep results local unless sharing is explicitly authorized.
