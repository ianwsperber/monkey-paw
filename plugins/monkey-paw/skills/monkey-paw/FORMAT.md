# Working files

Run the optional Python 3.9+ helper from the working directory for this request. It creates a unique directory under `studies/`. Dates are inclusive. Month durations end immediately before the same day in the target month, or on its final day if the day does not exist.

1. Read `study.json` to confirm the event, evidence cutoff, dates, focuses and alternative. Keep it unchanged. Send only the relevant Markdown packet to each authorized isolated worker. In a single session, perform the open pass before the systematic and directed ones. Save supporting research within this directory.
2. Fill `ledger.json`. Preserve its study ID and all pass keys, including each focus. Give each pass a substantive summary and cite any detailed notes. Document the level of actual independence, coverage gaps and unresolved hypotheses in `limitations`.
3. Add keyed `sources`, each with `url`, publication `date` (YYYY-MM-DD) and `finding`. Use evidence available at the cutoff. Put the pivotal observation date in `checkpoint`. In `worlds`, map mutually exclusive and exhaustive descriptions at that checkpoint to probabilities. All probabilities are fractions from 0 to 1.
4. Each entry in `outcomes` has a unique observable `test`, deadline `by`, central direct probability `p`, `sources` (an array of source keys) and `mechanism`. Include `alternative` for every matched test if the study has a comparison. Discuss unmatchable measures in the narrative. For downstream tests include `given`, mapping every world name to the conditional probability of the same test. Include at least one when time remains after the checkpoint. For multiple stages record further dated paths in the report.

A single illustrative outcome for a hypothetical two-world partition might look like this. Use the actual study's evidence and estimates.

```json
{
  "test": "The operator publishes a revised completion date at least 30 days later than the original schedule.",
  "by": "2030-06-30",
  "p": 0.37,
  "alternative": 0.19,
  "given": {"Funding approved": 0.15, "Funding not approved": 0.70},
  "sources": ["record", "comparison"],
  "mechanism": "The supplier reservation expires before the next funding vote."
}
```

5. Write the sourced `report.md` and run `check` on that directory. This regenerates only `probabilities.csv`. The direct estimate stays intact. The implied estimate is the sum of each world weight times its conditional probability. The gap is implied minus direct, in percentage points. The comparison difference is direct minus alternative. Investigate discrepancies and describe consequential disagreements. Validation checks structure, dates, references and arithmetic. Research quality, mutual exclusivity, chronology within a window and the truth of a citation still require review.
