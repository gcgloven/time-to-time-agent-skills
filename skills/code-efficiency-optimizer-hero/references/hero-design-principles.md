# HERO: reduce unnecessary work

Use the supported workload and actual trust model, not speculative failure
scenarios. Preserve security, safety and user-defined correctness requirements.
Judge engineering work by the effect it has on supported behavior.

## Review a costly responsibility

Ask: what observable output or decision depends on the computation? Who is
the authoritative producer? When can the inputs or invariants change? Is the
consumer checking a boundary fact or re-proving something already established
by the same owner? Does a busy loop perform meaningful new work?

For a proposed removal or relocation, identify the original guarantee, the
owner that establishes it, the change/invalidation conditions, and the test
that would detect loss of that guarantee. Validate new or untrusted inputs at
the actual boundary; reuse unchanged immutable accepted facts while their
lifetime and ownership are valid. Retain actual computation, changing-data
checks, failure semantics and synchronization required by the contract.

Do not introduce a blanket validation bypass. Remove a redundant check because
it has no additional useful effect under the supported contract, not merely
because a profiler says it is slow. Prefer direct ownership/change facts over
inventing fingerprints or defensive layers. Required provenance, protocol
digests, integrity, transaction and safety checks remain requirements.

## Candidate selection

Select actions by the measured bottleneck, not by a fixed preference for a
language or tool. Useful interventions include:

| Opportunity | Candidate | Acceptance question |
| --- | --- | --- |
| Work with no supported observable effect | Remove it | Is behavior and required evidence unchanged? |
| Repeated work over unchanged inputs | Move to admission/change events; reuse immutable results | Do every supported invalidation and deadline remain correct? |
| Repeated per-item setup or traversal | Batch or vectorize independent rows | Do identity, ordering and per-item results remain correct? |
| Copies, object reconstruction or serialization | Compact ownership, detach only needed data, encode once | Does every consumer still see the correct lifetime and value? |
| Exposed launch, queue or synchronization cost | Consolidate transfers/fences, adjust scheduling | Do completion obligations remain and does total wall fall? |
| Poor algorithmic scaling | Improve algorithm/data structure | Is the relevant workload faster at required sizes? |
| Necessary compute with a large measured cost | Compile or selectively port a suitable kernel | Does compatible end-to-end cost fall after boundary overhead? |
| Independent work | Parallel or asynchronous execution | Do total throughput/tails improve with correct ownership and ordering? |

Use event-driven processing only when the required wake/change triggers are
known. Batched or asynchronous work must not obscure individual deadlines,
partial failure, order, resource ownership or completed-state semantics.
If a faster path depends on changed behavior, frequency, fidelity or
guarantees, present it as a separate user decision, not a transparent speedup.

Archify and Fast Anything are required installed integrations. Architecture
diagrams expose the work; native-porting tools assess and accelerate suitable
necessary compute. Neither replaces the evidence-led decision about what
belongs on the critical path. Reuse the project's profiler/harness where it
best measures the workload; installed tools are not a reason to force a
language migration or a new runtime.

## Proportionality

Use checks that resolve a real design or performance risk. Before adding
defense, migration machinery, abstractions or tests, identify the reachable
condition and how the result changes the work. Keep supported behavior and
documented requirements ahead of simplification. Scope new interfaces and
dependencies to their measured benefit. A failing real requirement is a
finding; don't manufacture speculative blockers or suppress an inconvenient
measurement.
