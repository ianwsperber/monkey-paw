# Developing Monkey Paw

The executable protocol lives in [engine](plugins/monkey-paw/skills/monkey-paw/engine). Keep [SKILL.md](plugins/monkey-paw/skills/monkey-paw/SKILL.md) a thin launcher. The repository entry points and both plugin manifests use that directory. Research prompts should stay case independent. Run the Python commands from the repository root with Python 3.9 or later. Install NumPy in your Python environment for simulation and the end-to-end test. Live research also needs the selected provider CLI and credentials. Tests use frozen numerical snapshots and synthetic worker responses and spend no provider usage.

## Run a local study

Ask your assistant to launch the full team with the skill. To launch a live study yourself, substitute your active model ID and provider in the command below. This example uses a hypothetical event. Adjust the cutoff to a date for which evidence is available.

```sh
python3 plugins/monkey-paw/skills/monkey-paw/engine/paw.py run --live \
  --provider codex --model MODEL_ID \
  --event "A major shipping route closes for 30 days" \
  --as-of 2026-12-30 --start 2027-01-01 --months 12 \
  --focus "Delivery times for European manufacturers" \
  --alternative "The route stays open under otherwise identical conditions"
```

The command makes real provider calls. Read [the runner guide](plugins/monkey-paw/skills/monkey-paw/RUNNER.md) for recovery, offline replay, outputs and opt-in matched comparisons. Use the exact release that created an existing study. Never upgrade an active runner in place.

## Changing the method

1. `discovery.py` runs two independent open, systematic, unrestricted and milestone searches per study, preserving 2 × (10 + 12 + 10 + 6) tests. Each requested focus gets two additional investigations. Blind nominations and unrestricted surprises only receive the core evidence. A separate verifier records a decision on every source. The panel planner replaces the original manual choice of event definitions and ten comparison endpoints.
2. `core.py` separates logarithmic discovery reminders from mandatory decision checks and first-occurrence intervals. One year uses days 7, 30, 90, 180 and 365. Later annual checkpoints double until the horizon. The two cumulative paths must be nested and monotone. The four-state branch condition is day 30 or earlier for a short study.
3. `forecast.py` elicits both independent panels, ten endpoints across all four states, direct estimates, five signals against twelve targets and conditional estimates for later exploratory tests. Pool joint probability mass before conditioning.
4. `review.py` anonymizes tests, calculates quality and duplicate groups, reviews directed proposals and repeats the search on disconnected nodes. Every proposed logical constraint gets a recorded decision. `worlds.py` applies strict lag rules, proportional curve reconciliation and explicit terminal implications in 100,000 raw and reviewed histories.
5. `paw.py` schedules the challenge and reruns affected pricing, reviews and simulations for new tests. One challenge round cannot certify completeness. `deliver.py` writes the register, coverage, report, explorer and manifest. The explorer includes design system 1.0.0 CSS from the tagged distribution in `engine/view/`.
6. `team.py` shares validation across live collection, recovery and replay. Change the protocol version when breaking compatibility. Keep the release available to replay existing studies. Tests exercise malformed packets, missing work, changed records, blinded prompts, a matched arm and an end-to-end synthetic study.

## Effects and discovery

`effects.py` freezes recall lists and blinded estimates separately. The coding jobs only see anonymous tests and twelve numbered lists per packet. Initial tests and challenge additions both receive priors. `magnitude.py` freezes measurement definitions for the two forecasting seats. `comparisons.py` builds tables and the report from the resulting data. The fine first-occurrence grid retains the original landmarks and adds intervals of max(30, ceil(horizon / 36)) days. The two decision curves use the original widening checkpoint schedule.

Run `python3 benchmarks/compare_effects.py` to [compare the alternatives](benchmarks/EFFECTS.md). These archived and synthetic measurements test the implementation and methodological tradeoffs. They cannot validate a live model's causal claims.

## Numerical regression

`tests/test_cuba.py` checks the original, matched and fresh runs using the numerical fixture in `tests/cuba.json`. Each expected digest comes from an archived outcome array. It compares all 76 reviewed arrays per study, link uses, conditional cells and signal updates. This tests the computations given frozen inputs. New model judgments can differ. The optional maintainer tool `tools/cuba_fixture.py` needs the original local archives. Running the tests needs no private material. Never derive expected hashes from the current simulator.

## Benchmark locally

Run `python3 benchmarks/score.py` for the published baseline. For a new method, pass only [the blind questions](benchmarks/questions.json) to a pre-event model without web or file access. Avoid disclosing the repository, answer file or scores. Freeze the complete predictions before scoring. See [the protocol and JSON layout](benchmarks/README.md).

Keep your own source records, private prompts and benchmark suites under `local/`. For example, create `local/my-panel/questions.json` and `local/my-panel/answers.json` with matching IDs, then use these commands.

```sh
python3 benchmarks/score.py --predictions local/candidate.json
python3 benchmarks/score.py --bank local/my-panel --predictions local/my-panel/candidate.json
```

The first command compares a candidate on the published bank. The second evaluates a custom set of historical studies. For a new study, map the direct forecasts in forecasts.csv to the exact registered tests before resolution. Only use matching definitions and dates. Local folders and generated studies are ignored by Git. Ignore rules do not provide encryption or restrict access by tools. Keep sensitive data outside any shared checkout.

## Verify and package

```sh
python3 -B -m unittest discover -s tests
python3 tools/package.py
python3 benchmarks/preview_effects.py
```

The build creates two small ZIP files in `dist/` from an explicit allowlist. Inspect the files before sharing. The skill ZIP has a single `monkey-paw/` folder. The [portable plugin](https://developers.openai.com/plugins/build/plugins) ZIP contains a root manifest and the same skill under `skills/`. Both include the MIT license. The repository also has a [Claude Code marketplace](https://code.claude.com/docs/en/plugin-marketplaces) and a Codex marketplace. Neither needs a hosted server. With Claude Code installed, run `claude plugin validate . --strict` and `claude plugin validate plugins/monkey-paw --strict`.

When releasing, update both manifest versions together, rebuild from a clean checkout, check the filenames and attach both ZIPs and the illustrative HTML preview to the GitHub release. Publishing to a third-party directory is a separate step. Never include local studies, tool sessions or provider credentials in a release. Keep examples opt-in and separate from the research instructions.

### Score surprises and compare versions

See [the retrospective tests and prospective register](benchmarks/surprise/README.md). After checking a full 0.4 run with its own engine, `python3 benchmarks/surprise/register.py STUDY local/register` exports a compact summary, blind ruling template and frozen rankings. The software can score a copy of the register after deadlines pass. Hold the evidence cutoff fixed when comparing procedures.

For an independent 0.3 vs 0.4 comparison, first check each completed study with its pinned engine. Then run the following commands. The first sends anonymized wording and dates to the same provider team, including the opening and cutoff. The second replays the matching records offline.

```sh
python3 tools/compare_studies.py EARLIER LATER local/review local/comparison --live
python3 tools/compare_studies.py EARLIER LATER local/review local/comparison
```

The tool checks the premise, focus, dates, alternative, effort and model. It compares exploratory tests with the same clock, including the exact start, end and kind. It first accepts unique literal matches after case, whitespace and terminal punctuation normalization. For the remainder two isolated reviewers see every candidate with a compatible clock, in opposite orders. Keep a pair only if both return that single match and neither suggests the target for any other query. Check the wording and preserve the rejected votes. Report any differences in study scope separately from probability differences on comparable items. This procedure cannot isolate the effect of a code change from sampling variation.

### Investigate repeated validation failures

Keep the original engine and failed study. First try a normal resume. For repeated graph failures on 0.3 or 0.4, `python3 tools/retry_diagnostics.py ENGINE_DIRECTORY STUDY_COPY` is an experimental live recovery path. Keep the study's directory name, use a separate working directory and make sure the earlier process has stopped. The command spends provider usage. It runs the pinned engine in a temporary directory and changes only the existing validation feedback sent on retried packets. It can recover earlier errors for the identical input data, name anonymous proposals that conflict with clock windows and explain constraints on joint simulation. All proposals still get reviewed. No saved answers are replaced. The original engine must pass `check` afterward.

Review the resulting constraint decisions. Hints about simple dependency structures can favor fewer hard logical constraints. They do not remove questions, impose a cap on research or change the independently nominated probabilistic links. Keep the retry history when assessing methodological differences. A successful replay proves that recorded answers satisfy the engine's checks. It cannot prove that rejected constraints were substantively incorrect.
