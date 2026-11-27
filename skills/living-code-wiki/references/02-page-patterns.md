# Page patterns

Readers arrive with one question at a time. The site is organised so that each question has one page,
and every page answers in its first sentence.

## Information architecture

| Level | Pages | Answers |
| --- | --- | --- |
| Start here | `overview` | In what order do the parts run, on what, what runs in parallel, where does the time go |
| Components, in the order they run | one page per component | What this part guards, its steps in order, its inputs and outputs, its code |
| Reference | `models`, `code-map`, `performance` | Equations and assumptions; modules, layers and entry points; measured speed and comparisons |

Name components the way the team says them, not by class name. List them in `wiki.json` in run order,
and give each a stage in `"stages"` so the order strip links to it. A component that runs in two
places (before and after another stage) gets one page and lights two stages (`::stages a,b`).

When a page is renamed or merged, add `"retired": {"old-id": "new-id"}` so old links redirect.

## The overview

In this order:

1. **Lede:** the order and the parallelism in one or two sentences.
2. `::stages` with nothing lit.
3. **The order of one unit of work:** a sentence on what opens and closes the unit and how often inner
   stages repeat, then the order table: `Order | Stage | Runs on | Takes | Hands on`. Each stage links
   to its code. Opening and closing conditions are their own rows (for example "1, opens" and "1, closes").
4. **A timeline figure** of one unit, if stage times exist (a `bench-waterfall`; see `03-figures.md`).
5. **What runs in parallel:** only the true parallel places, each with its join point. Then one sentence:
   everything else is sequential, naming the sync points a reader would not guess.
6. **Why this order:** one bullet per adjacent pair, the invariant it protects.
7. **Where the time goes:** two generated numbers and a link to the performance page.
8. **Zoom in:** a table of components and the question each page answers.

## A component page

1. **Lede:** what it decides or computes, where it runs, where it sits in the order.
2. `::stages <its stage>`.
3. **What it guards:** `Rule | Where`, the invariants and refusals it enforces.
4. **In order:** a numbered list of its internal steps in call order, each with a citation. Fast paths
   and the condition that picks them get their own subsection.
5. **A figure** when calls cross components (sequence) or the component owns states (lifecycle).
6. **Inputs and outputs:** `Call | Reads | Writes`.
7. **Equations,** if it computes them, or a link to the models page.
8. **The code:** one `::code` excerpt of the function a reader should open first.

## Reference pages

**Models and equations.** Parameters (generated from config), state and update equations, termination
conditions, the differences between implementations, and an assumptions table with a "not modeled"
callout. See `04-equations.md`.

**Code map.** Layers (`::gen py-layers` or a hand-written stack for other languages), modules with
imports both ways and a one-line description each (`::gen py-imports`, descriptions in wiki.json),
size by folder, entry points, and a "to change X, start in Y" table.

**Performance and comparisons.** The headline with its gap to target, how it was measured, every case,
a matrix over the two variables that matter most, the effect of each variable with others held equal,
the time split with the Amdahl bound, campaign-to-campaign comparisons, and the commands to measure
again. See `05-benchmarks.md`.

## Writing rules

- **Lede first.** The first sentence answers the page's question; the rest supports it.
- **Headings say what the section answers** ("What runs in parallel", "Why this order"), not topics ("Concurrency").
- **One idea per section;** a table when the reader compares, a numbered list when order matters, prose otherwise.
- **Define before use.** Every symbol, unit and abbreviation is introduced in words before its first use.
- **Units always,** and ranges written "a to b".
- **Generated numbers only.** A measured or configured value in prose is a `{{...}}` value or comes from `::gen`.
- **Captions say what to look at,** and whether spacing is measured or schematic.
- **Name places concretely:** "main thread", "one GPU thread per item", "the writer thread", not "the backend".
- **Plain verbs, no marketing.** "Checks", "waits", "copies", not "leverages" or "seamlessly".
- **Say what is not there.** A "not modeled" or "not measured" line prevents more wrong conclusions than a paragraph of detail.
- Keep authoring notes in `<!-- ... -->`; they never reach the page.
