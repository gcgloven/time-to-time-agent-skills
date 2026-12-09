# Living Code Wiki

Turn an existing codebase into a readable engineering wiki pinned to a Git commit, with traceable code citations, execution order, concurrency, design rules, equations, and measured performance. The builder flags pages for review when their cited code changes.

## Install (human setup only)

After reviewing the source, the user may install the skill manually:

```sh
npx skills add gcgloven/time-to-time-agent-skills --skill living-code-wiki -a codex
```

Or copy the entire `skills/living-code-wiki/` folder into the target project's
`.agents/skills/` directory. Installing or invoking Living Code Wiki does not
install any other skill or grant execution permission. Setup, repair and
upgrades are human-owned; the agent reports missing dependencies and waits.

### Install prerequisites manually (human only)

| Dependency | Pinned source | Required? |
| --- | --- | --- |
| Archify 3.2.0 | [Reviewed release commit](https://github.com/tt-a1i/archify/tree/208acba8d412335185b2056fedf54b3405df43fb/archify) | Yes, for real wiki figures by default |
| Hallmark 2.0.0 | [Pinned skill commit](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) | Optional design and lint |

Review the dependency source and any existing installation first. From the
intended project directory, the user can run the following commands manually
for the missing dependencies only:

```sh
npx skills add https://github.com/tt-a1i/archify/tree/208acba8d412335185b2056fedf54b3405df43fb/archify --skill archify -a codex
npx skills add https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark --skill hallmark -a codex
```

These commands are human setup instructions, never agent workflow commands.
Do not replace an existing dependency without reviewing it. If your manager
cannot install a commit-pinned URL, copy the full skill directory from an
independently reviewed pinned checkout. Install Python 3.10+, Git, Node.js
18+ and optionally Chrome/Chromium through your approved system tooling.
KaTeX is needed for rendered equations; use a human-reviewed vendored copy
for offline viewing, or explicitly accept the existing CDN mode.

### Read-only dependency check

From the target repository root, after manual setup:

```sh
python3 .agents/skills/living-code-wiki/scripts/livewiki.py deps
```

For an existing wiki, include `--wiki docs/wiki` before `deps` to inspect its
configured Archify path. The checker verifies critical installed files against
immutable pins and prints the exact manual setup reminders if they are missing
or altered. It does not start programs, import project plugins, install anything,
or make network requests. Git and Node checks report presence only: confirm
their versions and trusted paths separately before running them. Critical file
fingerprints are not a full dependency-integrity attestation. A missing or
mismatched Archify blocks new figure generation; Hallmark remains optional.
If an explicit user-approved text-only policy applies, use `deps --text-only`.

One invocation of `$living-code-wiki` starts the workflow: it checks the
prerequisites, explicitly loads the verified Archify instructions for diagram
authoring, and loads verified Hallmark instructions when optional design/lint
work is requested and authorized. It does not automatically install or invoke
every dependency. The builder automatically invokes the pinned Archify renderer
when a real figure is new or stale; an archived `check` does not re-render it.

The builder is self-contained and carries its pins when vendored into `src/`.
Review the target's existing `src/plugins.py` before executing `build`, `check`,
`stale` or `sign`, because project plugin Python executes during those commands.
Use only reviewed local commands, and keep user-owned setup and authorization
separate from wiki generation. See [SKILL.md](SKILL.md) for the workflow.

## 1. First-time generation

Open the target Git repository in your coding agent (e.g. Codex). Install the skills above once, then make sure the code you want documented is committed. By default the wiki lives at `docs/wiki/`.

**Copy-paste prompt:**

> Use $living-code-wiki to create a new engineering wiki for this repository at docs/wiki, pinned to the current committed HEAD. Run the read-only dependency check; report missing dependencies for me to install manually. Read the verified Archify SKILL.md. Analyze the architecture, execution order, concurrency, synchronization points, design rules, equations, assumptions, and performance evidence. Explain one complete unit of work, followed by component-level pages and references. Cite actual code for every technical claim. Generate and embed a code-cited Archify sequence diagram of the main execution flow in the overview, plus Archify diagrams for additional order, state, or timing explanations where useful. Do not substitute Mermaid or custom SVG, and do not use --no-figures. Use only measured benchmarks; report missing measurements. Build, check, and visually inspect desktop and mobile layouts. Report the pinned commit, wiki entry point, generated figures and validation results. Do not sign human reviews yourself.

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
> 1. Run the read-only dependency check; report missing dependencies for me to install manually. Read the verified Archify SKILL.md.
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

## Validation

From this skill directory:

```sh
python3 -B -m unittest discover -s tests -v
```

With the reviewed pinned Archify installed and Node available, also exercise
the real source-cited sequence generation in a disposable Git repository:

```sh
LIVEWIKI_ARCHIFY_INTEGRATION=1 python3 -B -m unittest discover -s tests -v
```
