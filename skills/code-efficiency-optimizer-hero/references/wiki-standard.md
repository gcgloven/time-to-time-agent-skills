# Functional performance wiki standard

A review is an engineering decision aid. Let a reader go from a measured result
to the timer boundary, the responsible source, the work performed, and the
decision about its necessity. Archive the original review before modifying the
implementation; do not replace the evidence used to make the first decision.

## Editions

Use the user's requested path and existing documentation conventions. When
there is no existing convention, a campaign can use:

```text
<review-directory>/
  baseline/
    index.html
    review.json
    components/<functional-block>.html
  round-001/
    index.html
    review.json
    components/<functional-block>.html
  round-002/...
```

Keep raw benchmark/profiling evidence and reproducible commands in the target
project's established evidence location. A comparison points to its baseline
edition and the final retained capture. Preserve both original and intermediate
accepted baselines when a later review uses them.

## Edition 1: baseline review

The overview must present:

- Scope and the user goal, source revision/dirty snapshot, workload and work
  unit, runtime/hardware, measurement boundary, relevant configuration,
  repetitions, warm-up and evidence links. Label missing facts.
- Execution architecture: actual source-linked responsibilities, data/control
  flow, owners, execution cadence, dependencies and completion boundaries.
  Use a sequence view for genuinely sequential work, a dataflow/architecture
  view for ownership, and a timing waterfall for overlapped work as appropriate.
- End-to-end wall/throughput and relevant latency/tail costs, disjoint wall
  accounting, named waits, and functional blocks. Identify the denominator,
  units and unaccounted wall. Nested, inclusive and overlapping costs are
  explanatory; they are not extra additive wall.
- Clickable or expandable functional details. For each block show purpose,
  what it consumes/produces, whose facts it trusts, when inputs change,
  frequency/calls, complexity and scale, measured cost/timer type, source
  definitions and relevant dependencies, and why the work is necessary.
  Include selected source excerpts with their revision and line references
  when they help human review. Distinguish observed call paths from static
  source relationships.
- Actual correctness checks and their result, current limitations, proposed
  investigation questions and the working budget if requested. Do not imply
  that code analysis alone proves runtime performance.

If there is no usable matched measurement, deliver a source-grounded
**static-only** review. Leave measured values unavailable. Capture a baseline
before an optimization claim is made.

This edition is the user's review surface, not an authorization to edit code.

## Side-by-side functional case matrix

Use the [numerical reporting standard](performance-accounting.md#numerical-reporting-standard):
computation defaults to µs, with one chosen unit across the whole table.
Group related cases by execution mode or workload condition in collapsible
panels. Align rows by the same functional responsibility, not merely by
identical implementation names. Link each measured cell or same-case
before/after row to its component and source evidence.

For each case column, a timed cell must contain:

| Cell field | Definition |
| --- | --- |
| Stage total | Mean stage elapsed time per completed normal trial |
| Case % | Stage elapsed / full case elapsed × 100, pooled over trials |
| Per-unit cost | Pooled stage elapsed / completed work units |
| Timing ownership | Inline/exclusive, explicit blocking, nested in a parent, or overlapping worker/device time |
| Before/after delta | Absolute per-unit change and % when the paired capture and timing meaning are comparable |

Include a total elapsed row (100%), unattributed/uncaptured wall and overall
throughput. A baseline edition has the current version's columns, while the
comparison edition pairs before and after columns within each case. Display
case-specific timing conditions and source identity on the linked case pages.
Different workloads/configurations may sit side by side descriptively; they
are not causal before/after experiments unless paired and comparable.

Apply the shared [Performance Wiki visual theme](visual-theme.md) to all
overview, case and component pages. Use the fixed functional timing colours
and visible legend: blue for inline computation, orange for blocking,
striped blue for concurrent work, purple for known measured-stage subtotals.
Nested/inclusive timers keep their actual timing type and name the enclosing
scope; they are not automatically subtotals. All ratios use the displayed
case's own elapsed denominator. Nested, overlapping and subtotal values
are non-additive; overlaps may exceed 100% and their bars are capped. Use —
for unavailable or unmatched timers, not a fabricated zero. A percentage
of case wall is not a percentage improvement. Before/after series use a
separate grey/blue palette.

## Edition 2: side-by-side comparison

Use the same work unit, timing boundary, functional identities and measurement
units as the baseline. A renamed, split or merged block needs an explicit
mapping; don't equate different responsibilities just because labels match.

The report adds:

- Before/after architecture and decisions, including what work was eliminated,
  relocated or accelerated and which contracts were preserved.
- Side-by-side whole-path wall time, throughput, relevant tails, per-block cost,
  absolute and percentage deltas, working targets and remaining gap. Show run
  inventory and dispersion. Keep worker/device and nested profiles separately
  labeled.
- Source and environment for both captures. Indicate **matched**, **historical /
  different conditions**, or **unassessed** comparability. Withhold causal
  speedup claims when evidence does not support them.
- Behavior equivalence evidence, completed count/quality and delivery or
  completion obligations, applicable regression checks, limitations and
  future bottlenecks. Include negative or inconclusive results honestly.
- A decision record for interventions (retained, reverted, not measured or
  deferred). The current performance headline describes the retained source,
  not a discarded prototype or a different diagnostic workload.

A missing after-block timing is unavailable, not zero. Zero is appropriate
only when the work was actually measured as zero or its removal is established
within the same accounting partition. Do not add a nested cost on top of its
parent. Never mix instrumented profile time into a normal-run wall total.

## Delivery standard

Use the project's existing report generator only if it enforces the same
requirements, or use the bundled renderer. Both source-backed Archify
architecture and sequence diagrams are required for every real capture,
including static reviews and each case in a comparison. The builder finalizes
the figures before publishing any pages, embeds them in the overview and
in each component's capture-specific context, and provides full-view links.
Use the [native diagram sizing contract](visual-theme.md#native-diagrams):
embed the verified native drawing at its responsive intrinsic height and
refine it on same-origin pages, rather than imposing a fixed-height nested
scroll viewport. Preserve the original interactive standalone HTML.
Keep images/styles/assets local; the rendered report does not require
installed skills or a network connection to read.

Verify numerics against the saved capture, check required links and code
references against the intended source, and regenerate the overview and all
component pages together. Use the renderer's `--check` for freshness if using
it. Inspect the rendered page when available. Do not imply a visual check that
was not performed.

## Required Archify figures

Supply the following fields in **each** baseline and treatment capture:

| Field | Meaning |
| --- | --- |
| `source_revision` | Full 40-character lowercase Git revision of the exact reviewed source snapshot. |
| `archify.repo_root` | Path to the Git repository containing that revision, resolved from the command's working directory (prefer an absolute path). |
| `archify.architecture` | Complete native Archify architecture JSON candidate. |
| `archify.sequence` | Complete native Archify sequence JSON candidate showing one actual completed unit of work. |

The candidates are inline JSON objects, not pre-rendered URLs. Author them
using the installed Archify skill's repository-backed instructions and its
architecture, sequence and common schemas. Each candidate's
`meta.repository.revision` must equal the capture's `source_revision`;
use the actual credential-free repository URL and appropriate link mode.
Every non-external component/participant needs source citations with
repository-relative `path`, `line`, and optional `end_line`. Trace
relationships and messages from real call sites, not timer rankings or
the unordered functional block list. Use the capture's source evidence to
explain branches and waiting/completion semantics. A sequence's graphical
coordinates are not measured durations.

If a capture includes dirty changes, preserve the exact reviewed bytes in
an isolated committed evidence snapshot (e.g. a separate disposable Git
repository). Use that snapshot's actual revision and repository identity
in the review and both candidates. Never mutate the target repository's
history or attribute dirty bytes to its unchanged HEAD. Before an
optimization, retain the baseline candidates and snapshot; after the
intervention, author candidates for the retained implementation. The same
revision may be available in the same Git object database; do not use the
current working tree as evidence for an older capture.

The renderer invokes `node <ARCHIFY_BIN> finalize <type> ... --repo-root ...`
for both candidates with their quality profile (showcase by default). It
requires successful validation, delivery, strict provenance check and
browser-check. Missing dependencies or any failed gate stop the build;
repair the candidate or environment, rather than replacing it with a
non-Archify image. No text-only mode exists for real reviews.

Each edition (including each matrix child) contains:

```text
figure-manifest.json
figures/
  baseline/
    architecture.json
    architecture.html
    architecture.delivery.json
    architecture.finalize-summary.json
    sequence.json
    sequence.html
    sequence.delivery.json
    sequence.finalize-summary.json
  treatment/                  # comparison only, same files for after
```

The manifest binds each figure to its capture hash, source revision, native
candidate, Archify receipt and HTML bytes. `--check` verifies these archived
files and exact hashes, plus every generated page, without rerunning Archify
or rereading a changed checkout. A missing or stale figure fails the check.
For a new capture or a changed candidate, use a new edition directory.
The archived receipts retain the original build paths; they are evidence
of that finalization, not live links to those temporary directories.

Only the bundled fictional examples use the explicit top-level
`figure_policy: "illustrative-only"`. It is rejected if any case contains
a measured or static capture and never serves as a fallback for a failed
real build. The default policy is `required`.

## Portable renderer input

[`scripts/render_wiki.py`](../scripts/render_wiki.py) accepts a UTF-8 JSON document. The example files in
[`examples/`](../examples/) illustrate both editions, with fictional timings clearly labeled
as illustrative.

| Field | Meaning |
| --- | --- |
| `title`, `work_unit` | Review title and denominator, e.g. batch, request or completed frame. |
| `display_unit` | Optional `us` (default), `ns`, `ms`, `s`, `min` or `h`. Raw time fields always use milliseconds. |
| `target_ms_per_unit` | Optional positive amortized wall budget. It is a goal, not a measured value. |
| `goal`, `contract` | Objective and observable behavior/quality/completion obligations. |
| `baseline` | Required capture description (see below). |
| `treatment` | Optional second capture, retaining independent source and evidence. |
| `comparison` | Required with treatment: `status` = `matched`, `historical`, or `unassessed`; `reason`; optional `baseline_href` relative to the comparison index; optional `decisions` list. |
| `next_steps` | Optional list of review questions or proposed next interventions. |
| `primary_case`, `cases` | Optional multi-case layout; see below. The main baseline/treatment is the primary case. |
| `figure_policy` | Default `required`; `illustrative-only` is reserved for fictional examples. |

A capture:

- `label`, `source`, `evidence_kind` (`measured`, `static`, or
  `illustrative`), `workload`, `environment`, `timer_boundary`,
  `conditions`, `command`, and optional `evidence_links`. Record source
  snapshots and actual observed facts; do not collect secrets for reporting.
- `runs`: measured or illustrative captures contain records
  `{"wall_ms": 12, "units": 1, "stages_ms": {"parse": 3}}`.
  The work unit must match the top-level definition. Static captures have an
  empty run list. Omit unavailable stage measurements. Supply stage durations
  from the same normal run, when available.
- `blocks`: list of objects with a stable lowercase `id` (letters, digits,
  hyphens or underscores), `label`, `kind` (`exclusive`, `nested`,
  `overlap`, or `unmeasured`); optional `parent` block id. The same id in
  both captures means the same functional responsibility and timing meaning;
  use different ids for materially changed scopes. Only root-exclusive
  blocks form the disjoint wall partition. Optional unique `matrix_key`
  aligns equivalent responsibilities across different implementations;
  `matrix_label` supplies the shared row label. Within a comparable
  before/after case keep the same underlying block id. Optional
  `activity: "wait"` marks an explicit blocking exclusive interval;
  `timing_owner` names the measured thread, worker or device.
- Block review fields: `role`, `owner`, `inputs`, `outputs`,
  `frequency`, `change_trigger`, `complexity`, `necessity`,
  optional `budget_ms_per_unit`, `profile` (labeled separate evidence),
  `sources` (list of `location`, optional `revision`, `href`, `snippet`),
  and `notes`. Supply real source evidence for a real review.
- Optional `flow`: a list of `{"from": "read", "to": "parse",
  "label": "input records"}` relationships grounded in code;
  `diagrams`: optional supplemental list of `label` and `href` values,
  not a replacement for required native candidates.
- `source_revision` and `archify`: the [required figure inputs](#required-archify-figures).
- Optional `metrics`: list of `id`, `label`, `value`, `unit`,
  and `definition` for separately measured quantities, including latency
  distributions or resource use. The report compares values only when id,
  unit and definition match under comparable conditions.
- `checks`: list of `label`, `result` and `evidence`; optional
  `limitations`: list of strings.

For a matched comparison, workload, environment, conditions and timing
boundary must match between captures. Source revisions normally differ.
Use `historical` or `unassessed` when the context differs or is not known.
The renderer only computes comparable deltas for matching evidence kinds,
definitions and timing classes. Accounted and residual wall deltas also
require the same measured exclusive block inventory. It does not independently prove that the
supplied measurements or claims are correct.

### Multiple cases

The root capture pair remains the primary review. Supply a `primary_case`
object with `id`, `label` and `group` (panel title) to name it. Supply
additional `cases` entries, each with a unique `id`, `label`, optional
`group`, full `baseline` and optional `treatment` plus its own
`comparison` declaration. A case can declare its own goal, contract,
target_ms_per_unit and next_steps; the root work unit and display unit are
shared. Cases with the same group appear side by side; each treatment is
compared only against its own reference. A missing timer remains unavailable.

The main index contains collapsible grouped matrices and links to the
additional full reviews at `cases/<id>/index.html` with their own component
pages and evidence model. Relative evidence/source/diagram links in each
additional capture resolve against that case's own index; set them
accordingly. The [matrix comparison example](../examples/catalog-matrix-comparison.json) shows
four independent cases in two groups, each with paired illustrative results.

All `href` links to local evidence, source and diagrams are relative to the
generated index; component pages adapt those links. URLs using HTTP(S) are
allowed as links, not fetched. Source excerpts are escaped text. The generator
writes the input model beside the HTML and refuses to replace an existing
edition with different data; use a fresh directory for a new capture.

```sh
python3 scripts/render_wiki.py examples/catalog-matrix-baseline.json --output <baseline-dir>
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output <comparison-dir>
python3 scripts/render_wiki.py examples/catalog-matrix-comparison.json --output <comparison-dir> --check
```

Use the actual script path when invoking from another project. Generated
review artifacts belong to that project; they are not part of the public skill.
