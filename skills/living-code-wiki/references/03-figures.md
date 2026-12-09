# Figures with Archify

Archify draws native diagrams as standalone, interactive HTML that follows the reader's light or dark
setting, with each node linked to the code it describes. In this skill Archify draws **figures only**;
the pages around them are documents (see `06-design.md`). Read Archify's SKILL.md and its
`references/repository-authoring.md` before the first figure, and copy the closest file from its
`examples/` folder as a starting point.

## Which figure for which question

| The reader asks | Figure | Archify type | Keep it to |
| --- | --- | --- | --- |
| Who calls whom, in what order, across components? | Calls between participants on lifelines | `sequence` | 3 to 5 participants, at most about 10 messages |
| What states does a thing go through, and what moves it on? | States and guarded transitions | `lifecycle` | at most about 5 states on the main path |
| Where does the time go in one unit of work? | Spans on a time axis | `waterfall` | one unit; generate it from stage times |
| How is the system divided? | Components and connections | `architecture` | prefer an HTML layer stack (`::gen py-layers`) when there are many modules |
| How does data move and transform? | Sources, transforms, sinks | `dataflow` | one pipeline |
| What happened when? | Events on a line | `timeline` | campaign or release history |

The overview must include a code-cited Archify sequence diagram of the main execution flow by default. For additional figures, if a table or numbered list says it, use that instead. A figure earns its place when order, state or
time is the point.

## Spec conventions

- One file per figure: `src/figures/<id>.<type>.json` (for example `step.sequence.json`). The id is
  what `::figure <id>` uses.
- Cite code with `"sources": [{"sym": "pkg.mod:Class.method"}]`, `{"span": "path#regex"}`,
  `{"json": "path#key"}` or `{"file": "path"}`. The builder resolves them to path and lines at the
  pinned commit, keeps at most three per node, fingerprints them, and adds the repository link.
- Label participants and states the way pages name them, and put **where it runs** in the sublabel
  ("Main thread", "One thread per item", "Writer thread").
- Use message `variant` to separate the call that matters (`emphasis`) from returns (`return`).
  Put the guard or invariant in the message `note`.
- Lifecycle state types: `start`, `active`, `waiting`, `decision`, `success`, `failure`, `neutral`.
- Split a long loop into overlapping figures: each ends on the state the next begins with, and the
  last node's sublabel says "Next figure".
- Set `"meta": {"evidence": "illustrative"}` on any figure whose spacing is schematic.

Examples ship in `templates/examples/`: `step.sequence.json`, `job.lifecycle.json`, and
`generated-figures.example.json` for a timeline built from benchmark stage times.
These are templates, not runnable examples of a specific repository. Replace their
illustrative citations with real source references. A real build requires the
pinned Archify dependency; the dependency check itself never launches Archify.

## The generated timeline

Declare it in `wiki.json`:

```json
"generated_figures": {
  "one-step": {"kind": "bench-waterfall", "case": "default-case-id", "divide_by": 120000,
               "repeat": 1, "unit": "us", "sources": {"compute": "sym:pkg.compute:Compute.step"}}
}
```

`divide_by` turns the campaign's stage totals into one unit of work (for example the number of steps
in the measured window). `repeat` draws inner repetitions (several substeps per outer unit) as child
spans under one parent each. The stages come out in the order the benchmark lists them, which should
be call order.

## Building

`build` finalizes each figure whose resolved spec changed (`node archify.mjs finalize <type> ...
--quality showcase --json`), copies the HTML to `figures/`, and embeds it with `?embed=1`. The frame
height follows the drawing's aspect ratio, so figures fill the column without inner scrolling;
`::figure id height=600 fixed` overrides that.

- Archify publishes with hard links. On a network or virtual mount that refuses them, set
  `LIVEWIKI_BUILD_DIR` to a local folder.
- Without Chrome, Archify skips its browser check and says so; the builder accepts that when
  validate, deliver and check passed. Set `ARCHIFY_CHROME` to run it.
- `--no-figures` is allowed only for an explicitly user-approved text-only wiki (`figure_policy: "text-only"`, with `text_only_reason`). The default policy rejects a missing overview sequence diagram. The manifest records Archify-rendered output and hashes; older unmarked output is rebuilt.
- The builder finds Archify through `ARCHIFY_BIN`, `"archify"` in wiki.json, or the usual skill
  folders (`.agents/skills`, `.claude/skills`, `.codex/skills`, in the repository or your home folder).
  It verifies critical files against the immutable pin before launching the renderer;
  a mismatched first registered copy or override fails instead of silently falling back.
  Install or repair dependencies manually using the README guidance.

## Do not

- Render whole reading pages as Archify explainers or boards. Panels and boards scan well but read
  poorly as documents; keep prose in the document column.
- Draw an architecture diagram with dozens of nodes; crossings and labels collide. Use layers.
- Put measured timings on a sequence diagram; message spacing there is schematic.
