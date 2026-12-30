# What do U.S. chip controls change over three years?

**The two teams expect the largest AI development delay in China. The clearest result is a tradeoff.** The v0.4 team assigns a lower chance to China reaching a demanding engineering benchmark and a higher chance to a Chinese model clearing a less demanding threshold using exclusively Chinese-designed accelerators. Substitution can increase even while overall progress slows. Both effects are uncertain model judgments.

[Download explorers and study archives](https://github.com/ianwsperber/monkey-paw/releases/tag/study-chip-controls-2027) · [v0.3 report](v0.3/report.md) · [v0.4 report](v0.4/report.md) · [Compact comparison data](register/summary.json) · [Prospective rankings](register/lock.json) · [Historical validation](../../benchmarks/surprise/README.md)

## What the comparison means

Both studies use the [same opening, focus, alternative and cutoff](v0.4/study.json). They forecast January 1, 2027 through December 31, 2029 inclusive using information through December 30, 2026 at 09:09:45 UTC. The comparison removes the in-scope U.S. controls prospectively on January 1 and prevents scheduled ones from taking effect. Both worlds inherit earlier investment, capabilities, laws outside scope and pre-window history. Later policy can evolve in either world. The teams kept uncertain enactments conditional. This design cannot isolate one bill or undo past effects.

The first numerical column below is the removal world. The second retains the regime. Effects subtract removal from continuation. The examples are editorial selections illustrating the three focus questions and an overlooked tail. See the complete [probability table](v0.4/effects.csv), [dates](v0.4/timing.csv) and [measurements](v0.4/magnitudes.csv). All figures are direct pooled forecasts. No outcomes have been observed in this window.

| v0.4 event by the end of 2029 unless specified | Removal | Continuation | Difference | Test |
|---|---:|---:|---:|---|
| EU institutions publicly seek negotiations, exemptions or changes by end 2027 | 20.5% | 90.0% | +69.5 pp | b-focus-0-1 |
| A new EU restriction targeting U.S. goods or operators actually applies under an act naming U.S. chip controls as grounds | 3.15% | 16.5% | +13.35 pp | b-focus-0-25 |
| At least three of ten specified semiconductor firms face new formal Chinese investigations or binding business restrictions | 35.5% | 66.5% | +31 pp | a-focus-1-22 |
| Chinese model reaches 179 of 198 trials on fixed Terminal-Bench 4.1 | 67.0% | 57.5% | −9.5 pp | a-focus-2-33 |
| Chinese model trained exclusively on Chinese-designed accelerators clears 159 of 198 trials with public documentation | 34.0% | 46.0% | +12 pp | a-focus-2-42 |
| Samsung or SK hynix sells control of or permanently ends fabrication at a qualifying mainland Chinese DRAM or NAND facility | 8.5% | 20.75% | +12.25 pp | b-free-3 |

The EU measures have different scopes. Negotiation need not imply retaliation. The Chinese test includes investigations, names ten companies and requires no proof of motive. The panel's mean number of companies affected rises from 1.25 to 2.85 (m552). The last row requires a facility with at least 50,000 wafer starts per month before the event. Neither reviewer found the lead on any of 36 unaided lists. The two probability differences were +9.5 and +15 points. Given the question, the unaided panel put the event at 18%. **Overlooking an idea and changing the odds once asked are different.**

## How much slower?

The [v0.3 narrative](v0.3/report.md) estimates roughly four months for China by late 2029 through an illustrative index-growth trajectory. The [v0.4 narrative](v0.4/report.md) describes a five-to-six-month conditional scenario using different engineering and science milestones. Subtracting those numbers would conflate different targets and assumptions. For a reproducible estimate, pick one achievement and compare its two curves.

| v0.4 milestone through December 2029 | Attainment, removal → continuation | Extra waiting days including misses | Date-bin range | Date difference among successes |
|---|---:|---:|---:|---:|
| Terminal-Bench 179/198, China (a-focus-2-33) | 67% → 57.5% | 81 | 63 to 98 | 44 |
| Same threshold, outside China and the U.S. (a-focus-2-36) | 51% → 48.5% | 22 | 8 to 36 | 21 |
| Same threshold, anywhere outside the U.S. (a-focus-2-39) | 73.5% → 66% | 72 | 53 to 92 | 43 |
| FrontierPhysics 60%, China-controlled (gap-1-74) | 58.5% → 45% | 81 | 66 to 95 | 46 |
| Same threshold, controlled outside both countries (gap-1-75) | 39.5% → 38% | 8 | −3 to 19 | 5 |

For the Chinese engineering milestone, missing the deadline rises from 33% to 42.5%. In the engine's symmetric decomposition, 53.5 of 80.8 extra days come from changed attainment and 27.3 from changed timing. The conditional means compare different groups of successes. Neither identifies what would happen to the very same project. The date-bin range varies the date within each interval. Model uncertainty is wider. For example, the first seat's 10th–90th percentiles for the best Chinese pass count are 153–193 with controls and 162–196 under removal (m205). Both panels' means together imply 6.5 fewer passes. A universal month estimate for AI development would overstate precision.

## What changed between methods?

Both full teams used two isolated Codex seats on GPT-6.3 Astra, high effort, with nine web-enabled calls per study. They share model blind spots. The teams independently researched the opening and chose their own questions. Neither saw the other study's predictions. Each simulator generated 100,000 histories in both its raw and reviewed configurations. These are separate realizations of a stochastic process. This comparison does not isolate a software treatment effect.

| Final study | v0.3 | v0.4 |
|---|---:|---:|
| Validated worker calls | 538 | 1,570 |
| Retained evidence records | 200 | 202 |
| Exploratory tests | 932 | 1,296 |
| Engine-assigned families | 805 | 978 |
| Usable after independent reviews | 759 | 1,011 |
| Pivotal | 235 | 274 |
| Active probabilistic links | 66 | 66 |
| Tests touching an active link | 119 | 122 |
| Pivotal tests touching an active link | 47 | 43 |
| Timing or logical checks on reviewed worlds | 1,021 | 547 |
| Violations of accepted checks | 0 | 0 |

**More coverage did not produce a more interconnected model.** Active probabilistic links touch 12.8% of the old catalog and 9.4% of the new one. These counts exclude deterministic constraints and the separate branch panel. Reviewers can nominate at most 26 initial links and 20 additional ones per seat regardless of catalog size. Extending the graph recomputes nominations. The first v0.4 pass had 74 active links and the final pass had 66. The fixed graph limit and single-pass timing reconciliation deserve attention before drawing stronger conclusions from simulated cascades.

The teams selected different pivotal decisions. The v0.3 panel asks about reciprocal restrictions between jurisdictions (29% at day 30 and about 84% at the horizon). V0.4 asks about at least two independent supplier groups withdrawing in the same channel and customer country (5.2% and about 68%). The two curves answer different questions. See [earlier checkpoints](v0.3/checkpoints.csv) and [later checkpoints](v0.4/checkpoints.csv).

### How many forecasts are genuinely comparable?

None of the 932 earlier tests matched literally on wording, start, end and kind. Two isolated reviewers examined all 105,674 same-clock candidate pairs across 873 earlier questions, without seeing prices or version labels. They returned five unambiguous one-to-one matches under the [specified rule](../../DEVELOPMENT.md#score-surprises-and-compare-versions) and disagreed on two queries. These matches are proposed semantic equivalents, not proof that both forecasters used the same interpretation. The [blind votes](alignment.json) and [all five pairs](comparison.json) are preserved. Number pairs in the JSON are ordered v0.3 then v0.4.

Two matches concern nearly identical opening requirements flagged as definitional. A third failed quality review in **both** studies. On that third pair, v0.3 gave 7.25% to a same-day official record of enactment and v0.4 gave 94.5% to a question allowing a legislative or presidential record. The earlier reasoning explicitly priced publication lag, while the later reasoning centered on the effective legal date. Treat this as a resolution failure. Both assigned zero difference between policy worlds.

The other two passed both quality reviews and the v0.4 comparability check.

| Observation | v0.3 removal → continuation | v0.4 removal → continuation |
|---|---:|---:|
| Paragraph two of China's Announcement 46 operative January 28, 2027 | 19% → 32.5% | 16% → 37% |
| EU semiconductor crisis stage or equivalent activated by end 2029 | 4.55% → 6.85% | 6.6% → 10.2% |

This is too little overlap for an accuracy claim. A future comparison should preserve independent discovery and add a common set of resolution contracts priced independently after discovery closes. Define occurrence date, reporting lag, publication source and entity scope separately. Test those contracts against both temporal consistency and eventual outcomes.

## Which findings deserve attention?

Use three pieces of information in a compact view.

1. **What changes?** Show the two levels and one difference, in percentage points or the natural unit. Avoid an extra ratio or combined score. V0.4 obtained 400 two-seat estimates from 825 proposed measurements. The compact view displays 320 after question and comparison review.
2. **When?** Show extra waiting days with the chance of missing the deadline. Keep interval bounds and the among-success comparison available. Of 656 cumulative exploratory tests, 642 had a timing estimate. In 546 the date-bin interval excluded zero.
3. **Why look?** Show a specific reason such as “missed on all 36 lists” or “research raised the probability by 12 points.” Keep warning flags visible. Neither reviewer matched a lead for 886 of 1,296 tests. A miss alone is a weak filter, especially for precise thresholds and compound conditions.

The largest signed revisions and the divergence metric chose the same ten tests here. Only four were also among the top ten effects. The three largest revisions had **zero** modeled difference between worlds. The largest, a day-one statutory denial test (a-focus-1-69), moved from 3% unaided to 93.5% after research, with 93.5% in each world. Near-duplicate legal questions and ambiguous treatment of enactment versus implementation warrant caution. A large revision does not establish a consequence of the regime.

The [historical audit](../../benchmarks/surprise/README.md) scored earlier forecasts against archived rulings. It cannot establish whether these future outcomes will occur. For later evaluation, give independent adjudicators the [blind sheet](register/blind.csv) and the opening only. Preserve unanswered rows. The [register](register/lock.json) fixes the rankings and file hashes before the forecast window. Follow the [scoring instructions](../../benchmarks/surprise/README.md#freeze-an-actual-v04-forecast) and use the v0.4 folder here as STUDY.

## Quality and reproducibility

- The simulator enforces accepted rules. Direct forecasts of repeated questions are elicited separately. The [v0.4 cumulative audit](v0.4/cumulative-audit.json) found 25 decreasing pairs involving 47 tests across 225 tests with repeated wording. For instance, a non-U.S. benchmark threshold falls from 53% by day 181 to 34% by day 270 (b-focus-2-21 and b-focus-2-22). The [v0.3 audit](v0.3/cumulative-audit.json) could compare just ten tests and found one decreasing pair. These banks differ too much for a version ranking. The [compact file](register/summary.json) flags affected rows. Original prices and ranks remain unchanged.
- The final writers had no tools. Their cautions about unavailable web access refer to synthesis. The earlier evidence and verification workers used the web. See [v0.3](v0.3/discovery.json) and [v0.4](v0.4/discovery.json) for the evidence packets. Narrative paragraphs can discuss tests that failed independent quality review. Check the flags and definitions before relying on a number.
- The original v0.3 run stopped while checking timing. Recovery used a separate copy and preserved all 489 original files. On both versions, [diagnostic feedback](../../tools/retry_diagnostics.py) identified incompatible grids and simulation conflicts on retries. It also clarified link and citation formats. The hints can favor simpler hard constraints. The validators, probabilities and accepted records were unchanged.
- V0.4 used release 0.4.0 through quantitative estimation. Its 2,451,219-character report exceeded the CLI limit. Release [0.4.1](https://github.com/ianwsperber/monkey-paw/releases/tag/v0.4.1) added [four briefings](v0.4/briefs.json) covering every outcome and measurement. The writer received all briefs and an index with numeric values rounded to six decimals. All 1,643 pre-patch files matched their original hashes. Offline checks passed under 0.3.0 and 0.4.1 respectively.
- The [ZIP downloads](https://github.com/ianwsperber/monkey-paw/releases/tag/study-chip-controls-2027) include full-precision data, offline HTML and world arrays. [SHA-256 checksums](SHA256SUMS.txt) cover those downloads. Worker prompts, private response packets and failed attempts remain local, so provider-level replay requires the original private records. The Git copies of the reports point to hosted HTML downloads. The ZIP copies preserve the local links. The completion manifests describe the original runs. The clock audits and prospective register are separate analyses.
