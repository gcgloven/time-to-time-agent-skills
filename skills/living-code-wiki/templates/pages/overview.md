---
lede: [[Answer the reader's first question in one or two sentences: in what order do the parts run, on what, and what (if anything) runs in parallel?]]
runs_on: [[e.g. one main thread, plus a GPU and an optional writer thread]]
---
<!--
The overview is the page readers open first. It answers ORDER and PLACEMENT before anything else.
Every row of the order table must be verified at the call site of the driver loop, not taken from
docstrings or older docs. See references/01-analyze.md, lenses 3 and 4.
-->
::stages

## The order of one [[unit of work]]

[[One paragraph: what starts a unit of work, how many times the inner stages repeat inside it, and what closes it. Cite the driver: [the driver loop](sym:package.module:Driver.run).]]

| Order | Stage | Runs on | Takes | Hands on |
| --- | --- | --- | --- | --- |
| 1 | [[[Stage name](sym:package.module:Class.method)]] | [[thread, process or device]] | [[its input]] | [[its output, and who receives it]] |
| 2 | [[...]] | [[...]] | [[...]] | [[...]] |

<!--
Optional timeline: a waterfall generated from the benchmark's stage times, declared in wiki.json under
"generated_figures" with kind "bench-waterfall". Then:
::figure one-step caption="One unit of work on a time axis. Durations are mean stage times from the benchmark, laid out in call order."
-->

## What runs in parallel

[[Name only the places that really do several things at once; one bullet each, with where it joins back.]]

- **[[Parallel place]].** [[What runs concurrently, and the barrier, fence, join or drain that ends it.]] See [[[the code](sym:...)]].

Everything else is sequential. [[Name the sync points a reader would not guess, e.g. a device fence after each step or a queue drained before a handshake.]]

## Why this order

- **[[A before B]].** [[The invariant this order protects.]]

## Where the time goes

[[Two sentences with generated numbers, e.g. "Stage X takes {{bench.case-id.share.x}} of the time." Link the performance page.]]

## Zoom in

| Component | Read it for |
| --- | --- |
| [[[Component](component.html)]] | [[the question this page answers]] |
