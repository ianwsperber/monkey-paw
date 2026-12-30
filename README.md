# Monkey Paw

Give your AI assistant an event and a time horizon. Monkey Paw launches a team of isolated researchers for a fresh investigation of pivotal decisions, possible worlds and surprising downstream effects.

> Use Monkey Paw and launch the full research team. A major shipping route closes for a month. What could happen over the next year? Quantify delays for manufacturers in Europe and look for consequences elsewhere that I might miss.

[Download the skill](https://github.com/ianwsperber/monkey-paw/releases/latest/download/monkey-paw-skill.zip) · [Read the instructions](plugins/monkey-paw/skills/monkey-paw/SKILL.md) · [Explore the Cuba forecast](https://ianwsperber.com/monkey-paw/cuba-escalation)

[Compare two independent chip-control studies](research/chip-controls-2027/README.md) · [Did the biggest historical revisions materialize?](benchmarks/surprise/README.md)

## Start a study without cloning

Use a host that can run isolated sessions through the authenticated Codex or Claude CLI, with web access for evidence, Python 3.9+ and NumPy on macOS or Linux. **A full study uses many model calls.** Both panels use the current provider and model at high effort by default. Ask for another effort level if desired. A second provider requires your explicit request or approval. The researcher must stop and explain if it cannot launch the whole team.

**Claude Code.** Install from this repository's marketplace.

```text
/plugin install monkey-paw --marketplace ianwsperber/monkey-paw
```

**Codex CLI.** Add the marketplace and install its plugin.

```sh
codex plugin marketplace add ianwsperber/monkey-paw
codex plugin add monkey-paw@monkey-paw-tools
```

**Skill ZIP.** Install the archive in a compatible host with the same execution capabilities. Uploading instructions to a chat without the matching CLI and local execution cannot run a study.

If you already have a checkout, open it in Codex or Claude Code and ask for a study. The project instructions point to the same workflow. One installation route is enough.

## What you get

- A dated scenario, observable tests, supporting sources and an explicit account of what remains uncertain.
- Pivotal worlds with probabilities that add up to 100%, plus outcomes that can overlap. See which early signals would change the forecast.
- Open research, a systematic review across domains and a separate investigation of each requested focus.
- For impact questions, a comparison against an explicitly defined alternative on the same dates.

[Try the interactive preview with illustrative data](https://github.com/ianwsperber/monkey-paw/releases/download/v0.4.0/monkey-paw-effects.html). Open the downloaded HTML file locally.

In the **Effects** view you can rank outcomes by their change in probability, relative shift, days gained or lost, or how rarely an unaided researcher thought of them. Compare both timing curves, the chance of missing a deadline and estimates in the requested units. An overlooked outcome can be likely once someone thinks to ask about it.

The full protocol includes 36 separate unaided lists, two independent reviews of each list against the questions, and blind probability estimates before informed pricing. This increases model usage. [Read the experiment results](benchmarks/EFFECTS.md) and [interpret the measures](plugins/monkey-paw/skills/monkey-paw/RUNNER.md#counterfactual-comparisons-in-04).

Each request starts fresh by default, even if someone previously studied the topic. Ask explicitly to review, extend or compare an existing report. A longer horizon alone never selects a previous run.

One command runs the full study. The engine preserves 76 exploratory questions before adding focus, branch and challenge findings. A separate panel tracks defining decisions and outcomes at widening intervals. For a year it checks days 7, 30, 90, 180 and 365. See what remains likely after a quiet month, compare the two forecasters, and filter 100,000 simulated histories by event and date.

Open the generated **index.html** locally. The accompanying report, dated resolution register, estimates, reviews and timing checks stay together. The same engine can [resume a study and verify it offline](plugins/monkey-paw/skills/monkey-paw/RUNNER.md) using recorded calls. Completing missing calls requires provider access.

Study contents and prompts are sent to the selected provider. Evidence workers can search the web. Local results include prompts, replies and estimates. Your provider's usage limits, costs and privacy terms apply. The package does not publish results.

## How reliable are the estimates?

These are judgmental forecasts. A coherent set of numbers can still be wrong. In a small [historical benchmark](benchmarks/README.md), independent direct estimates beat an automated two-pivot tree on all three events at the opening. Monkey Paw keeps direct estimates visible alongside estimates implied by the branches. The benchmark tests a component of the method. It does not establish the accuracy of a new study or of your chosen assistant.

[Example and data](examples/cuba/README.md) · [Development and local benchmarking](DEVELOPMENT.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE)
