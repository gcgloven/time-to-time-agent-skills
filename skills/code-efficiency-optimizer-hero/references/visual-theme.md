# Performance Wiki — standard visual theme

Apply this contract to every baseline, comparison, case and component page.
The shared CSS and offline theme controls in
[`scripts/render_wiki.py`](../scripts/render_wiki.py) are the implementation
source of truth. Preserve genuine Archify output and the diagram's own
semantic colours; embed it without rewriting the generated artifact.

## Shared palette

| CSS variable | Light (default) | Dark |
| --- | --- | --- |
| `--paper` | `#f5f7fa` | `#101923` |
| `--surface` | `#ffffff` | `#162331` |
| `--ink` | `#172437` | `#e5edf7` |
| `--muted` | `#58677c` | `#a9b9cc` |
| `--line` | `#dbe3ec` | `#304052` |
| `--nav` | `#101e30` | `#0b131d` |
| `--nav-text` | `#c7d4e4` | `#c7d4e4` |
| `--blue` | `#1764c0` | `#7cb5ff` |
| `--teal` | `#087f71` | `#6fd2bc` |
| `--soft` | `#eaf4f3` | `#153631` |
| `--code` | `#eef2f7` | `#213244` |
| `--before` | `#8898ad` | `#8b9cb2` |
| `--after` | `#1764c0` | `#7cb5ff` |
| `--shadow` | `0 10px 35px #15233a07` | `none` |

Use `:root[data-theme="dark"]` for the dark palette. Default to light
independently of the operating system's preference. A labelled toggle retains
the theme through same-origin local storage; local file navigation also carries
the selection so browsers with per-file storage can preserve it. Pages remain
readable with scripts disabled. Do not change source, evidence or diagram links
to accommodate the theme.

## Functional timing colours (fixed in both themes)

| Work type | Colour | CSS class |
| --- | --- | --- |
| Inline computation | `#377bc8` | `stage-bar` |
| Blocking, synchronization or waiting | `#c78324` | `stage-bar-wait` |
| Concurrent worker/device execution | Stripes `#377bc8` / `#76a6dc` | `stage-bar-parallel` |
| Previously measured stages subtotal | `#6555a9` | `stage-bar-subtotal` |
| Unfilled track | `#899aad55` | `stage-bar` background |

Use a 7px high bar with 9px rounding. Parallel stripes repeat at 135 degrees,
4px per colour. Bar width is the stage's ratio of its own case's full elapsed
wall, visually capped at 100% while the numeric ratio remains uncapped.
Colour describes work type, not speed improvement or CPU/GPU ownership.
Every cell shows mean measured trial total, case-wall ratio, timing bar,
pooled time per completed unit and actual owner/accounting label. Default to
µs; follow the [numerical reporting standard](performance-accounting.md#numerical-reporting-standard).

Nested/inclusive timings retain the inline or blocking colour corresponding
to the captured activity, with an explicit non-additive label and enclosing
scope (or “not supplied”). Overlapping timers use stripes and an explicit
non-additive ratio. Purple is reserved for a subtotal of known disjoint
measured stages, computed from the existing partition without counting it
again. The measured total wall and residual/unattributed wall are labelled
aggregates, not attributed functional work; do not invent a work colour for
them. Unavailable values render as —, not a zero-length measured bar.

## Comparison series and layout

Before/after series charts and capture accents use `--before` and `--after`
respectively, not the timing palette. Label chart series and their independent
scale; do not imply matched speedups for historical or unassessed evidence.
Use teal only for positive measured findings and verified-result callouts,
not as a default stage fill.

Use navy navigation, blue content links, light or dark-slate surfaces,
consistent cards and borders, tabular numerals, visible text-backed legends,
collapsible related configuration panels, component links and expandable
source excerpts. Wide tables scroll within their container; the page itself
must fit mobile widths. Use the same timing-cell renderer in the overview,
case matrix and component cards.

### Native diagrams

Embed the original Archify delivery in its supported drawing mode
(`?embed=1`). Calculate the responsive frame height from the actual outer
SVG viewBox in the verified HTML, not from a fixed pixel height or an
invented canvas. Refine the height from the native drawing's rendered
container when same-origin access is available; respond to viewport changes
and reopening component disclosures. For opaque local file URLs, retain the
intrinsic width-to-height sizing. The wiki page should scroll normally,
without an independently scrolling or clipped diagram window.

Keep each unmodified standalone artifact linked as “Open full diagram” so
all native controls, guided views, animations, source links and exports are
available. The embedded drawing uses Archify's native embed presentation;
do not reproduce or rewrite its viewer, toolbar or semantic geometry.

## Acceptance

Generate a baseline, comparison and component pages and exercise both themes
at desktop and mobile widths. Verify reload and navigation retention, exact
computed timing and comparison colours, category labels, case-specific ratios,
non-additive subtotals and evidence links. Preserve Archify provenance and
report actual browser validation; inspect tall and wide native diagrams on
desktop/mobile and both local-file and served views. Synthetic examples
remain clearly labelled.
