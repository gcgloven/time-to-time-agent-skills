# Code Efficiency Optimizer HERO

A reusable coding-agent skill for evidence-led performance engineering:
understand the current functional responsibilities, allocate computational
budgets, challenge unnecessary work, run controlled interventions, and retain
measured improvements that preserve intended behavior.

The skill is language-independent. It uses the target project's existing
benchmark and test tools, with required Archify and Fast Anything integrations.
The HERO-inspired approach is informed by the public
[HERO Anti-OverDefense](https://github.com/wanshuiyin/HERO-Anti-OverDefense)
project; the optimizer's scoped rule reference is bundled and mandatory.

## Example request

Use the folder as an agent skill; invoke it by its name or load `SKILL.md`.

- `$code-efficiency-optimizer-hero` — Review the current codebase. Generate a
  source-linked baseline performance wiki with functional cost breakdowns.
  Do not modify implementation yet.
- `$code-efficiency-optimizer-hero` — Propose a plan to reach 5 ms per completed
  unit. Explain which computation is necessary and how to allocate the budget.
- `$code-efficiency-optimizer-hero` — Implement the agreed plan, benchmark each
  intervention, preserve behavior and refresh the before/after wiki.
- `$code-efficiency-optimizer-hero` — Verify a claimed improvement against the
  preserved baseline with matched evidence.

The user controls whether review, implementation, benchmarking, commits, or
external publication is authorized. An explicit review request does not start
code changes.

For general architecture documentation and ongoing source-citation freshness,
use the collection's [Living Code Wiki](https://github.com/gcgloven/time-to-time-agent-skills/tree/main/skills/living-code-wiki).
This optimizer instead preserves benchmark editions and guides performance
decisions, including reviews of dirty source snapshots. Neither skill requires
the other to be installed.

## Install

From the intended project's directory:

```sh
npx skills add gcgloven/time-to-time-agent-skills --skill code-efficiency-optimizer-hero
```

For Codex, append `-a codex`, or copy the entire
`skills/code-efficiency-optimizer-hero/` folder into the project's
`.agents/skills/` directory. This installs the skill, not its prerequisites.
The collection's [installation guide](https://github.com/gcgloven/time-to-time-agent-skills#install-a-skill)
covers client selection and local versus global installation.

### Requirements and dependency preflight

Python 3.10+ and Node.js 18+ must already be available (the skills CLI may
require a newer Node.js). Run the read-only check from the target project:

```sh
python3 .agents/skills/code-efficiency-optimizer-hero/scripts/install.py --check
```

The preflight looks for existing project-local and user-wide dependencies.
It checks runtime versions, required skill files and CLI availability; it
does not prove that an optimization or diagram will succeed.

| Required dependency | Source |
| --- | --- |
| Archify skill and its Node renderer | [tt-a1i/archify](https://github.com/tt-a1i/archify/tree/main/archify) |
| Fast Anything skill | [EL4CTEO/fast-anything](https://github.com/EL4CTEO/fast-anything/tree/main/skills/fast-anything) |
| Fast Anything CLI | [Upstream installation guide](https://github.com/EL4CTEO/fast-anything#install) |
| HERO design rules | Bundled [scope and optimization rules](references/hero-design-principles.md) |

See [dependencies.json](dependencies.json) for the machine-readable requirements.
The upstream HERO core is a rule contract, not a separate core skill; optional
upstream timer and handoff skills are not optimizer requirements. Installing
this package never starts a timer or rewrites an agent's global instructions.
Rust and language-specific tooling are needed only when the selected
acceleration path actually uses them.

### Complete dependencies (Codex)

Review the dependency sources above and install only missing prerequisites.
From the target project directory, the bundled optional installer uses the
existing Codex GitHub installer to install missing skills into
`.agents/skills/` without overwriting existing installations or changing
AGENTS.md:

```sh
python3 .agents/skills/code-efficiency-optimizer-hero/scripts/install.py
```

If Fast Anything CLI is missing, install it on PATH using its upstream
instructions. To allow the bundled installer to run
`npm install -g @el4cteo/fast-anything`, explicitly append
`--allow-global-cli-install` to the installer command. This is a
user-wide npm installation, not a project-local skill installation.

For a custom registered skills directory, pass `--skills-dir PATH`; discovery
then checks that directory and any additional `--search-root PATH` values.
If the host does not provide the Codex installer, use its skill manager to
install the missing public skills and rerun `--check`. To install from a local
checkout directly, call the checkout's `scripts/install.py` from the intended
target project directory; it copies the complete optimizer package to that
project only after prerequisites pass. Reload the agent's skill list.

Other skill managers may copy a skill without running the installer.
The read-only `--check` returns nonzero when requirements are incomplete;
the workflow requires preflight before use.

## Wiki editions

The baseline wiki shows the original measured execution and source-linked
functional blocks. Individual component pages explain responsibility, owner,
inputs/outputs, frequency, complexity, timing and source excerpts. Preserve
this edition and its capture when work begins.

The next edition compares the before/after retained implementation: wall per
completed unit, throughput, block costs, targets, raw trial values, behavior
checks and decisions. Nested timing and concurrent worker costs are labeled
separately from additive wall. Historical or insufficiently matched evidence
does not produce a claimed speedup.

Computation time defaults to **µs**. Every function/case cell shows mean
trial total, percentage of that case's elapsed wall, pooled cost per unit,
and the timing owner/type. Multi-case reports group related configurations
in collapsible before/after panels, with linked individual case and component
pages. The [unit-selection matrix](references/performance-accounting.md#numerical-reporting-standard)
defines when to use ns, µs, ms, seconds, minutes or hours.

All editions and component pages share the [standard visual theme](references/visual-theme.md):
light by default, a persistent light/dark toggle, navy navigation,
and fixed functional timing bars (blue inline, orange waiting, striped blue
overlap, purple known disjoint subtotal). Grey/blue comparison-series
colours are independent of the timing categories. Nested/inclusive timings
retain explicit non-additive scope labels. The renderer embeds one shared
CSS and theme-control implementation in each offline page.

**Archify is a build-time requirement for real reviews**, including static
source-only reviews. The bundled renderer uses Archify's native `finalize`
command to generate source-cited architecture and execution sequence diagrams
for each baseline and treatment capture before writing any wiki pages.
Overview and component pages embed the diagrams; comparisons show the
corresponding before/after diagrams. The renderer retains native candidates,
delivery receipts and a hashed figure manifest. Missing or stale figures
fail `--check`. Browsing and checking an archived edition can be done offline.

See the [required figure input contract](references/wiki-standard.md#required-archify-figures).
Use the existing project builder only if it enforces the same requirements.
The Python renderer uses the standard library; real builds also require
Archify, Node and an available Chrome/Chromium for its browser-check gate.
For a nonstandard Archify installation, set `ARCHIFY_BIN` to its `bin/archify.mjs`.

The following bundled examples explicitly set `figure_policy: "illustrative-only"`
because their source and timing data are fictional. That policy is rejected
for measured or static real reviews. From this skill folder:

```sh
python3 scripts/render_wiki.py examples/catalog-matrix-baseline.json --output /tmp/hero-review/baseline
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output /tmp/hero-review/round-001
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output /tmp/hero-review/round-001 --check
```

Open the generated `index.html` files and use the functional block links.
Try the light/dark toggle, expand the buffered-output comparison panel, and
open its component pages to inspect the timing legend and matching cells.
The examples use **fictional timings and source excerpts**; they are not
benchmark results. The simpler `catalog-baseline.json` and
`catalog-comparison.json` demonstrate an explicit millisecond override.
See the [wiki input and delivery standard](references/wiki-standard.md)
for adapting it to actual evidence. The renderer will not overwrite a review
edition with different data. Generate a new directory for each new capture.

Run the renderer's tests with:

```sh
python3 -B -m unittest discover -s tests -v
```

With Archify, Node, Git and Chrome available, also exercise the real
two-revision diagram generation and verification integration test:

```sh
HERO_ARCHIFY_INTEGRATION=1 python3 -B -m unittest discover -s tests -p test_archify_figures.py -v
```

The optional browser smoke test requires Node, Playwright Core and a
locally available Chrome/Chromium. It generates fictional reports in a
temporary directory and checks both themes, timing colours, navigation,
and desktop/mobile layouts:

```sh
HERO_PLAYWRIGHT_MODULE=/path/to/playwright-core \
HERO_CHROME_BIN=/path/to/chrome \
node tests/test_theme_browser.cjs
```

## Public package boundary

The skill folder contains only general methods, templates, original tooling,
and domain-independent examples. Generated reviews and raw profiles from a
target application belong in that project's local evidence location, not
inside this distributable skill. Do not export a private project, its
configuration, source excerpts, captured data, internal links, credentials
or history along with the skill.

## How to use the skill

The optimizer is an agent-guided engineering workflow, not an automatic
code-rewriting CLI. Install its prerequisites, open your target project
in your coding agent, and explicitly invoke `$code-efficiency-optimizer-hero`
(or ask the agent to load this skill by name if your client does not
support the dollar-prefix syntax).

### 1. First run: review the current code before optimizing

The best starting point is a reproducible workload, even if you do not
yet know the bottleneck. Give the agent what you already have:

- **Scope:** the module, entry point or pipeline to review, and the
  behavior or outputs that must remain unchanged.
- **Workload:** a representative input, data size, configuration or
  scenario and a completed work unit (e.g. one request, frame or tick).
- **Evidence:** existing benchmark/profiler commands and relevant test
  commands or previously saved results.
- **Goal and limits:** if known, latency, throughput or time per completed
  unit, supported environments and permitted experiment scope.

You can leave unknown details for the agent to discover. Start with this
copy-paste prompt:

```text
Use $code-efficiency-optimizer-hero in the current repository.
Review the end-to-end execution path and create a source-linked baseline
performance wiki. Use the existing benchmark and test harness; identify
the representative workload and measurement boundary first. Separate
exclusive elapsed time, blocking waits, nested functions and overlapping
worker/device work. Flag missing evidence instead of inventing timings.
Identify which functional blocks are necessary, which may repeat work,
and where the measured cost is concentrated. Use Archify for the
source-backed architecture and execution diagrams.
Review only: do not modify the implementation or run new benchmarks
until I authorize them. Reuse comparable saved measurements if available.
```

**What you should receive:** an immutable baseline wiki (an `index.html`
and linked component pages), source-linked execution diagrams, current
cost breakdowns, workload/measurement context, and questions that matter
to the optimization decision. If comparable timings are unavailable, the
review is static-only and explicitly labels them as unavailable.

### 2. Plan the computational budget

Once you have reviewed the baseline, establish the target and decide what
may change. For example, if measured end-to-end time is 8 ms per completed
unit and the target is 5 ms, the required saving is 3 ms. A 2 ms exclusive
stage cannot deliver that saving by itself, even if eliminated entirely.
The agent should identify the unaffected lower bound and propose realistic
block budgets. These numbers are illustrative, not benchmark results.

```text
Use $code-efficiency-optimizer-hero in Plan mode. Read the preserved
baseline wiki and target the agreed latency or throughput budget.
Recommend the smallest useful set of interventions, ordered by measured
critical-path impact. For each, explain the responsibility, affected
frequency/complexity, expected mechanism, budget, and behavior to preserve.
Challenge redundant work before accelerating necessary work. Preserve
required validation, security, safety, ordering and completion guarantees.
Explain measurement uncertainty and the lower bound from unaffected work.
Do not change implementation yet.
```

The plan is a recommendation, not proof of speedup. If a required
measurement is missing, authorize the representative benchmark or use
existing matched evidence before claiming an optimization benefit.

### 3. Optimize only after agreeing on the plan

Once you want implementation and benchmarking to proceed, identify the
approved scope, performance goal and limits.

```text
Use $code-efficiency-optimizer-hero in Optimize mode.
Implement the agreed interventions within the approved scope. Run matched
baseline and candidate benchmarks using the project's normal harness and
run the relevant behavioral/regression tests. Use Fast Anything when its
profiler is appropriate for the workload, and select native acceleration
only if remaining measured computation justifies it.
Keep one bounded experiment at a time, record evidence and retain only
changes meeting the agreed correctness and performance criteria. Revert
only rejected experiment changes, not unrelated repository edits.
Reprofile accepted changes and repeat until the target or experiment
budget is reached. Preserve the original baseline, and generate a new
before/after comparison wiki and optimization-round record.
Do not commit, push or publish externally without my authorization.
```

The key design principle is **remove unnecessary work before speeding up
necessary work**. Installed dependencies do not mandate a language rewrite.
A faster function is not enough if the cost has merely moved to a queue,
worker or final synchronization point.

### 4. Subsequent runs: verify or continue an existing campaign

Keep the previous edition and raw evidence; point the agent to them rather
than overwriting the report or restarting from scratch. Use **Verify** mode
for an evidence-only check:

```text
Use $code-efficiency-optimizer-hero in Verify mode.
Inspect the original baseline and latest accepted optimization wiki.
Compare against the exact current source and saved evidence. Reproduce
the agreed benchmark and behavior checks if authorized. Identify
unmatched conditions, unresolved costs and whether the reported speedup
is supported. Do not modify implementation or overwrite prior editions.
```

If the underlying code has changed, capture a new source-bound baseline
rather than treating the original measurements as current. For another
authorized optimization round, invoke **Optimize** mode with the latest
accepted baseline and original edition, the revised goal, and your scope
and experiment budget. Generate the next numbered edition (e.g.
`round-002/`) and preserve all previous evidence.

### Practical example: a repeated computation in a processing pipeline

Suppose a representative frame-processing workload spends a large part of
its time sorting and rebuilding unchanged results. In Review mode, map
the functional owners and measure total wall time per completed frame,
including any waits. In Plan mode, evaluate whether an already accepted
immutable result can be reused until its inputs actually change. In
Optimize mode, compare a bounded change to the existing implementation
under the same scenarios; test update and invalidation behavior, output
identity/ordering, and completion before retaining it. Finally, Verify
mode independently examines the before/after evidence. If the treatment
merely moves work or the observed improvement is within timing variation,
do not report it as a demonstrated win.

### Mode reference

| Mode | When to use | Deliverable |
| --- | --- | --- |
| Review | First look, unknown bottlenecks, source or workload changes | Baseline performance wiki |
| Plan | Choose a target, scope and computational budget | Cost allocation and proposed interventions |
| Optimize | Implement and measure an authorized plan | Retained changes, round log and comparison wiki |
| Verify | Check a claimed improvement independently | Evidence-based verdict and limitations |
