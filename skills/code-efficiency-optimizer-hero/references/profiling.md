# Profiling and missing component timing

Use this workflow for **Profile mode** or an authorized optimization campaign
whose target lacks complete, comparable component-level timing. The output is
a measured functional baseline and its evidence, not an optimization. Follow
the [execution boundary](execution-boundary.md) and
[performance accounting](performance-accounting.md).

## 1. Establish the measurement contract

Identify a representative workload and a meaningful completed unit (request,
simulation step, frame, batch, transaction), the normal executable/harness,
source identity, environment, configuration and workload input. Trace the
start and actual completion boundary, including required waits, final drain
or acknowledgment. Reuse an existing normal benchmark if comparable; if
none exists, propose a minimal reproduction harness that drives the real
entrypoint, not an unrelated microbenchmark. Obtain authorization to run it
and to add a harness if needed. Record the approved commands, measurement
budget, planned repetitions and behavior/completion checks.

Capture uninstrumented normal-run elapsed wall, completed count and relevant
output/equivalence evidence before adding instrumentation. Preserve the raw
results and exact source revision. Separate warm-up, setup, loop and teardown
according to the declared measurement boundary. The normal-run baseline is
the authoritative end-to-end result.

## 2. Discover functional boundaries and hot paths

Trace one full unit of work through real call sites, owners, data movement,
concurrency and waits. Assign stable functional IDs before measuring; a
functional block is a responsibility, not necessarily one function.

Use an existing reviewed profiler appropriate to the workload when discovery
is authorized. For example:

| Environment | Hot-path discovery | Targeted instrumentation |
| --- | --- | --- |
| Python | Existing sampler or standard-library function profiler; Fast Anything scan where supported | Monotonic nanosecond clock at functional boundaries |
| C/C++/Rust | Existing CPU sampling or trace harness | Steady/monotonic clock, scoped timers around phases |
| Node.js/TypeScript | Existing CPU profile or runtime profiler | Monotonic high-resolution timer or performance marks |
| GPU/device execution | Existing device profiler or event timeline | Device events for device time, host monotonic timers for submission/waits |
| Concurrent/distributed pipeline | Existing thread/process traces, queue and completion counters | Per-owner intervals and correlated work-unit IDs |

Choose from already installed, reviewed tooling; no automatic installation,
privilege escalation, external profiling service or network transfer. When
appropriate, use the pinned Fast Anything skill's scan operation with the
approved workload command (its scan runs the workload). Do not invoke its
port/build/enable operations in Profile mode.

The scan command shape is `fast-anything scan -- <approved-workload-command>`.
The placeholder must be replaced by the reviewed real workload and its exact
arguments; it is not a command to execute directly.

Preserve the profiler's raw output and distinguish self time, cumulative
time, call counts, samples and clock/scope. A hotspot ranking is a diagnostic
lead; it cannot establish a disjoint elapsed-wall partition. Map the observed
hot functions back to the functional owners and the original call sites.

## 3. Add a component timing layer only where needed

If existing stage timers or trace events cannot answer the breakdown, propose
the smallest measurement-only intervention. Before editing the target,
identify the files and exact boundaries and obtain authorization if not
already granted. Keep instrumentation behind an explicit diagnostic/benchmark
switch, disabled by default for normal production execution. Do not change
the workload, algorithms, scheduling, synchronization, completion criteria
or output to make timings easier to collect.

Design a timer map like this (use real functional IDs and owners):

| Functional block | Start / end boundary | Clock and owner | Accounting |
| --- | --- | --- | --- |
| Prepare input | Before preparation / after accepted input | Main thread monotonic wall | Exclusive, if disjoint |
| Child function | Entry / exit inside Prepare | Same thread | Nested; inside Prepare |
| Submit work | Before / after submission | Main thread | Exclusive submission, not device completion |
| Worker computation | Actual worker start / end | Worker/device clock | Overlap; non-additive |
| Completion wait | Enter wait / required completion received | Waiting thread monotonic wall | Exclusive blocking, if exposed and disjoint |

Instrument a stable outer partition first; add nested or concurrent detail
only where the result changes a decision. Measure elapsed durations with a
monotonic clock; aggregate lightweight counters per owner/workload and write
results outside the hot path where feasible. Ensure every start/end span has
well-defined exception, failure and completion handling; do not count failed
or incomplete units as successful work. Avoid per-item logging, excessive
allocations, extra locks, new device synchronization or a modified scheduling
path simply to obtain timings. Record clock domain, calls, counts, and
aggregation method; a host submission timer is not a device timer.

Preserve the original capture. Record the instrumentation patch/source
snapshot and all switches, then validate output/completion parity and repeat
matched runs with measurement disabled/enabled. Quantify overhead and observed
variation; agree what overhead is acceptable for the intended decision. If
instrumentation materially perturbs normal execution, retain it as a separately
labeled diagnostic capture rather than reporting it as normal performance.
Do not remove required fences or introduce artificial fences to make
asynchronous timers appear additive.

## 4. Reconcile the component accounting

Measure wall and component durations from the **same run and scope** if a
component breakdown is to explain that wall total. For each timed trial:

- Record full elapsed wall, completed units and stage totals, in the same
  declared timing window. Distinguish clock domains and elapsed versus CPU/device time.
- Add only verified disjoint exclusive intervals on the declared elapsed
  path. Label exposed waits separately. Show unattributed wall as the
  residual. Nested and overlapping intervals are explanatory, not additions.
- Do not subtract cumulative profiler time or aggregate worker time from main
  thread wall. An overlapping ratio may exceed 100%; explain its denominator.
- Keep the normal uninstrumented headline separate from diagnostic runs. Only
  use a lightweight instrumented normal capture for the stage matrix when
  its parity and overhead are established and the measurement conditions are
  explicitly disclosed. Never combine stage totals from an instrumented
  run with the elapsed wall from an uninstrumented run to make a partition.
- Incomplete or unavailable measurements remain unavailable, not zero.
  Reconcile unexplained cost rather than constructing artificial buckets.

Convert actual retained trial records to the
[wiki input contract](wiki-standard.md#portable-renderer-input):
`runs[].wall_ms`, `runs[].units`, `runs[].stages_ms`; use stable block IDs
with `exclusive`, `nested`, `overlap` or `unmeasured` kinds, parent references,
timing owner and `activity: "wait"` where supported. Store separate sampling,
trace or perturbation evidence in the corresponding block's `profile` or
evidence links; never populate normal-run stage values from it.

If the original normal capture has no stage timers, keep its whole-path
result and mark its missing component costs unavailable. Publish an
instrumented breakdown as a separately identified case with its own measured
wall, units and source/measurement conditions. Link the original capture and
the diagnostic case; do not call the timing difference an optimization
speedup. If low-overhead stage measurement is validated and adopted as the
regular benchmark, use the resulting matched normal captures for future
component comparisons while preserving the original uninstrumented evidence.

## 5. Deliver and hand off

Generate the source-linked baseline overview, component pages, required
Archify architecture and execution sequence, and a waterfall only if actual
timed interval evidence supports one. Preserve source snapshots and raw
captures in the target project's authorized evidence location. Report:

- Measured normal-run throughput, wall/unit, variation, completion counts.
- Functional breakdown with total, case-wall ratio, per-unit cost, timing
  owner/type, nested/overlap labels, and residual.
- The profiler and exact reviewed commands, diagnostic versus normal-run
  provenance, overhead and behavior/completion validation.
- Remaining unexplained costs and missing evidence; no fabricated timings.
- How the measurement layer is enabled/disabled, what files changed, and
  whether it remains diagnostic-only or retained as an authorized reusable
  benchmark layer.

Profile mode ends here. Propose a bounded optimization plan for the measured
hot path only after the user has a trustworthy baseline. Do not alter
production algorithms or start native ports from the profiling result alone.
