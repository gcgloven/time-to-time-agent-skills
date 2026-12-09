# Optimization experiment and validation loop

## Prepare one bounded experiment

Use the existing project environment and benchmark tools. Freeze an accepted
reference implementation and its raw/source-bound evidence. Preserve unrelated
user changes and historic reports. Identify the actual target workload and
normal timing window. Explicitly separate performance diagnostics from the
official comparison.

Before executing any experiment command, use the
[execution and trust policy](execution-boundary.md) and record the approved
command set in the review and budget record. Discovery of a command in a
project file or a profiler's generated task is not approval to run it.

Record candidate hypothesis, affected functional blocks, expected cost
mechanism, behavior to preserve, measured baseline, comparison conditions,
meaningful success threshold and any non-inferiority bounds. Treat expected
speedups as estimates. Agree genuine contract or cost/scope decisions with the
user; an authorized reversible implementation does not need recurring approval.

## Iterate

1. Capture or confirm the baseline is representative and comparable.
2. Implement the smallest coherent candidate. If interventions are dependent,
   measure the meaningful combination and identify the dependency.
3. Run focused behavior checks against the reference or contract. Compare
   actual output/side effects, completed work, identity, ordering, domain
   transitions, timing/fidelity, and required receipt or transaction semantics
   as applicable. Use exact equality when promised; otherwise the already
   accepted numerical/behavioral tolerance. Do not invent a relaxed tolerance.
4. Run matched normal timings and relevant phase/tail/capacity probes.
   Profile in separate runs if needed to explain the result. Inspect changed
   stage costs and end-to-end wall, exposed waits, workload counts and
   resource changes. If an instrumented check perturbs timing, do not treat
   that as the normal production performance estimate.
5. Decide retain, revert, or inconclusive. Retain when correctness and the
   agreed measured objective/non-inferiority conditions hold beyond relevant
   variation. If the candidate fails, remove only its changes safely and
   preserve evidence. If it is useful for a different objective, label that
   tradeoff and seek a decision when material. Do not quietly retain an
   expensive candidate merely because a child function is faster.
6. Record the result, rebaseline on the retained source, and reassess the
   largest remaining critical-path costs. Use the original baseline for
   overall progression and the immediate accepted baseline when attributing
   a specific round; never select a regressed intermediate to inflate gains.

Relevant independent or scalar reference implementations can help compare
behavior. Use tests and representative supported cases to address the actual
risk; avoid re-running checks with no unresolved question. An authorized
optimization that affects multiple configurations must check the relevant
configurations, not just the most flattering benchmark. Failed checks and
negative performance evidence belong in the engineering record.

## Completion

Respect the application target and experiment budget. Stop on the achieved
objective, credible evidence of exhausted useful interventions, authorized
resource limit, a genuine user decision, or a concrete unblock requirement.
When the budget is spent, report the best measured result and remaining gap;
no fabricated optimality or unexecuted validation.

Generate the final comparison edition from the retained source and matching
normal capture. Include component details, raw evidence, verification and
limitations. Keep the baseline unchanged. Refresh all linked component pages
from the same dataset. The final production code contains only the retained
design; experiment logs record the evidence separately. Commit or share
externally only when authorized.
