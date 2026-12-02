---
name: code-efficiency-optimizer-hero
description: Assess and optimize a codebase against measured functional-block budgets. Create a source-linked baseline performance wiki, challenge unnecessary work using HERO principles, and run bounded, behavior-preserving experiments with a before/after wiki. Use for performance reviews, computational-budget planning, hot-path redesign, and iterative optimization.
---

# Code Efficiency Optimizer HERO

Remove unnecessary work before accelerating necessary work. Measure the complete execution path and preserve its intended behavior.

## Required dependencies

Use the [dependency manifest](dependencies.json) and run a read-only preflight from the target project root before starting a review, plan, optimization or verification:

```sh
python3 <skill-directory>/scripts/install.py --check
```

Archify and Fast Anything (including its CLI) are required installed integrations; Python 3.10+ and Node.js 18+ are required runtimes. The bundled HERO rule reference is mandatory. Read the installed dependency skill when using its workflow. If preflight fails, report the missing prerequisite and the installation instructions in [README](README.md); install missing dependencies only with authorization, using project-local skills by default. A user-wide npm installation requires separate authorization. Do not silently switch to a dependency-free optimizer. Availability does not authorize an unnecessary native port, global rules change, or unrelated dependency upgrade.

## Select the requested mode

- **Review:** explain the current code and costs; produce the baseline wiki. Do not change implementation.
- **Plan:** discuss the functional blocks, performance target, budget, trust model and proposed architecture. Do not implement a proposal merely because it was discussed.
- **Optimize:** implement authorized interventions, compare each against the best accepted baseline, keep demonstrated gains, and refresh the comparison wiki.
- **Verify:** independently inspect the requested claims, reproduce relevant comparisons when authorized, and report evidence. A report request does not authorize optimization.

Use the existing project's sources, environment, profilers, tests, benchmark harness and documentation conventions. Preserve user edits. Discussion, code changes, resource spending, external publication and commits are separate permissions.

## 1. Review the current execution path first

Read [Wiki standard](references/wiki-standard.md). Discover the representative workload, current source revision (including relevant dirty changes), design contracts, existing benchmarks, and timer boundaries. Reuse matching saved evidence; measure the original implementation before editing if the user authorizes a fresh benchmark.

Build a functional map from actual source ownership and call/trace evidence, not a ranked list of inclusive profiler timings. For each important block explain its role, inputs and outputs, owner, frequency, change triggers, computational complexity, measured cost, and relevant source definitions. Separate exclusive wall time, nested costs, worker/device execution and waits.

Deliver a source-linked **baseline wiki** first. The user can inspect the existing architecture and drill down into blocks before choosing what to optimize. Keep this edition and its evidence immutable. A static-only review must label timings as unavailable, not zero or estimated from code. Read [Performance accounting](references/performance-accounting.md) for budgets, attribution and the numerical unit matrix. Default computation time to microseconds (µs).

Use an existing suitable wiki builder or, for a portable offline report, the bundled standard-library renderer:

```sh
python3 <skill-directory>/scripts/render_wiki.py baseline-review.json --output <review-directory>/baseline
```

Use Archify for source-backed architecture and the appropriate sequence or waterfall views in the baseline and updated review. Link the delivered diagram from the wiki. The portable renderer can display the frozen evidence itself offline; its availability does not waive the optimizer's Archify prerequisite. Do not invent execution order or measured durations. If diagram delivery is blocked by the host, report the incomplete artifact.

## 2. Discuss and allocate budgets

Translate the user's latency, throughput or per-work-unit goal into a critical-path budget. Show the present measured total, required saving, proposed block budgets and lower bound from unaffected work. Distinguish application budget from the experiment's allowed scope, time and resource budget.

Read [HERO optimization](references/hero-design-principles.md). Challenge each expensive block: What changes an observable result? Who owns it? Can unchanged accepted facts be reused? Can work be removed, scheduled on demand, batched, moved to its owner, or made cheaper without changing requirements?

Present a recommended before/after design with expected mechanism, affected cost and frequency, dependencies, tradeoffs and what must remain true. Numeric predictions are hypotheses or illustrative arithmetic until measured. Use [review and budget template](assets/review-and-budget.md) for a written review.

If the user is still reviewing or discussing, stop at the requested review/plan. If implementation is already authorized, continue within the agreed scope; seek a user decision only for a material change to the contract, scope or resource envelope.

## 3. Run bounded optimization rounds

Read [Experiment and validation](references/experiment-and-validation.md). Freeze a reference and measure representative normal runs before changes. Test the smallest meaningful intervention; isolate interacting changes when a combined result needs attribution.

Prefer eliminating repeated work, changing its frequency, improving ownership/data layout, batching, and algorithmic improvements before a speculative language rewrite. Compile, vectorize, offload or parallelize when the measured remaining computation warrants it. Keep required external validation, safety, numerical accuracy, transaction/ordering and completion guarantees.

Use Fast Anything to assess supported representative workload hot paths when its profiler is appropriate and measurement is authorized; follow its recording, verification and enable/disable contract for selected native ports. The installed dependency is required, not a mandate to port functions or profile unsupported workloads. Keep end-to-end evidence from the project's normal harness authoritative.

Compare completed work and behavior as well as end-to-end time. A faster child function or shorter producer interval is not a win if its cost reappears in a fence, queue, worker or teardown. Retain an intervention when it meets the agreed behavior and performance criteria. Revert only its own changes if the evidence rejects it; preserve the best accepted version and the experiment record. Do not silently change workload, update frequency, quality or delivery guarantees.

Use [round record](assets/optimization-round.md). Reprofile after accepted changes and choose the next bottleneck from fresh evidence. Continue authorized work until the objective or budget is reached, no meaningful supported improvement remains, or a real decision/blocker prevents progress.

## 4. Publish the review locally, not externally

For verified changes, generate a new **side-by-side comparison wiki** from the preserved baseline and retained implementation. Group related cases in collapsible matrices; each timed functional cell shows mean trial total, percent of that case's full elapsed wall, pooled time per unit and timing ownership. Pair before/after within each comparable case; report absolute and percentage changes separately from wall ratios. Include version/measurement conditions, actual end-to-end and per-block values in consistent units, correctness evidence, target gap, retained/reverted interventions and limitations. Match component pages to the exact capture used by the overview. Keep historical and controlled comparisons distinct; never present missing measurements as zero.

```sh
python3 <skill-directory>/scripts/render_wiki.py comparison-review.json --output <review-directory>/round-001
python3 <skill-directory>/scripts/render_wiki.py comparison-review.json --output <review-directory>/round-001 --check
```

Return working artifact links, the numerical outcome, behavior checks, remaining costs and verification limits. Keep production code clean; experimental evidence belongs in the review log. Do not include a private project's source, traces, credentials, data or generated reports in the distributable skill. Local review artifacts stay in the target project unless the user explicitly authorizes sharing.
