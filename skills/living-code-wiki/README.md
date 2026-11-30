# Living Code Wiki

Turn an existing codebase into a readable engineering wiki pinned to a Git commit, with traceable code citations, execution order, concurrency, design rules, equations, and measured performance. The builder flags pages for review when their cited code changes.

## Install

```sh
npx skills add gcgloven/time-to-time-agent-skills --skill living-code-wiki
```

For Codex, append `-a codex`, or copy the entire `skills/living-code-wiki/` folder into `.agents/skills/` in your project.

### Install with dependencies (Codex)

Run these from the target project directory to install the skill and its companion skills together, at project scope:

```sh
npx -y skills@latest add gcgloven/time-to-time-agent-skills --skill living-code-wiki --agent codex --yes
npx -y skills@latest add https://archify.si --skill archify --agent codex --copy --yes
npx -y skills@latest add Nutlope/hallmark --skill hallmark --agent codex --yes
```

Or ask your agent: **"Install living-code-wiki with its Archify and Hallmark dependencies in this project, verify their versions and scripts, and report anything missing."** The skill now includes a dependency preflight; the agent checks what is already installed before taking action. Installation of companion skills is separate from installation of Python, Git, Node.js and any browser runtime. Review third-party sources before installation. See [Archify](https://archify.si/) and [Hallmark](https://github.com/Nutlope/hallmark).

## Requirements

- Python 3.10+ and Git for the standard-library builder.
- Archify 3.2+ and Node.js 18+ required for the overview execution-flow diagram unless the user explicitly approves a text-only wiki.
- Hallmark 2.x recommended for design and linting; Chromium/Chrome optional for screenshot review.
- KaTeX for math rendering; use a vendored copy for offline viewing.

See [SKILL.md](SKILL.md) for dependency details and the complete workflow.

## 1. First-time generation

Open the target Git repository in your coding agent (e.g. Codex). Install the skills above once, then make sure the code you want documented is committed. By default the wiki lives at `docs/wiki/`.

**Copy-paste prompt:**

> Use $living-code-wiki to create a new engineering wiki for this repository at docs/wiki, pinned to the current committed HEAD. Verify the required Archify dependency and read its SKILL.md. Analyze the architecture, execution order, concurrency, synchronization points, design rules, equations, assumptions, and performance evidence. Explain one complete unit of work, followed by component-level pages and references. Cite actual code for every technical claim. Generate and embed a code-cited Archify sequence diagram of the main execution flow in the overview, plus Archify diagrams for additional order, state, or timing explanations where useful. Do not substitute Mermaid or custom SVG, and do not use --no-figures. Use only measured benchmarks; report missing measurements. Build, check, and visually inspect desktop and mobile layouts. Report the pinned commit, wiki entry point, generated figures and validation results. Do not sign human reviews yourself.

The agent performs the analysis and runs the scaffold, then edits the wiki source files and generates the site. For reference, the builder commands are:

```sh
# Replace <skill-dir> with the installed skill directory.
python3 <skill-dir>/scripts/livewiki.py --wiki docs/wiki init --title "Project name"
# After the agent has populated the actual pages, figures and measurements:
python3 docs/wiki/src/livewiki.py build
python3 docs/wiki/src/livewiki.py check
```

Open `docs/wiki/index.html` in a browser (serve the directory locally if needed). Keep the wiki sources and generated outputs under version control; ignore the builder's temporary `.livewiki-build/` directory.

## 2. Subsequent rescan and update

When the code changes, commit the relevant changes first. Reopen the same project with the coding agent. If the skill has been updated, reinstall its latest version using the install command above. An existing wiki has its own vendored builder, so reinstalling the skill alone will not update that builder.

**Copy-paste prompt:**

> Use $living-code-wiki to rescan and refresh the existing generated wiki at docs/wiki against the current committed HEAD.
>
> 1. Verify the current skill and Archify dependency are installed and read both SKILL.md files.
> 2. Locate the existing wiki and preserve its layout, source pages, custom plugins, assets and human review history. Do not run init or start a new wiki.
> 3. Upgrade the vendored src/livewiki.py from the installed skill, preserving project-specific modifications.
> 4. Compare the previous revision in manifest.json with HEAD, run stale, and inspect the code differences. Update only affected explanations, execution order, citations, equations and performance evidence. Keep unchanged sections; do not invent new benchmark results.
> 5. Ensure the overview contains an embedded code-cited Archify sequence diagram. Update diagrams affected by code changes and generate missing ones. Do not substitute Mermaid or custom SVG.
> 6. On the first build after upgrading the builder, run build --force; on ordinary rescans run build. Then run check. Do not use --no-figures. Verify renderer: archify in manifest.json and inspect the interactive figures in a browser.
> 7. Report the old and new pinned commits, affected pages, regenerated figures, validation results, and pages requiring human re-review. Do not sign reviews yourself.

The regular rescan commands are:

```sh
python3 docs/wiki/src/livewiki.py stale
# Agent reviews the changed code and updates wiki sources before building.
python3 docs/wiki/src/livewiki.py build
python3 docs/wiki/src/livewiki.py check
```

A rebuild alone refreshes generated facts and figures but does not rewrite explanations; invoke the skill when the code changes. Use `build --force` when migrating from an older builder or when all figures need regeneration.

## 3. Human review and ongoing checks

Only a human who has checked the page against the source should record a review:

```sh
python3 docs/wiki/src/livewiki.py sign overview --by "Your name"
```

Run `stale` to identify review records whose cited code changed and `check` to verify the generated wiki. Use `check --strict` if warnings should also fail the check (including pages awaiting re-review). A CI example is available in [templates/test_wiki.py](templates/test_wiki.py).

The wiki describes committed code, not uncommitted work. Installing the skill does not grant access or publication permissions.
