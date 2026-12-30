# Monkey Paw

Give your AI assistant an event and a time horizon. Monkey Paw launches a team of isolated researchers for a fresh investigation of pivotal decisions, possible worlds and surprising downstream effects.

> Use Monkey Paw and launch the full research team. A major shipping route closes for a month. What could happen over the next year? Quantify delays for manufacturers in Europe and look for consequences elsewhere that I might miss.

[Download the skill](https://github.com/ianwsperber/monkey-paw/releases/latest/download/monkey-paw-skill.zip) · [Read the instructions](plugins/monkey-paw/skills/monkey-paw/SKILL.md) · [Explore the Cuba forecast](https://ianwsperber.com/monkey-paw/cuba-escalation)

## Start a study without cloning

Use a host that can run isolated sessions through the authenticated Codex or Claude CLI, with web access for evidence, Python 3.9+ and NumPy. **A full study uses many model calls.** Both panels use the current provider and model at high effort by default. Ask for another effort level if desired. A second provider requires your explicit request or approval. The researcher must stop and explain if it cannot launch the whole team.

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

Each request starts fresh by default, even if someone previously studied the topic. Ask explicitly to review, extend or compare an existing report. A longer horizon alone never selects a previous run.

The assistant leads the investigation. The launcher runs independent web evidence, open discovery, domain, focused, gap, milestone and pivotal nomination tasks. It sends each worker its own packet through the chosen provider. Two independent panels estimate the direct and conditional forecasts. The lead evaluates disagreements, quality and timing, inspects 100,000 simulated worlds and resolves fresh challenges. The final check replays the required worker records locally.

Study contents and prompts are sent to the selected provider. Evidence workers can search the web. Local results include prompts, replies and estimates. Your provider's usage limits, costs and privacy terms apply. The package does not publish results.

## How reliable are the estimates?

These are judgmental forecasts. A coherent set of numbers can still be wrong. In a small [historical benchmark](benchmarks/README.md), independent direct estimates beat an automated two-pivot tree on all three events at the opening. Monkey Paw keeps direct estimates visible alongside estimates implied by the branches. The benchmark tests a component of the method. It does not establish the accuracy of a new study or of your chosen assistant.

[Example and data](examples/cuba/README.md) · [Development and local benchmarking](DEVELOPMENT.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE)
