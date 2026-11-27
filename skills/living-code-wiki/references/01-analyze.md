# Analysing a codebase for a human-readable wiki

Read the code through seven lenses, in this order. Each lens ends in a small table or list in your
working notes; the pages are written from those notes, not from memory. Work at the pinned commit
(`git show HEAD:path`), and treat old docs, READMEs and docstrings as claims to check, not facts.

## Evidence discipline

- **Cite as you go.** Every note line carries the citation it rests on (`sym:pkg.mod:Class.method`,
  `span:path#regex`, `json:path#key`). A note without a citation is a guess; mark it as one.
- **Confirm at the call site.** Order, multiplicity and placement are proven where a function is
  called, not where it is defined. A method that exists is not a method that runs.
- **Follow the factory.** When a config value, registry or factory chooses an implementation, find
  the one the documented run uses, and describe that class, not the base class.
- **Read defaults.** For every parameter, check whether the config sets it; if not, the code default
  applies. Defaults are where models hide their assumptions.
- **Separate measured from schematic.** Timings come from a benchmark campaign; diagram spacing is
  illustrative unless built from those timings.
- **Note uncommitted work** under the source folders and leave it out; the wiki describes the commit.

Useful searches (adapt names to the language):

```sh
git ls-files | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn | head -30          # where the code is
rg -n "def main|if __name__|argparse|click\.|@app\.|fn main|int main" --type-add 'src:*.{py,rs,go,c,cc,cpp,cu,ts,js}' -t src
rg -n "Thread\(|ThreadPool|ProcessPool|asyncio|multiprocessing|concurrent\.futures|std::thread|tokio|rayon"
rg -n "synchronize|\.join\(|\.wait\(|barrier|fence|Queue\(|\.drain|task_done|Event\(\)"
rg -n "__global__|@cuda\.jit|@triton\.jit|@jax\.jit|@njit|@jit|prange|launch|capture|stream"
rg -n "raise |assert |panic!|throw |Error\(" -g '!tests'                        # rules the code enforces
rg -n "time\.perf_counter|monotonic|Stopwatch|timer|profile" -g '!tests'          # where it measures itself
```

## Lens 1: purpose and boundary

What goes in, what comes out, who calls it. Find the entry points (CLI dispatch tables, `main`,
service handlers, job definitions), the configuration files they read, and the outputs they write.

Notes: a one-sentence purpose; an entry-point table (command, what it does, citation); the config
files and which sections matter.

## Lens 2: static architecture

How the code is divided and which way dependencies point.

- List modules or packages with their size (`::gen code-size`, `::gen py-imports`).
- Draw the import graph and reduce it (drop an edge a longer chain implies). Layers fall out of it:
  a module's layer is one more than the deepest layer it imports.
- Look for an enforced layering rule (an import-linter config, a test that checks imports) and quote it.
- Name the **owner** of each piece of state: which module is the authority that may change it, and
  which only read it. Ownership explains more than the folder tree does.

Notes: a module table (module, layer, lines, imports, holds), the layering rule if any, an ownership
table (state, owner, readers).

## Lens 3: the order of one unit of work

This is the lens readers need most. Pick the unit the system repeats: a simulation step, a request,
a frame, a batch, an epoch. Then trace one unit from the driver loop to the end.

1. Find the driver loop and read it top to bottom. Write each call as a row.
2. For every row record: **order**, **stage**, **runs on** (lens 4), **takes** (input), **hands on**
   (output and receiver). Cite the call site.
3. Record **multiplicity**: inner stages that repeat N times per outer unit (substeps per frame,
   retries per request), and what decides N.
4. Record what **opens and closes** the unit: a time window, a lock, a transaction, a barrier, a
   handshake. These become the first and last rows.
5. Look inside each stage for its own order (the component pages zoom into these), including fast
   paths that skip work and the condition that chooses them.
6. Write down **why this order**: for each adjacent pair, the invariant the order protects (decide only
   on completed state; publish only what was committed; never advance past unwritten output).

Notes: the order table; a list of opening and closing conditions; per-component step lists; a
"why this order" list.

## Lens 4: concurrency and placement

Where each stage runs and what truly runs at the same time.

- For each stage, mark the place: main thread, a named worker thread, a process, a device (GPU,
  accelerator), a remote service.
- List **only** the places that do several things at once: device kernels (and their launch
  dimension, for example one thread per item), thread pools, async tasks, background writers.
- For each parallel place, find where it **joins back**: device synchronize or fence, thread join,
  queue drain, barrier, future result. That join is what makes the rest sequential.
- Check ordering guarantees (ordered queue, single consumer) and back-pressure (bounded queue sizes).
- For device code, count kernels and launches in the path that runs, note whether launches are
  captured and replayed (graphs), and where host and device copy data.

Notes: a placement column for the order table; a short "runs in parallel" list with each join point;
a sentence stating that everything else is sequential, and why.

## Lens 5: design considerations

The rules the code enforces and the trade-offs it makes.

- **Invariants and refusals:** guard clauses, validations, raised errors. Each is a rule with a citation.
- **Failure semantics:** fail fast or retry; whether partial updates can be observed; what is rolled back.
- **Immutability and handoff:** where data is frozen before it crosses a boundary.
- **Determinism:** ordering that makes results reproducible (fixed iteration order, seeded randomness).
- **Precision and representation:** float32 against float64, fixed-point, units, tolerances.
- **Deliberate omissions:** what is not modeled or not supported, stated in code or docs.
- **Alternatives present in the code:** a reference implementation next to an optimized one, and
  where they differ.

Notes: a rules table (rule, consequence, where enforced); a trade-offs list.

## Lens 6: equations and assumptions

For each numerical component, read the update off the code. See `04-equations.md`.

Notes: symbols with units and sources; each update in code order; parameters with values from config
or defaults; termination tolerances; differences between implementations; an assumptions table.

## Lens 7: performance evidence

What is measured, how, and what it shows. See `05-benchmarks.md`.

- Find the harness, the metric's exact definition, the variables it sweeps, the protocol (warm-up,
  measured window, trials) and where it records stage timers.
- Find the latest frozen result and the commit it measured. If none is frozen, ask before running a
  campaign: benchmarks take time and machines.
- From the stage times, compute each stage's share of the total and the Amdahl bound for removing
  the largest one.

Notes: metric definition, variables and levels, protocol, environment, the campaign file, the
default case, the time split, the gap to each target.

## Pitfalls seen in practice

- Describing a single kernel launch where the running path replays a captured graph of several kernels.
- Calling a stage parallel because it loops over many items, when the loop runs on one thread.
- Missing a fast path that skips most of a stage for unchanged items, which changes what dominates time.
- Taking a docstring's order over the driver loop's order.
- Quoting a parameter from config when the run overrides it, or missing one the config never sets.
- Reading the working tree while the wiki is pinned to the commit.
