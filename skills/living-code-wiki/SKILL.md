---
name: living-code-wiki
description: "Turn a codebase into a human-readable engineering wiki: architecture, the order of one unit of work, what runs in parallel, design rules, equations and their assumptions, and variable-based performance comparisons, with every claim pinned to the code and flagged when that code changes. Use when asked to explain, document or review how a codebase works for people, to build or refresh a code-linked overview or wiki, or to write up benchmark and speed comparisons from code and measurements."
---

# Living code wiki

Produces a small static site inside the repository that a new engineer can read in an hour and trust:

- **Home** with the reading path and a few measured readings.
- **Overview**: the order of one unit of work (a step, request, frame or batch), where each stage runs, what runs in parallel, why the order is what it is, and where the time goes.
- **One zoom-in page per component**, in the order the components run, each opening with the same order strip with its own stage lit.
- **Reference pages**: models and equations with their assumptions, a code map, and performance with variable-by-variable comparisons.

Three rules make it last:

1. **Pinned.** Pages describe one commit, read through `git show`, never the working tree.
2. **Cited and fingerprinted.** Every claim links to the symbol, block, JSON value or file it rests on. The builder fingerprints each citation (Python by AST, other languages by normalized text, so comments and formatting do not count). When a person signs a page, the fingerprints are stored; when the code changes, the page warns and `stale` names it.
3. **Generated numbers.** Line numbers, parameters, module tables, measured speeds and gaps to target are computed at build time. People write the explanation; the builder writes the numbers.

## Dependencies

| Tool | Used for | Needed | Get it |
| --- | --- | --- | --- |
| Python 3.10+, git | The builder `scripts/livewiki.py` (standard library only) | Always | |
| Archify 3.2+ with Node.js 18+ | Figures: sequence, lifecycle, waterfall and other native diagrams, as standalone interactive HTML | Required by default; only user-approved text-only wikis exempt | The `archify` skill (source `archify.si`); or set `ARCHIFY_BIN` to its `bin/archify.mjs` |
| Hallmark 2.x | Designing the reading pages and linting them (`scripts/sloplint.mjs`) | Recommended | The `hallmark` skill (`Nutlope/hallmark` on GitHub) |
| KaTeX 0.16 | Typesetting `$...$` and `$$...$$` | When a page has math | Loaded from jsDelivr by default; set `"katex"` in wiki.json to a vendored copy for offline reading |
| Chrome or Chromium | Archify's browser check, screenshot review | Optional | Set `ARCHIFY_CHROME`; Playwright for scripted screenshots |

### Dependency preflight (before starting the wiki)

Installing this skill with the skills CLI does not automatically install other skills. On first invocation, and whenever the environment changes, the agent must:

1. Check Python ≥ 3.10 and Git; check Node.js ≥ 18 for diagram and lint tooling. The current skills CLI may require a newer Node version; check its requirements if installation is needed.
2. Determine the intended agent and installation scope (project-local by default). Look for existing Archify and Hallmark installations in that agent's supported skill directories, including global installations, and check their version and required scripts. Do not reinstall working dependencies.
3. If a required dependency is missing or outdated, present the official source, requested scope and install command. If the user has authorized dependency installation, run the relevant commands from the target project root; otherwise ask before installing third-party code. Do not silently change globally installed skills, elevate privileges, or bypass unavailable network access. Read each installed dependency's own SKILL.md before using it.

For Codex, the project-local commands are:

```sh
npx -y skills@latest add https://archify.si --skill archify --agent codex --copy --yes
npx -y skills@latest add Nutlope/hallmark --skill hallmark --agent codex --yes
```

For another supported agent, replace `codex` with its CLI agent identifier. Add `--global` only when the user requests user-wide installation. Official sources: [Archify](https://archify.si/) and [Hallmark](https://github.com/Nutlope/hallmark).

4. Verify the installed Archify `bin/archify.mjs` (or a valid `ARCHIFY_BIN` override) and Hallmark `scripts/sloplint.mjs` actually exist and are usable; do not equate a successful install command with a successful dependency check. Ensure Archify is at least 3.2 and Hallmark is 2.x as specified above. Report any missing or incompatible dependency.
5. If Archify is unavailable, do not silently substitute Mermaid, custom SVG, or text-only output. Report the blocker; proceed text-only only when the user explicitly authorizes that exception. Set `figure_policy: "text-only"` and `text_only_reason` in wiki.json to record the exception. Otherwise the default `required` policy must remain. If Hallmark is unavailable, preserve the bundled theme and report that Hallmark lint was not run.

## Workflow

Make a task list from these steps; the last step is always checking the result in a browser.

1. **Pin and scope.** Note the commit (`git rev-parse --short HEAD`) and any uncommitted changes under the source folders; the wiki will not describe those. Ask what the readers already know and which questions they arrive with. Default reader: an engineer joining the project.
2. **Analyse through seven lenses** and keep the answers in working notes: purpose and boundary, static architecture, the order of one unit of work, concurrency and placement, design rules, equations and assumptions, performance evidence. Verify every order and placement claim at the call site. Read [references/01-analyze.md](references/01-analyze.md).
3. **Plan the pages** from the notes: overview, one page per component in run order, reference pages. Write `wiki.json` (stages, groups, pages). Read [references/02-page-patterns.md](references/02-page-patterns.md).
4. **Scaffold.** `python3 <skill>/scripts/livewiki.py --wiki docs/wiki init --title "Project"` creates `docs/wiki/src/` with templates and vendors the builder to `docs/wiki/src/livewiki.py`, so the project does not depend on this skill afterwards. Add `.livewiki-build/` to `.gitignore`.
5. **Write the pages.** Replace every `[[...]]` placeholder (the build refuses to run while any remain). Lede first: the one-sentence answer. Cite with `sym:`, `span:`, `json:` or `file:`. Type no measured number; use `{{bench.*}}` and `::gen` blocks.
6. **Use Archify (mandatory by default).** Embed at least one code-cited Archify sequence diagram of the main execution flow in the overview page; split long flows into multiple figures. Draw additional figures where order, state or time is the point. Do not substitute other diagram tools. One Archify spec per figure in `src/figures/<id>.<type>.json`, each node citing its code. Read [references/03-figures.md](references/03-figures.md).
7. **Write the equations** off the code, in code order, with the code's precision, clamps and defaults, and list what the model leaves out. Read [references/04-equations.md](references/04-equations.md).
8. **Bring in the benchmarks** as a frozen campaign in the `livewiki-benchmark/1` schema: metric, variables and levels, protocol, environment, trials, stage times, targets. Compare by matrix, by paired effect, and by time split. Read [references/05-benchmarks.md](references/05-benchmarks.md).
9. **Design and lint.** The shipped theme follows Hallmark's long-document rules in dark and light. To give the project its own look, run Hallmark on `src/site/wiki.css`, keeping the class names. Lint every page with Hallmark's `sloplint.mjs`. Read [references/06-design.md](references/06-design.md).
10. **Build, check, look.** `python3 docs/wiki/src/livewiki.py build`, then `check`. Open the pages at desktop and phone widths, in dark and light, and fix what reads badly: clipped figures, overflowing equations, cramped tables.
11. **Hand over the review loop.** A person reads each page against the code and runs `sign PAGE --by NAME`. Add `templates/test_wiki.py` to the test suite so `check` runs in CI. Read [references/07-keep-current.md](references/07-keep-current.md).

An agent may draft pages, build, and run `check` and `stale`. Only a person signs, because the signature means "I read this against the code".

## Refresh an existing wiki

Trigger with: "Use living-code-wiki to refresh the existing wiki at docs/wiki against HEAD. Preserve the layout, existing explanations and review history; upgrade the vendored builder, add missing Archify diagrams, regenerate and check."

Do not run init over an existing wiki. Locate its src/wiki.json, manifest.json and reviews.json; inspect the old pinned commit and current HEAD, run stale, and review the code diff and its cited symbols. If upgrading from an older skill, replace only the vendored src/livewiki.py with the current skill's scripts/livewiki.py after checking for project-specific modifications; merge any customizations rather than overwriting them. Keep existing wiki sources, plugins, assets and review records. Add the required overview sequence figure with citations to committed code, refresh affected pages and facts, and only use newly measured benchmark evidence. Run build --force on the first upgraded build, then check. Inspect the rendered diagram in the browser. Do not sign on the user's behalf.

## Builder reference

```sh
python3 docs/wiki/src/livewiki.py build [--force] [--no-figures]   # facts, figures, pages, home, manifest
python3 docs/wiki/src/livewiki.py check [--strict]                 # verify without writing (run in CI)
python3 docs/wiki/src/livewiki.py stale                            # pages whose cited code changed since review
python3 docs/wiki/src/livewiki.py sign PAGE --by NAME              # record a review against HEAD, then rebuild
```

| In a page | Becomes |
| --- | --- |
| `[label](sym:pkg.module:Class.method)` | A link to that Python symbol at the pinned commit; AST fingerprint |
| `[label](span:path/file.cu#regex)` | The block starting at the first line matching the regex (brace or indentation block; `@@end-regex` sets the end); any language |
| `[label](json:path/file.json#a.b)` | A JSON value |
| `[label](file:path)` | A whole file |
| `::code <citation> [title="..."] [lang=...]` | The cited code, excerpted at the pinned commit |
| `::figure <id> caption="..."` | An embedded Archify figure, sized from its drawing, linked to its full view |
| `::stages [id,id]` | The order strip from `wiki.json` with those stages lit |
| `::gen <name> key=value` | A generated block (below) |
| `{{rev.short}}`, `{{bench.<case>}}`, `{{bench.<case>.share.<stage>}}`, `{{bench.<case>.gap}}`, `{{facts.<key>}}` | Generated values |
| `$x$`, `$$...$$`, `> note`, `> !warning note`, `<!-- authoring note -->` | Math, callouts, notes left out of the page |

| Generator | Shows |
| --- | --- |
| `bench-protocol` | Metric definition, variables and levels, protocol, environment, commit measured |
| `bench-cases [where=v=x]` | Every case with its levels, mean, range and trial count |
| `bench-matrix rows=A cols=B [where=C=x]` | The metric over two variables, others held fixed |
| `bench-effect var=A [base=x] [where=...]` | Paired ratios for one variable, every other variable held equal, and their geometric mean |
| `bench-bars [where=...] [lead=case]` | All matching cases as bars, best first, targets listed |
| `bench-split case=X` | Where one case spends its time, by stage |
| `bench-compare base=X other=Y` | Two cases (or `set:case` across campaigns) with stage-by-stage ratios |
| `bench-readings cases=X,Y` | Large readings for a few cases |
| `code-size root=src depth=1 [ext=.py,.cu]` | Files and lines per folder |
| `py-layers package=src/pkg` | Modules stacked by import depth |
| `py-imports package=src/pkg [reduce=yes]` | Each module's layer, lines, imports both ways, and description |

Project-specific generators, generated figures and `{{facts.*}}` values go in `src/plugins.py` (see the template). `wiki.json` also takes `coverage` rules (every name a symbol defines must appear on a page, for example every state of an enum), `generated_figures` (a `bench-waterfall` timeline from stage times), `retired` page redirects, and `descriptions` for modules.

## Definition of done

- The overview answers, before anything else: in what order do the parts run, on what, and what runs in parallel. A reader can name every sync point.
- Each component page opens with the order strip, says what the component guards, lists its steps in call order, and shows its inputs and outputs.
- Every equation is read off the code, every symbol is defined before use, and the assumptions and omissions are listed.
- Every measured number is generated from a frozen campaign whose protocol and environment are shown on the page.
- The overview embeds a code-cited Archify sequence figure, rendered through the builder and recorded with `renderer: archify` in manifest.json; no `--no-figures` unless the user explicitly approved a text-only wiki.
- `build` and `check` pass; no page has placeholders; `sloplint` reports no failures; pages read well at 1440 px and 390 px, dark and light.
- Nothing in the output contains an absolute machine path, a credential or uncommitted work.

## Lessons that shaped this skill

- **Document layout for reading, diagrams for order, state and time.** Rendering whole pages as diagram boards or panel grids reads poorly; long text needs a document column, side navigation and a contents rail.
- **Readers assume parallelism.** Say plainly what is sequential and name each barrier, fence, join or drain.
- **Verify what actually runs.** A factory or config often swaps the implementation; describe the class the run uses, not the base class. Count launches and kernels in the code that runs.
- **Read the defaults.** A parameter missing from the config takes the code's default, which is often the surprising part of a model.
- **Split long figures.** A lifecycle of more than about five states, or a sequence of more than about ten messages, becomes several figures that overlap by one state.
- **Equations wrap.** Anything longer than about sixty characters goes into `aligned` rows, or it scrolls sideways on a phone.
- **Amdahl on the page.** Next to every time split, say what removing the biggest stage entirely would gain at most.
