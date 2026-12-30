# Developing Monkey Paw

The portable workflow lives in [SKILL.md](plugins/monkey-paw/skills/monkey-paw/SKILL.md). Edit it once. The repository entry points and both plugin manifests use that directory. Research prompts should stay case independent. Run the Python commands from the repository root with Python 3.9 or later. Install NumPy in your Python environment for simulation and the end-to-end test. Live research also needs the selected provider CLI and credentials. Tests use synthetic responses and spend no provider usage.

## Run a local study

Ask your assistant to launch the full team with the skill. To test workspace creation yourself, substitute your active model ID and provider in the command below. This example uses a hypothetical event. Adjust the cutoff to a date for which evidence is available.

```sh
python3 plugins/monkey-paw/skills/monkey-paw/scripts/paw.py new \
  --provider codex --model MODEL_ID \
  --event "A major shipping route closes for 30 days" \
  --as-of 2026-12-30 --start 2027-01-01 --months 12 \
  --focus "Delivery times for European manufacturers" \
  --alternative "The route stays open under otherwise identical conditions"
```

Each invocation prints a unique path under `studies/`. A second invocation starts over. To resume a particular run, give your assistant its exact path and say to resume. Keep the original study definition intact. Workspace creation alone does no research. The lead runs all four stages with team.py in the skill scripts directory. Only --live dispatches missing calls. The default panel consists of two isolated sessions per task on the current provider at high effort. The sessions can share model biases. Record a second provider only with explicit permission. No solo execution path exists.

Follow the launch, handoff, review and delivery instructions in the [format guide](plugins/monkey-paw/skills/monkey-paw/FORMAT.md). Substitute the actual directory for RUN below.

```sh
python3 plugins/monkey-paw/skills/monkey-paw/scripts/paw.py check studies/RUN
```

Review every gap between the independently estimated probability and the one implied by the worlds. Check whether the branch event is actually earlier, whether the conditional estimates describe the same endpoint and whether the most consequential risks were covered. The report should account for remaining discrepancies.

## Benchmark locally

Run `python3 benchmarks/score.py` for the published baseline. For a new method, pass only [the blind questions](benchmarks/questions.json) to a pre-event model without web or file access. Avoid disclosing the repository, answer file or scores. Freeze the complete predictions before scoring. See [the protocol and JSON layout](benchmarks/README.md).

Keep your own source records, private prompts and benchmark suites under `local/`. For example, create `local/my-panel/questions.json` and `local/my-panel/answers.json` with matching IDs, then use these commands.

```sh
python3 benchmarks/score.py --predictions local/candidate.json
python3 benchmarks/score.py --bank local/my-panel --predictions local/my-panel/candidate.json
```

The first command compares a candidate on the published bank. The second evaluates a custom set of historical studies. For a study created by the helper, map the direct forecasts in the ledger to the exact registered tests before resolution. Only use matching definitions and dates. Local folders and generated studies are ignored by Git. Ignore rules do not provide encryption or restrict access by tools. Keep sensitive data outside any shared checkout.

## Verify and package

```sh
python3 -B -m unittest discover -s tests
python3 tools/package.py
```

The build creates two small ZIP files in `dist/` from an explicit allowlist. Inspect the files before sharing. The skill ZIP has a single `monkey-paw/` folder. The [portable plugin](https://developers.openai.com/plugins/build/plugins) ZIP contains a root manifest and the same skill under `skills/`. Both include the MIT license. The repository also has a [Claude Code marketplace](https://code.claude.com/docs/en/plugin-marketplaces) and a Codex marketplace. Neither needs a hosted server. With Claude Code installed, run `claude plugin validate . --strict` and `claude plugin validate plugins/monkey-paw --strict`.

When releasing, update both manifest versions together, rebuild from a clean checkout, check the filenames and attach both ZIPs to the GitHub release. Publishing to a third-party directory is a separate step. Never include local studies, tool sessions or provider credentials in a release. Keep examples opt-in and separate from the research instructions.
