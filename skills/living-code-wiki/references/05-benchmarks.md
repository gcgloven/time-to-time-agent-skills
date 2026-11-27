# Variable-based benchmarks and comparison studies

The performance page answers four questions with generated numbers: how fast is it, which variables
move that, where does the time go, and how far is it from the target. That needs a benchmark designed
as a study and frozen as data, not numbers copied from a terminal.

## Design the study

1. **Question.** One sentence: "How does throughput depend on backend, problem size and output mode?"
2. **Metric.** Define it exactly, with its unit and direction: items per second, simulated seconds per
   wall second, p99 latency, energy per item. Say what the numerator and denominator count and over
   which window.
3. **Variables and levels.** The factors you change (backend, size, thread count, precision, output
   mode, step rate) and their levels. Everything else is a fixed condition and is written down.
4. **Design.** Full factorial when it is affordable; otherwise a base case plus one-factor-at-a-time
   sweeps, so every effect has a paired comparison. Never compare two cases that differ in more than
   the variable under study.
5. **Protocol.** Warm-up (discarded), measured window, number of trials, trial order (alternate or
   randomize cases so drift spreads across them), and machine state (idle, fixed clocks, no other jobs).
6. **Stage timers.** Time the stages of one unit of work on the critical path with a monotonic clock,
   summed over the window. Stage times explain the metric; the metric alone does not.
7. **Environment.** Hardware, OS, driver and runtime versions, and the commit measured.
8. **Freeze.** Write one JSON file per campaign, commit it, and never edit it afterwards. A new
   campaign is a new file; the wiki compares them.

## The campaign file: `livewiki-benchmark/1`

```json
{
  "schema": "livewiki-benchmark/1",
  "title": "Throughput by backend, size and output mode",
  "captured": "2026-01-15T10:00:00+00:00",
  "commit": "full sha of the code measured",
  "metric": {"id": "throughput", "label": "Items per second", "unit": "items/s", "better": "higher",
             "definition": "Items completed in the measured window divided by its wall-clock seconds."},
  "variables": [
    {"id": "backend", "label": "Backend", "values": ["cpu", "gpu"], "labels": {"cpu": "CPU reference"}},
    {"id": "size", "label": "Problem size", "values": [1000, 10000], "unit": "items"}
  ],
  "protocol": {"trials": "3 per case, alternating order", "warm_up": "30 s", "measured": "120 s"},
  "environment": {"hardware": "...", "software": "..."},
  "targets": [{"label": "Release target", "value": 50000}],
  "stage_unit": "s per measured window",
  "stages": [{"id": "prepare", "label": "Prepare inputs", "group": "Main thread"}],
  "cases": [
    {"id": "gpu-10k", "variables": {"backend": "gpu", "size": 10000},
     "trials": [30500, 31200, 30100], "stages": {"prepare": 15.8}}
  ]
}
```

- `trials` holds one metric value per trial; the builder reports the mean and the range. A case may
  give `value` instead when the pooled value is not a mean (for example total work over total time).
- `stages` are totals over the measured window in `stage_unit`, listed in call order.
- `better` is `higher` or `lower`; gaps to targets and bar order follow it.
- Use `labels` for readable level names and `unit` for numeric levels.
- Point `wiki.json` at the files: `"benchmarks": {"main": "bench/2026-01.json", "before": "bench/2025-11.json"}`.
  The first is the default; others are addressed as `set:case`.

Convert from whatever the harness writes with a small script kept next to the harness, so producing a
campaign is one command, and put that command on the performance page.

## Comparing

| Question | Block |
| --- | --- |
| What was measured, how, where? | `::gen bench-protocol` |
| What are all the numbers? | `::gen bench-cases` |
| How do two variables interact? | `::gen bench-matrix rows=A cols=B where=C=x` |
| What does one variable do, all else equal? | `::gen bench-effect var=A base=x` (paired ratios and their geometric mean) |
| Which configuration is best? | `::gen bench-bars lead=default-case` |
| Where does the time go? | `::gen bench-split case=X` |
| What changed between two campaigns or two cases? | `::gen bench-compare base=before:X other=X` |

Values for prose: `{{bench.X}}` (mean with unit), `{{bench.X.range}}`, `{{bench.X.share.stage}}`,
`{{bench.X.gap}}` (factor to the first target), `{{bench.target}}`, `{{bench.captured}}`,
`{{bench.trials}}`, `{{bench.env.hardware}}`, `{{bench.protocol.trials}}`. Cases in other campaigns:
`{{bench.before:X}}`.

## Reading the results honestly

- **Report the range,** not only the mean; with few trials, say how many.
- **Ratios combine by geometric mean.** Average speedups across cases with the geometric mean, never
  the arithmetic mean.
- **Amdahl bound.** If a stage takes a share $p$ of the time, removing it entirely speeds the whole
  up by at most $1/(1-p)$. Put this next to every time split; it stops effort going to the wrong stage.
- **Gap to target** is the factor still needed: target over measured for higher-is-better metrics.
- **Same machine, same commit,** or say otherwise. A comparison across machines or commits is a
  different study and gets its own caveat line.
- **Keep the history.** A table of past campaigns (date, question, headline) on the performance page
  shows how the work moved; never overwrite an old campaign to make a chart look better.
