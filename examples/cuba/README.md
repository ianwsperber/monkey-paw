# Cuba after the announcement

[Explore the published study](https://ianwsperber.com/monkey-paw/cuba-escalation) · [Forecast table](forecasts.csv) · [Sources and caveats](evidence.json) · [Conditional estimates](paths.json)

This historical snapshot takes the December 28, 2026 US announcement as the opening premise. It leaves subsequent decisions open. The evidence cutoff is early December 28 UTC. The 12-month measurement window runs from December 29, 2026 through December 28, 2027. Continuation of the initial episode does not count as new action.

The two forecasters estimated a **54.5% chance of further US military action** over the year, with a 14.5% chance of a new incursion explicitly aimed at removing the leadership. The latter is a subset of the former. The individual estimates of any further action were 54% and 55%. These are judgments under the stated premise.

## What would change the outlook?

The day-30 states use the first applicable row. Public confirmation requires a government statement or two major news agencies. The last column shows the probability of a published bilateral agreement by day 180 given that first month.

| First month | Share | Agreement |
| --- | ---: | ---: |
| Leadership-removal attempt, including a failed attempt | 6% | 22.5% |
| Other new US action | 30.5% | 15.9% |
| Confirmed substantive talks without new action | 18% | 29.8% |
| Neither new action nor confirmed talks | 45.5% | 6.7% |

An initially quiet month leaves room for escalation. Given no new action in the first 30 days, the probability of subsequent action is about 28%, calculated as (54.5 − 36.5) / (100 − 36.5). These are conditional associations. They do not establish the effect of imposing a choice.

## Files

The 76 exploratory tests in the CSV came from the fresh research run. Values are percentages. The comparison assumes no additional US military action after the announcement. The difference is in percentage points. Start and end are inclusive days from the opening of the measurement window.

The separate four-way exercise in the JSON file uses the same premise, ten fixed outcomes and two model tables. Its IDs are local to that file. Each model has equal initial weight. To recover a conditional estimate, sum the products of the model-specific branch weights and conditional estimates, then divide by the sum of the branch weights. This accounts for disagreement about which worlds are likely. Model order is GPT-6.3 Astra followed by Claude Opus 5.6, both requested at extra-high effort. Some tests include events already observed at the checkpoint.

This is a curated export from the original investigation. The portable skill does not reproduce the original model sessions or interactive simulation. Keep this example separate from new forecasts.
