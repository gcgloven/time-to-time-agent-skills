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

Use the existing project report builder if appropriate, or use the bundled
offline renderer (Python 3.10+, standard library only). It renders
Archify-linked evidence as static HTML for viewing without installed skills;
as a standalone utility it can render examples without running the optimizer.
From this skill folder:

```sh
python3 scripts/render_wiki.py examples/catalog-matrix-baseline.json --output /tmp/hero-review/baseline
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output /tmp/hero-review/round-001
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output /tmp/hero-review/round-001 --check
```

Open the generated `index.html` files and use the functional block links.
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

## Public package boundary

The skill folder contains only general methods, templates, original tooling,
and domain-independent examples. Generated reviews and raw profiles from a
target application belong in that project's local evidence location, not
inside this distributable skill. Do not export a private project, its
configuration, source excerpts, captured data, internal links, credentials
or history along with the skill.
