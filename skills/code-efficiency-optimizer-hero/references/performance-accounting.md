# Performance accounting and computational budgets

## Numerical reporting standard

Use **microseconds (µs) by default for computation time**. Retain the raw
clock values and normalize them to the report's declared unit before computing
ratios. Choose one explicit display unit for an entire comparison matrix,
including its component detail pages; do not silently rescale individual cells.

| Quantity | Default reporting unit | When another unit is appropriate |
| --- | --- | --- |
| Functional stage elapsed total and amortized cost per work unit | µs, µs/unit | ns for genuinely sub-microsecond measurements with suitable clock resolution; ms for long computation stages where explicitly chosen |
| Per-operation response / queue / service latency and percentiles | µs or µs/operation for computation; ms for long response latencies | Use s for long external waits; keep the same definition across cases |
| Complete benchmark window and long campaigns | s | ms for short windows; min or h for long runs |
| Measurement cadence | Hz, calls/s or the documented frequency unit | Counts per work unit or phase when frequency is workload-dependent |
| Throughput | completed work units/s | Use the explicitly named logical-time or application rate when applicable |
| Stage share / wall ratio | % of the same case's full measured elapsed wall | Parent-relative percentage only when explicitly labeled; never silently change the denominator |
| Improvement | Absolute time delta, relative %, dimensionless speedup (×) | Compare matched before/after per-unit quantities only |
| Work inventory | Exact counts | Normalize per unit where meaningful; retain original counts |
| Data and memory | bytes; KiB, MiB, GiB for binary quantities | Decimal kB/MB/GB only if identified; don't conflate rates with totals |

Canonical renderer time fields are milliseconds; convert source ns, µs, ms or
s into those fields without rounding away precision. The default rendered
unit is µs; `display_unit` can explicitly select ns, us, ms, s, min or h.
For the functional matrix show mean trial totals in whole µs when appropriate,
per-unit µs to one decimal, and case percentages to one decimal. Preserve
additional precision when needed to avoid displaying a measured nonzero
quantity as zero. Percent changes may use two decimals. Do not claim precision
beyond the underlying measurement. Compute all ratios from unrounded evidence.

For a stage in a repeated case, show these three values together:

```text
mean trial stage total = sum(stage durations) / number of completed trials
case wall ratio        = 100 * sum(stage durations) / sum(case elapsed wall)
pooled stage per unit  = sum(stage durations) / sum(completed work units)
```

Only separately accounted exclusive wall times are additive. For nested and
overlapping timers the ratio describes their duration relative to elapsed
wall, not an extra share of work; overlap can exceed 100%. Identify the timing
owner, included parent or explicit blocking interval in each cell. Missing
or incomplete timing coverage is unavailable, not zero.

## Define the actual performance question

Choose a completed work unit (request, batch, iteration, record, frame, or
logical-time interval), workload, workload size/distribution, and completion
boundary. State what quality and behavior must remain constant. Define the
resource/time envelope and any primary metric before treatment.

For a serial path, a requested rate of R units per second implies an amortized
wall budget of 1/R seconds per unit. If accelerating a logical process running
at f units per logical second by S times real time, the budget is 1/(f*S)
seconds per unit. In a concurrent pipeline, inverse throughput is amortized
wall per completion, not individual response latency. Measure latency and
throughput independently when both matter. Use tails and burst/phase-level
budgets for responsiveness, not only mean throughput.

For repeated trials with possibly different completed work counts:

```text
amortized wall per unit = sum(measured wall) / sum(completed units)
pooled throughput       = sum(completed units) / sum(measured wall)
stage wall per unit     = sum(stage wall) / sum(completed units)
speedup                 = before wall per unit / after wall per unit
percent wall reduction  = 100 * (before - after) / before
```

Use a consistent denominator and timing window. Do not combine incomplete
trials into a successful result. Preserve setup/warm-up and final drain scope.
Keep normal timed runs separate from perturbed instrumented profiles.

## Partition elapsed work

A functional block is an observable responsibility, not necessarily a single
function. Identify its actual owner, input and output, invocation frequency,
data movement, change triggers, and source-backed dependencies.

- **Exclusive wall:** disjoint intervals on one declared elapsed path,
  including exposed synchronization/queue/I/O waits. Only these may be added
  to that path's total.
- **Nested / inclusive:** children or inclusive profiler costs that explain
  a parent. They do not add to the parent again.
- **Overlapping:** worker, GPU/device, CPU usage, remote service or concurrent
  I/O time with a distinct clock/scope. Label its overlap. The elapsed
  critical path is not the sum of concurrent execution times.
- **Unmeasured:** source-traced but not timed, or insufficient attribution.

Report known disjoint time and residual/unattributed wall. Distinguish call
submission from completion, scheduling from computation, serialization from
transport, and queue occupancy from recipient completion. Check the entire
path when moving work to another thread, device or process.

For a hot block derive actual work as frequency × work per invocation.
Describe complexity in the actual scalable inputs: total N, changed K, batch
B, output count Q, or other relevant parameters. Use the measured call and
size distribution to explain why a theoretically small operation dominates.
Treat algorithmic complexity and measured constants as different evidence.

## Budget and feasibility

Place the user target beside the measured same-scope total. Identify required
savings and the unaffected lower bound. A block costing X of total T can save
at most X on that additive path even if eliminated completely. Account for
dependencies and overlap before allocating stage budgets; don't assume
independent savings for stages that share work.

A working per-block budget is a design target, not a benchmark. If available
evidence cannot support plausibility, state that before proposing a rewrite.
Include remaining waits, boundary work and unaccounted wall in the overall
target. Do not force all stages to be equal or sum concurrently measured
budgets as serial time.

When whole-window means obscure state-dependent behavior, profile meaningful
workload phases and actual transitions separately. Compare steady operation,
bursts, changes, cold and warm paths where they matter. Use measured
representative workload frequencies, not arbitrary stress cases, to explain
end-to-end impact. Distinguish actual p95/p99 sample statistics from variation
among run averages.

## Measurement context

Capture source identity, relevant configuration, input/seed, runtime/build
options, hardware, instrumentation, subscriber/service/relevant competing
load, warm-up, measured window, completion condition, repetitions and raw
evidence. Reuse the repository's established captured evidence and tools.
If conditions differ, make a historical or unassessed comparison, and do
not attribute the delta to one code change.

Use a materiality threshold related to the user's goal and observed variation.
A small timing change may be noise. Repeat or alternate matched runs when
the decision warrants it; do not spend an open-ended budget chasing tiny
differences. Preserve a baseline under the same conditions as the treatment.
