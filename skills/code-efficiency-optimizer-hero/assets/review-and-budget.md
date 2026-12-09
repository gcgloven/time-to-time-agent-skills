# Performance review and budget

## Objective and scope

- User objective:
- Work unit, workload, size/distribution, completion boundary:
- Required behavior, quality/timing, ownership and external obligations:
- Source revision/snapshot, environment, configuration:
- Baseline capture, commands, repeats, warm-up and measurement conditions:
- Application target:
- Experiment budget and authorized scope:
- Approved command set (exact executable/arguments, working directory, reviewed
  entrypoint and scripts, workload, repetition/time limits, expected writes,
  network and privilege scope, authorization source):

## Profiling evidence (when the timing breakdown is missing)

- Uninstrumented normal-run capture and completed-work count:
- Profiler, clock/scope, diagnostic capture, and source-bound hot functions:
- Instrumentation source snapshot, enable/disable switch and changed files:
- Exact timer boundaries, owner, exclusive/nested/overlap classification:
- Normal versus instrumented overhead/variation and behavior parity:
- Uncaptured wall or unmeasured components:

## Baseline architecture

Link the source-backed component diagram or sequence. Identify actual owners,
input/output lifetimes, dependencies, cadence and completion points.

Use the declared display unit (default µs). In each case column retain the
mean trial stage total, percentage of that case's elapsed wall, and pooled
cost per completed unit.

| Block | Responsibility and source | Owner / change trigger | Frequency / complexity | Timing kind | Mean total | Case wall % | Cost per unit | Working budget |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |

Include whole-path measured wall, throughput, relevant tails, exposed waits and
unaccounted wall. Mark unmeasured facts explicitly. Link the baseline wiki and
raw evidence.

## Challenge and proposals

| Priority | What work changes a result? | Before → proposed after | Expected mechanism / savings | Required guarantees / evidence | Decision |
| --- | --- | --- | --- | --- | --- |

Identify the unaffected lower bound and whether the target can plausibly be
met. Distinguish arithmetic budgets from measured outcomes. State any
material tradeoff that needs user judgment.

## Accepted scope

Record the user's existing or new authorization and the agreed acceptance
criteria. For a review-only request, leave implementation untouched.
