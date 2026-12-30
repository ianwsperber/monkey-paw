# Monkey Paw

Give your AI assistant an event and a time horizon. Monkey Paw guides it through a fresh investigation of pivotal decisions, possible worlds and surprising downstream effects.

> A major shipping route closes for a month. What could happen over the next year? Quantify delays for manufacturers in Europe and look for consequences elsewhere that I might miss.

[Download the skill](https://github.com/ianwsperber/monkey-paw/releases/latest/download/monkey-paw-skill.zip) · [Read the instructions](plugins/monkey-paw/skills/monkey-paw/SKILL.md) · [Explore the Cuba forecast](https://ianwsperber.com/monkey-paw/cuba-escalation)

## Start a study without cloning

**Any chat assistant.** Copy the [plain research instructions](https://raw.githubusercontent.com/ianwsperber/monkey-paw/main/plugins/monkey-paw/skills/monkey-paw/SKILL.md) into a new chat, add your question and ask it to run the study. Choose an assistant with access to current sources. It can deliver the forecast in chat without installing anything.

**Claude.** Download the [skill ZIP](https://github.com/ianwsperber/monkey-paw/releases/latest/download/monkey-paw-skill.zip), review it, then [upload the skill](https://support.claude.com/en/articles/12512180-use-skills-in-claude). Ask Claude to use Monkey Paw.

**ChatGPT.** If your workspace offers [skill uploads](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), use the same ZIP under Skills → Add → Upload from your computer. Otherwise use the plain instructions. The plugin package on GitHub is for distribution and testing. It is not a public directory listing.

**Claude Code.** Install from this repository's marketplace.

```text
/plugin install monkey-paw --marketplace ianwsperber/monkey-paw
```

**Codex CLI.** Add the marketplace and install its plugin.

```sh
codex plugin marketplace add ianwsperber/monkey-paw
codex plugin add monkey-paw@monkey-paw-tools
```

If you already have a checkout, open it in Codex or Claude Code and ask for a study. The project instructions point to the same workflow. One installation route is enough.

## What you get

- A dated scenario, observable tests, supporting sources and an explicit account of what remains uncertain.
- Pivotal worlds with probabilities that add up to 100%, plus outcomes that can overlap. See which early signals would change the forecast.
- Open research, a systematic review across domains and a separate investigation of each requested focus.
- For impact questions, a comparison against an explicitly defined alternative on the same dates.

Each request starts fresh by default, even if someone previously studied the topic. Ask explicitly to review, extend or compare an existing report. A longer horizon alone never selects a previous run.

Your assistant does the research using its own capabilities. The optional Python helper separates research prompts, creates a fresh working directory and checks the resulting probability tables. It makes no network calls, installs no software and requires no API keys. Your host's access, costs and privacy settings still apply.

## How reliable are the estimates?

These are judgmental forecasts. A coherent set of numbers can still be wrong. In a small [historical benchmark](benchmarks/README.md), independent direct estimates beat an automated two-pivot tree on all three events at the opening. Monkey Paw keeps direct estimates visible alongside estimates implied by the branches. The benchmark tests a component of the method. It does not establish the accuracy of a new study or of your chosen assistant.

[Example and data](examples/cuba/README.md) · [Development and local benchmarking](DEVELOPMENT.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE)
