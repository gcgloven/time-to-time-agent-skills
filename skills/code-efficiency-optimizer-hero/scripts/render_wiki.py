#!/usr/bin/env python3
"""Render source-bound baseline and comparison reviews as standalone HTML."""
import argparse
import html
import json
import math
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import archify_figures

KINDS = {
    "exclusive": "Exclusive wall",
    "nested": "Nested / inclusive",
    "overlap": "Overlapping work",
    "unmeasured": "Unmeasured",
}
EVIDENCE = {
    "measured": "Measured",
    "static": "Static only — no measured timings",
    "illustrative": "Illustrative — fictional timings",
}
CONTEXT = ("workload", "environment", "timer_boundary", "conditions")
CAPTURE_FIELDS = ("label", "source", "evidence_kind", *CONTEXT, "command")
BLOCK_FIELDS = (
    ("role", "Responsibility"), ("owner", "Owner"),
    ("inputs", "Inputs"), ("outputs", "Outputs"),
    ("frequency", "Execution frequency"), ("change_trigger", "Change trigger"),
    ("complexity", "Complexity and scaling"), ("necessity", "Why the work exists"),
    ("notes", "Review notes"),
)
DEFAULT_UNIT = "us"
SCALE = {
    "ns": (1e6, "ns"), "us": (1000, "µs"), "ms": (1, "ms"),
    "s": (0.001, "s"), "min": (1 / 60000, "min"), "h": (1 / 3600000, "h"),
}
CSS = """
:root {
    color-scheme: light;
    --paper: #f5f7fa;
    --surface: #ffffff;
    --ink: #172437;
    --muted: #58677c;
    --line: #dbe3ec;
    --nav: #101e30;
    --nav-text: #c7d4e4;
    --blue: #1764c0;
    --teal: #087f71;
    --soft: #eaf4f3;
    --code: #eef2f7;
    --before: #8898ad;
    --after: #1764c0;
    --shadow: 0 10px 35px #15233a07;
    font: 16px/1.55 system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
}
:root[data-theme="dark"] {
    color-scheme: dark;
    --paper: #101923;
    --surface: #162331;
    --ink: #e5edf7;
    --muted: #a9b9cc;
    --line: #304052;
    --nav: #0b131d;
    --nav-text: #c7d4e4;
    --blue: #7cb5ff;
    --teal: #6fd2bc;
    --soft: #153631;
    --code: #213244;
    --before: #8b9cb2;
    --after: #7cb5ff;
    --shadow: none;
}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink)}
main{max-width:1320px;margin:auto;padding:2.2rem 1.5rem 4rem;min-width:0}
h1,h2,h3,h4{line-height:1.22;overflow-wrap:anywhere}h1{font-size:clamp(1.8rem,4vw,2.8rem);margin:.4rem 0 1rem}
h2{font-size:1.36rem;margin:2.2rem 0 .7rem}h3{font-size:1.08rem;margin:.8rem 0}
p{margin:.65rem 0}a{color:var(--blue);text-underline-offset:.17em}
a:focus-visible,summary:focus-visible,button:focus-visible{outline:2px solid var(--blue);outline-offset:4px}
.wiki-nav{background:var(--nav);color:var(--nav-text)}
.nav-inner{max-width:1320px;margin:auto;padding:.75rem 1.5rem;display:flex;align-items:center;gap:.9rem;flex-wrap:wrap}
.nav-brand{font-size:.85rem;font-weight:730;color:#fff;letter-spacing:.025em;white-space:nowrap}
.nav-links{display:flex;align-items:center;gap:.55rem 1rem;flex:1;flex-wrap:wrap;min-width:0}
.nav-links a{color:var(--nav-text);font-size:.85rem;text-decoration:none}.nav-links a:hover{text-decoration:underline;color:white}
.theme-toggle{font:inherit;font-size:.83rem;white-space:nowrap;background:transparent;color:var(--nav-text);border:1px solid #899aad66;border-radius:6px;padding:.38rem .65rem;cursor:pointer}
.eyebrow{color:var(--blue);font-size:.8rem;text-transform:uppercase;letter-spacing:.09em;font-weight:700}
.muted,small{color:var(--muted)}.note{border-left:3px solid var(--blue);padding:.7rem 1rem;background:var(--surface);margin:1rem 0}
.note.success{border-color:var(--teal);background:var(--soft)}.verified{color:var(--teal);font-weight:650}.warning{border-color:#c78324}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:1rem;align-items:start}
.card,details.panel{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:1rem;box-shadow:var(--shadow);min-width:0}
.card h3{margin-top:0}.big{font-size:1.9rem;font-weight:730;font-variant-numeric:tabular-nums}
.card.series-before{border-top:4px solid var(--before)}.card.series-after{border-top:4px solid var(--after)}
.badge{display:inline-block;font-size:.76rem;font-weight:650;border:1px solid var(--line);border-radius:5px;padding:.12rem .4rem;color:var(--muted)}
.table-wrap{overflow-x:auto;max-width:100%;border:1px solid var(--line);border-radius:8px;background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:.91rem}th,td{text-align:left;padding:.65rem .8rem;border-bottom:1px solid var(--line);vertical-align:top}
thead{background:var(--code)}th{font-weight:650}td{font-variant-numeric:tabular-nums}tbody tr:last-child td{border-bottom:0}
td.num{white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}
dl{margin:.6rem 0}dt{font-size:.79rem;font-weight:680;color:var(--muted);margin-top:.65rem}dd{margin:.1rem 0;overflow-wrap:anywhere;white-space:pre-wrap}
.flow{padding:.1rem 0;list-style:none}.flow li{padding:.45rem 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
.arrow{color:var(--blue);padding:0 .3rem;font-weight:700}.tree-child{color:var(--muted);margin-right:.35rem}
details.panel{margin:.55rem 0}summary{font-weight:640;cursor:pointer}
pre{background:var(--code);border:1px solid var(--line);border-radius:5px;padding:.85rem;overflow-x:auto;font-size:.81rem;white-space:pre}
code{font-family:ui-monospace,monospace;overflow-wrap:anywhere}
ul{padding-left:1.3rem}li{margin:.35rem 0}
.stage-bar {
    display: block;
    width: 100%;
    height: 7px;
    border-radius: 9px;
    background: #899aad55;
    overflow: hidden;
}
.stage-bar i {
    display: block;
    height: 100%;
    background: #377bc8;
}
.stage-bar-wait i { background: #c78324; }
.stage-bar-parallel i {
    background: repeating-linear-gradient(135deg, #377bc8 0 4px, #76a6dc 4px 8px);
}
.stage-bar-subtotal i { background: #6555a9; }
.stage-cell{min-width:10.8rem}.stage-top{display:flex;justify-content:space-between;gap:.65rem;white-space:nowrap;font-variant-numeric:tabular-nums}
.stage-cell small,td>small{display:block;margin:.18rem 0}.stage-bar{margin:.35rem 0}
.timing-legend{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:.8rem 1rem;margin:.8rem 0;font-size:.87rem}
.legend-items{display:flex;flex-wrap:wrap;gap:.45rem 1rem;margin:.45rem 0}
.legend-item{display:inline-flex;align-items:center;gap:.4rem}.legend-item .stage-bar{width:32px;margin:0;flex:none}
.series-chart{margin:.85rem 0;padding:1rem;background:var(--surface);border:1px solid var(--line);border-radius:8px}
.series-rows{display:grid;grid-template-columns:max-content minmax(0,1fr) minmax(0,max-content);gap:.5rem .7rem;align-items:center;margin:.65rem 0}
.series-row{display:contents;font-variant-numeric:tabular-nums}.series-row strong{overflow-wrap:anywhere;text-align:right}
.series-bar{height:12px;background:#899aad55;border-radius:6px;overflow:hidden}.series-bar i{display:block;height:100%}
.series-bar.series-before i,.series-swatch.series-before{background:var(--before)}
.series-bar.series-after i,.series-swatch.series-after{background:var(--after)}
.series-swatch{display:inline-block;width:.75rem;height:.75rem;border-radius:3px;vertical-align:baseline;margin-right:.3rem}
.case-links{font-size:.88rem;margin:.75rem 0}.case-panel{margin:.8rem 0}
.diagram-slot{container-type:inline-size;min-width:0;margin:.7rem 0}
.diagram{display:block;width:100%;height:auto;aspect-ratio:var(--diagram-width)/var(--diagram-height);border:1px solid var(--line);border-radius:6px;background:var(--surface)}
@supports(width:1cqw){.diagram{height:calc(max(0px,100cqw - 16px) * var(--diagram-ratio) + 22px)}}
footer{border-top:1px solid var(--line);margin-top:2.5rem;padding-top:.9rem;color:var(--muted);font-size:.85rem}
@media(max-width:560px){main{padding:1.4rem .8rem 3rem}.nav-inner{padding:.7rem .8rem}.nav-links{order:3;flex-basis:100%}.theme-toggle{margin-left:auto}th,td{padding:.5rem}.card{padding:.8rem}.series-rows{gap:.4rem;font-size:.85rem;grid-template-columns:max-content minmax(2rem,1fr) minmax(0,max-content)}.stage-cell{min-width:10rem}}
"""

# Embedded identically in every offline page. Light is the initial default;
# localStorage persists same-origin visits, and file-URL navigation carries the
# selection explicitly because browser file storage need not be shared.
THEME_INIT = """
(() => {
    const root = document.documentElement;
    let stored = null;
    try { stored = localStorage.getItem('hero-wiki-theme'); } catch (_) {}
    const selected = new URL(location.href).searchParams.get('theme');
    root.dataset.theme = (location.protocol === 'file:' && ['light','dark'].includes(selected))
        ? selected : ['light','dark'].includes(stored) ? stored : 'light';
})();
"""
THEME_CONTROLS = """
(() => {
    const root = document.documentElement;
    const toggle = document.getElementById('theme-toggle');
    function apply(theme) {
        root.dataset.theme = theme;
        toggle.textContent = theme === 'dark' ? 'Light mode' : 'Dark mode';
        toggle.setAttribute('aria-pressed', String(theme === 'dark'));
        try { localStorage.setItem('hero-wiki-theme', theme); } catch (_) {}
        if (location.protocol === 'file:') {
            try {
                const current = new URL(location.href);
                current.searchParams.set('theme', theme);
                history.replaceState(null, '', current.href);
            } catch (_) {}
            for (const link of document.querySelectorAll('a[data-theme-nav]')) {
                const raw = link.dataset.themeHref || link.getAttribute('href');
                if (!raw || /^[a-z]+:/i.test(raw) || raw.startsWith('/') || raw.startsWith('#') || raw.includes('figures/')) continue;
                const target = new URL(raw, location.href);
                if (target.protocol !== 'file:' || !target.pathname.endsWith('.html')) continue;
                link.dataset.themeHref = raw;
                target.searchParams.set('theme', theme);
                link.href = target.href;
            }
        }
    }
    apply(root.dataset.theme);
    toggle.addEventListener('click', () => apply(root.dataset.theme === 'dark' ? 'light' : 'dark'));
    window.addEventListener('storage', event => {
        if (event.key === 'hero-wiki-theme' && ['light','dark'].includes(event.newValue)) apply(event.newValue);
    });
    window.addEventListener('pageshow', event => {
        if (event.persisted && location.protocol !== 'file:') {
            try {
                const stored = localStorage.getItem('hero-wiki-theme');
                if (['light','dark'].includes(stored)) apply(stored);
            } catch (_) {}
        }
    });
})();
"""

# The native embed viewer has no outer toolbar/card scroll area. Its archived
# SVG supplies the offline size; same-origin pages can refine the frame to the
# actual drawing after fonts, layout and disclosure changes.
DIAGRAM_CONTROLS = """
(() => {
    for (const frame of document.querySelectorAll('.diagram')) {
        let observer = null;
        let scheduled = false;
        function fit() {
            scheduled = false;
            if (!frame.clientWidth) return;
            try {
                const doc = frame.contentDocument;
                const container = doc && doc.querySelector('.diagram-container');
                if (!container) return; // file:// may be opaque; keep intrinsic CSS size
                const box = container.getBoundingClientRect();
                if (!box.width || !box.height) return;
                const style = frame.contentWindow.getComputedStyle(doc.body);
                const bottom = parseFloat(style.paddingBottom) || 0;
                const height = Math.ceil(box.bottom + bottom + 4);
                if (height > 0 && Math.abs(frame.getBoundingClientRect().height - height) > 1) {
                    frame.style.height = height + 'px';
                }
            } catch (_) { /* opaque or inaccessible frame: keep intrinsic size */ }
        }
        function schedule() {
            if (!scheduled) { scheduled = true; requestAnimationFrame(fit); }
        }
        function connect() {
            if (observer) observer.disconnect();
            frame.style.removeProperty('height');
            try {
                const doc = frame.contentDocument;
                const container = doc && doc.querySelector('.diagram-container');
                if (container && window.ResizeObserver) {
                    observer = new ResizeObserver(schedule);
                    observer.observe(container);
                }
                if (doc && doc.fonts) doc.fonts.ready.then(schedule);
            } catch (_) {}
            schedule();
        }
        frame.addEventListener('load', connect);
        if (window.ResizeObserver) {
            // Observe width changes only, not the frame's own height.
            let lastWidth = -1;
            const widthObserver = new ResizeObserver(entries => {
                const width = entries[0].contentRect.width;
                if (width !== lastWidth) {
                    lastWidth = width;
                    frame.style.removeProperty('height');
                    schedule();
                }
            });
            widthObserver.observe(frame.parentElement);
        }
        for (let details = frame.closest('details'); details; details = details.parentElement.closest('details')) {
            details.addEventListener('toggle', schedule);
        }
        connect();
    }
})();
"""


def numeric(value, name, *, positive=False):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or value < 0 or (positive and value == 0)):
        raise ValueError(f"{name} must be a finite {'positive' if positive else 'nonnegative'} number")
    return value


def blocks_by_id(capture):
    return {block["id"]: block for block in capture["blocks"]}


def validate_capture(capture, name):
    for key in CAPTURE_FIELDS:
        if not isinstance(capture[key], str) or not capture[key].strip():
            raise ValueError(f"{name}.{key} must describe the capture")
    if capture["evidence_kind"] not in EVIDENCE:
        raise ValueError(f"{name}: unknown evidence kind")
    blocks = blocks_by_id(capture)
    if not blocks or len(blocks) != len(capture["blocks"]):
        raise ValueError(f"{name}: block ids must be unique and nonempty")
    matrix_keys = set()
    for key, block in blocks.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", key):
            raise ValueError(f"{name}: unsupported block id {key!r}")
        if not block["label"] or block["kind"] not in KINDS:
            raise ValueError(f"{name}.{key}: label and timing kind are required")
        align = block.get("matrix_key", key)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", align) or align in matrix_keys:
            raise ValueError(f"{name}.{key}: matrix_key must be unique in a capture")
        matrix_keys.add(align)
        if block.get("activity", "inline") not in ("inline", "wait"):
            raise ValueError(f"{name}.{key}: activity must be inline or wait")
        if block.get("parent") and block["kind"] == "exclusive":
            raise ValueError(f"{name}.{key}: nested work cannot be additive exclusive wall")
        seen = {key}
        parent = block.get("parent")
        while parent:
            if parent in seen or parent not in blocks:
                raise ValueError(f"{name}.{key}: invalid component hierarchy")
            seen.add(parent)
            parent = blocks[parent].get("parent")
        if "budget_ms_per_unit" in block:
            numeric(block["budget_ms_per_unit"], f"{name}.{key}.budget")
    for edge in capture.get("flow", []):
        if edge["from"] not in blocks or edge["to"] not in blocks:
            raise ValueError(f"{name}: flow references an unknown block")
    runs = capture["runs"]
    if bool(runs) == (capture["evidence_kind"] == "static"):
        raise ValueError(f"{name}: static reviews have no runs; timed reviews need runs")
    for index, run in enumerate(runs, 1):
        wall = numeric(run["wall_ms"], f"{name}.run {index}.wall_ms", positive=True)
        numeric(run["units"], f"{name}.run {index}.units", positive=True)
        exclusive_times = []
        for key, value in run.get("stages_ms", {}).items():
            if key not in blocks or blocks[key]["kind"] == "unmeasured":
                raise ValueError(f"{name}.run {index}: unexpected timed block {key}")
            numeric(value, f"{name}.run {index}.{key}")
            if blocks[key]["kind"] == "exclusive":
                exclusive_times.append(value)
        exclusive = math.fsum(exclusive_times)
        if exclusive - wall > 4 * max(math.ulp(exclusive), math.ulp(wall)):
            raise ValueError(f"{name}.run {index}: disjoint block times exceed elapsed wall")
    metric_ids = set()
    for metric in capture.get("metrics", []):
        key = metric["id"]
        if key in metric_ids:
            raise ValueError(f"{name}: duplicate metric {key}")
        metric_ids.add(key)
        if metric.get("value") is not None:
            # Some useful metrics (e.g. signed bias) can be negative.
            value = metric["value"]
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{name}.{key}: metric must be finite")
        for field in ("label", "unit", "definition"):
            if not isinstance(metric[field], str) or not metric[field].strip():
                raise ValueError(f"{name}.{key}: metric {field} is required")


def validate_pair(review):
    for key in ("title", "work_unit", "goal", "contract"):
        if not isinstance(review[key], str) or not review[key].strip():
            raise ValueError(f"{key} must be nonempty text")
    if review.get("display_unit", DEFAULT_UNIT) not in SCALE:
        raise ValueError("display_unit must be ns, us, ms, s, min or h")
    if "target_ms_per_unit" in review:
        numeric(review["target_ms_per_unit"], "target_ms_per_unit", positive=True)
    validate_capture(review["baseline"], "baseline")
    if "treatment" in review:
        validate_capture(review["treatment"], "treatment")
        comparison = review["comparison"]
        if comparison["status"] not in ("matched", "historical", "unassessed"):
            raise ValueError("unknown comparison status")
        if not isinstance(comparison["reason"], str) or not comparison["reason"].strip():
            raise ValueError("comparison requires an evidence-based reason")
        if comparison["status"] == "matched":
            a, b = review["baseline"], review["treatment"]
            for field in (*CONTEXT, "evidence_kind"):
                if a[field] != b[field]:
                    raise ValueError(f"matched captures differ in {field}; use historical or unassessed")
    elif "comparison" in review:
        raise ValueError("comparison requires a treatment capture")


def case_views(review):
    """Primary review plus other workload/configuration pairs in the same matrix."""
    primary = review.get("primary_case", {})
    meta = {"id": primary.get("id", "primary"), "label": primary.get("label", "Primary case"),
            "group": primary.get("group", "Functional cases")}
    views = [(meta, review, "")]
    for case in review.get("cases", []):
        info = {"id": case["id"], "label": case["label"],
                "group": case.get("group", "Functional cases")}
        child = {
            "title": f'{review["title"]} · {info["label"]}', "work_unit": review["work_unit"],
            "display_unit": review.get("display_unit", DEFAULT_UNIT),
            "goal": case.get("goal", review["goal"]), "contract": case.get("contract", review["contract"]),
            "primary_case": info, "baseline": case["baseline"],
            "parent_matrix_href": "../../index.html#case-matrix",
            "figure_policy": review.get("figure_policy", "required"),
        }
        for key in ("treatment", "comparison", "next_steps"):
            if key in case:
                child[key] = case[key]
        if "target_ms_per_unit" in case:
            child["target_ms_per_unit"] = case["target_ms_per_unit"]
        views.append((info, child, f'cases/{info["id"]}/'))
    return views


def validate(review):
    ids = set()
    for meta, pair, _ in case_views(review):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", meta["id"]) or meta["id"] in ids:
            raise ValueError("case ids must be unique lowercase identifiers")
        ids.add(meta["id"])
        for field in ("label", "group"):
            if not isinstance(meta[field], str) or not meta[field].strip():
                raise ValueError(f"case {field} must be nonempty text")
        validate_pair(pair)
        archify_figures.jobs(pair)


def pool(capture):
    """Use actual completed-work counts, not an average of per-run rates."""
    runs = capture["runs"]
    if not runs:
        return None
    wall = math.fsum(run["wall_ms"] for run in runs)
    units = math.fsum(run["units"] for run in runs)
    stage = {
        key: math.fsum(run["stages_ms"][key] for run in runs) / units
        for key in blocks_by_id(capture)
        if all(key in run.get("stages_ms", {}) for run in runs)
    }
    exclusive = math.fsum(stage[key] for key, block in blocks_by_id(capture).items()
                          if block["kind"] == "exclusive" and key in stage)
    elapsed = wall / units
    # Remove arithmetic roundoff, without rounding actual nonzero intervals to zero.
    if abs(elapsed - exclusive) <= 4 * max(math.ulp(elapsed), math.ulp(exclusive)):
        exclusive = elapsed
    per_run = [run["wall_ms"] / run["units"] for run in runs]
    return {
        "wall": elapsed, "rate": 1000 * units / wall, "units": units,
        "mean_trial_wall": wall / len(runs), "repetitions": len(runs),
        "range": (min(per_run), max(per_run)), "stage": stage,
        # Conservatively leave not-fully-measured stages in the unattributed remainder.
        "exclusive": exclusive, "residual": max(0, elapsed - exclusive),
    }


def esc(value):
    return html.escape(str(value), quote=True)


def fmt(value, digits=2):
    if value is None:
        return "—"
    if value and abs(value) < 10 ** -digits:
        return f"{value:.6g}"
    return f"{value:,.{digits}f}"


def time_value(review, value, *, suffix=False, digits=None):
    factor, label = SCALE[review.get("display_unit", DEFAULT_UNIT)]
    precision = (3 if label in ("ms", "s", "min", "h") else 2) if digits is None else digits
    number = fmt(None if value is None else value * factor, digits=precision)
    return number + (f" {label}" if suffix and value is not None else "")


def stage_value(result, key):
    return result["stage"].get(key) if result else None


def can_compare(review):
    return ("treatment" in review and review["comparison"]["status"] == "matched"
            and review["baseline"]["evidence_kind"] != "static")


def block_comparable(review, a, b):
    return (can_compare(review) and a is not None and b is not None
            and (a["kind"], a.get("parent")) == (b["kind"], b.get("parent")))


def difference(a, b, formatter=fmt, *, allowed=True):
    if not allowed or a is None or b is None:
        return "—", "—"
    change = b - a
    absolute = ("+" if change > 0 else "") + formatter(change)
    percent = (("+" if change > 0 else "") + fmt(100 * change / a) + "%") if a > 0 else "—"
    return absolute, percent


def safe_href(value, prefix=""):
    """Render links as links, never load them or permit active URL schemes."""
    if not value or any(ord(c) < 32 for c in value):
        return None
    parts = urlsplit(value)
    if parts.scheme in ("http", "https") and parts.netloc:
        return value
    if parts.scheme or parts.netloc or value.startswith(("/", "\\")):
        return None
    if value.startswith("#") and prefix:
        return prefix + "index.html" + value
    return prefix + value


def link(label, href=None, prefix="", *, themed=False):
    target = safe_href(href, prefix)
    if not target:
        return esc(label)
    parts = urlsplit(target)
    marker = ' data-theme-nav="true"' if themed and not parts.scheme and parts.path.endswith(".html") else ""
    return f'<a href="{esc(target)}"{marker}>{esc(label)}</a>'


def table(headers, rows):
    head = "".join(f"<th scope=\"col\">{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def fields(items):
    return "<dl>" + "".join(
        f"<dt>{esc(key)}</dt><dd>{esc(value if value is not None and value != '' else 'Not supplied')}</dd>"
        for key, value in items
    ) + "</dl>"


def listing(items):
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>" if items else ""


def links(items, prefix=""):
    return "<ul>" + "".join(f"<li>{link(item['label'], item['href'], prefix)}</li>"
                            for item in items) + "</ul>" if items else ""


def document(title, body, prefix="", has_matrix=False):
    items = [("Overview", "index.html")]
    if has_matrix:
        items.append(("Case matrix", "index.html#case-matrix"))
    items += [("Architecture", "index.html#architecture"), ("Functional blocks", "index.html#blocks"),
              ("Trials", "index.html#trials"), ("Verification", "index.html#verification"),
              ("Evidence (JSON)", "review.json")]
    nav = "".join(link(label, href, prefix, themed=True) for label, href in items)
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title><script id="wiki-theme-init">{THEME_INIT}</script><style>{CSS}</style></head><body>'
            '<nav class="wiki-nav" aria-label="Review navigation"><div class="nav-inner">'
            f'<span class="nav-brand">Performance Wiki</span><div class="nav-links">{nav}</div>'
            '<button id="theme-toggle" class="theme-toggle" type="button" aria-pressed="false">Dark mode</button>'
            '</div></nav><main>'
            f'{body}'
            '<footer>Functional performance review · Offline evidence edition. '
            'Displayed claims depend on the supplied capture and its verification.</footer></main>'
            f'<script id="wiki-theme-controls">{THEME_CONTROLS}</script>'
            f'<script id="wiki-diagram-controls">{DIAGRAM_CONTROLS}</script></body></html>\n')


def timing_bar(ratio, kind="inline", *, legend=False):
    """Functional category colours never encode the before/after series."""
    suffix = {"inline": "", "wait": " stage-bar-wait", "parallel": " stage-bar-parallel",
              "subtotal": " stage-bar-subtotal"}[kind]
    accessibility = 'aria-hidden="true"' if legend else f'role="img" aria-label="{fmt(ratio, digits=1)}% of case elapsed wall"'
    return (f'<span class="stage-bar{suffix}" {accessibility}>'
            f'<i style="width:{min(100, max(0, ratio)):.6f}%"></i></span>')


def capture_card(review, capture, result, side):
    unit = review["work_unit"]
    content = f'<h3>{esc(capture["label"])}</h3><span class="badge">{EVIDENCE[capture["evidence_kind"]]}</span>'
    if result is None:
        return f'<article class="card series-{side}">{content}<p>No measured performance available.</p></article>'
    wall = result["wall"]
    share = 100 * result["exclusive"] / wall
    content += (
        f'<p class="big">{time_value(review, wall, suffix=True)}<small> / {esc(unit)}</small></p>'
        f'<p>Throughput: {fmt(result["rate"])} completed units/s · {len(capture["runs"])} timed runs</p>'
        f'<p class="muted">Per-run wall/unit range: {time_value(review, result["range"][0])}–'
        f'{time_value(review, result["range"][1], suffix=True)}</p>'
        + timing_bar(share, "subtotal") +
        f'<p>Disjoint wall accounted: {time_value(review, result["exclusive"], suffix=True)}'
        f' ({fmt(share)}%); unattributed or uncaptured: {time_value(review, result["residual"], suffix=True)} / {esc(unit)}</p>'
    )
    if "target_ms_per_unit" in review:
        target = review["target_ms_per_unit"]
        gap = wall - target
        content += (f'<p>Working target: {time_value(review, target, suffix=True)} / {esc(unit)}; '
                    f'{time_value(review, abs(gap), suffix=True)} {"above" if gap > 0 else "below or at"} target.</p>')
    return f'<article class="card series-{side}">{content}</article>'


def context_card(capture):
    return (
        f'<article class="card"><h3>{esc(capture["label"])}</h3>'
        + fields((("Source / snapshot", capture["source"]),
                  ("Pinned figure revision", capture.get("source_revision", "Illustrative only")),
                  ("Workload", capture["workload"]),
                  ("Environment", capture["environment"]), ("Timing boundary", capture["timer_boundary"]),
                  ("Conditions", capture["conditions"]), ("Command", capture["command"])))
        + links(capture.get("evidence_links")) + "</article>"
    )


class DiagramGeometry(HTMLParser):
    """Read the outer Archify drawing, not toolbar icons or inline script strings."""
    def __init__(self):
        super().__init__()
        self.container_depth = 0
        self.svg_seen = False
        self.size = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if self.container_depth:
                self.container_depth += 1
            elif "diagram-container" in (attrs.get("class") or "").split():
                self.container_depth = 1
        if self.container_depth and not self.svg_seen and tag == "svg":
            self.svg_seen = True
            try:
                values = [float(v) for v in re.split(r"[\s,]+", attrs.get("viewbox", "").strip())]
                if (len(values) == 4 and all(math.isfinite(v) for v in values)
                        and values[2] > 0 and values[3] > 0 and math.isfinite(values[3] / values[2])):
                    self.size = (values[2], values[3])
            except ValueError:
                pass

    def handle_endtag(self, tag):
        if tag == "div" and self.container_depth:
            self.container_depth -= 1


def figure_geometry(artifacts):
    sizes = {}
    for name, content in artifacts.items():
        if not name.endswith(".html"):
            continue
        parser = DiagramGeometry()
        parser.feed(content.decode("utf-8"))
        parser.close()
        if parser.size is None:
            raise ValueError(f"Archify drawing has no valid outer SVG viewBox: {name}")
        sizes[name] = parser.size
    return sizes


def figure_panel(capture, side, prefix="", *, compact=False, sizes=None):
    if "archify" not in capture:
        return '<p class="muted">Illustrative-only example: no source-backed Archify figures.</p>'
    result = ""
    for kind in archify_figures.KINDS:
        label = archify_figures.LABELS[kind]
        path = f"figures/{side}/{kind}.html"
        href = prefix + path
        if not sizes or path not in sizes:
            raise ValueError(f"Missing verified Archify drawing geometry: {path}")
        width, height = sizes[path]
        title = f'{capture["label"]} — {label}'
        frame = (f'<div class="diagram-slot"><iframe class="diagram" loading="lazy" title="{esc(title)}" '
                 f'src="{esc(href)}?embed=1" style="--diagram-width:{width:.8g};'
                 f'--diagram-height:{height:.8g};--diagram-ratio:{height/width:.10g}"></iframe></div>')
        if compact:
            result += (f'<details class="panel"><summary>{esc(label)}</summary>'
                       f'<p>{link("Open full diagram", href)}</p>{frame}</details>')
        else:
            result += f'<h4>{esc(label)}</h4><p>{link("Open full diagram", href)}</p>{frame}'
    return result


def architecture(capture, side, sizes=None):
    blocks = blocks_by_id(capture)
    edges = []
    for edge in capture.get("flow", []):
        source, target = edge["from"], edge["to"]
        start = link(blocks[source]["label"], f"components/{source}.html", themed=True)
        end = link(blocks[target]["label"], f"components/{target}.html", themed=True)
        edges.append(f'<li>{start}<span class="arrow">→</span>{end}'
                     f' <span class="muted">{esc(edge.get("label", ""))}</span></li>')
    flow = "".join(edges)
    return (
        f'<article class="card"><h3>{esc(capture["label"])}</h3>'
        + (f'<ul class="flow">{flow}</ul>' if flow else "<p>Execution relationships not supplied. See functional blocks.</p>")
        + figure_panel(capture, side, sizes=sizes) + links(capture.get("diagrams")) + "</article>"
    )


def ordered_ids(capture):
    """Keep the owner's grouping and declared order in the component tree."""
    def walk(parent=None):
        for block in capture["blocks"]:
            if (block.get("parent") or None) == parent:
                yield block["id"]
                yield from walk(block["id"])
    return list(walk())


def budget_text(review, a, b=None):
    before = a.get("budget_ms_per_unit") if a else None
    after = b.get("budget_ms_per_unit") if b else None
    if b and after is not None and before is not None and before != after:
        return f'{time_value(review, before)} → {time_value(review, after)}'
    return time_value(review, after if after is not None else before)


def stage_numbers(review, value, result, timing, bar_kind="inline"):
    """A case cell: mean trial total, full-case wall ratio, pooled per-unit cost."""
    if value is None or result is None:
        return f'<div class="stage-cell">—<small>Timing unavailable</small><small>{esc(timing)}</small></div>'
    unit = review.get("display_unit", DEFAULT_UNIT)
    mean_total = value * result["units"] / result["repetitions"]
    ratio = 100 * value / result["wall"]
    amount = time_value(review, mean_total, suffix=True, digits=0 if unit in ("us", "ns") else 3)
    per_unit = time_value(review, value, suffix=True, digits=1 if unit in ("us", "ns") else 3)
    return (
        f'<div class="stage-cell"><div class="stage-top"><strong>{amount}</strong>'
        f'<span>{fmt(ratio, digits=1)}%</span></div>'
        + (timing_bar(ratio, bar_kind) if bar_kind is not None else "")
        + f'<small>{per_unit}/{esc(review["work_unit"])}</small><small>{esc(timing)}</small></div>'
    )


def stage_cell(review, capture, result, block, detail_href=None):
    if block is None:
        return '<div class="stage-cell">—<small>No corresponding block</small></div>'
    kind = block["kind"]
    waiting = block.get("activity") == "wait"
    bar_kind = "parallel" if kind == "overlap" else "wait" if waiting else "inline"
    if kind == "exclusive":
        timing = "Explicit blocking · exclusive wall" if waiting else "Inline computation · exclusive wall"
    elif kind == "nested":
        parent = blocks_by_id(capture).get(block.get("parent"))
        timing = ("Explicit blocking" if waiting else "Inline computation") + " · nested / inclusive · non-additive"
        timing += " · inside " + parent["label"] if parent else " · enclosing scope not supplied"
    elif kind == "overlap":
        timing = "Concurrent / overlapping work · non-additive wall ratio"
        if waiting:
            timing += " · concurrent wait"
        if block.get("parent"):
            timing += " · inside " + blocks_by_id(capture)[block["parent"]]["label"]
    else:
        timing = KINDS[kind]
    timing = (block.get("timing_owner") or "Timing owner not supplied") + " · " + timing
    body = stage_numbers(review, stage_value(result, block["id"]), result, timing, bar_kind)
    if detail_href:
        if "budget_ms_per_unit" in block:
            budget = time_value(review, block["budget_ms_per_unit"], suffix=True)
            body += f'<small>Budget: {budget}/{esc(review["work_unit"])}</small>'
        body += "<small>" + link("Component details", detail_href, themed=True) + "</small>"
    return body


def elapsed_cell(review, result, key):
    if key == "exclusive":
        return stage_numbers(review, result[key] if result else None, result,
                             "Subtotal of known disjoint stages · non-additive", "subtotal")
    label = ("Total elapsed wall · case denominator" if key == "wall" else
             "Unattributed / uncaptured wall · timing category unknown")
    return stage_numbers(review, result[key] if result else None, result, label, None)


def matrix_legend():
    items = (("inline", "Solid blue · inline computation"), ("wait", "Orange · blocking / synchronization / waiting"),
             ("parallel", "Striped blue · overlapping worker / device execution"),
             ("subtotal", "Purple · subtotal of previously measured stages (non-additive)"))
    swatches = "".join(
        f'<span class="legend-item">{timing_bar(100, kind, legend=True)}<span>{esc(label)}</span></span>'
        for kind, label in items)
    swatches += '<span class="legend-item"><span class="stage-bar" aria-hidden="true"></span>Grey · unfilled track</span>'
    return ('<div class="timing-legend"><strong>Functional timing legend</strong>'
            '<p>Each cell shows <strong>mean timed-run total</strong>, '
            '<strong>% of its full case elapsed wall</strong>, and pooled time per completed unit. '
            'Bar length is case-wall share; colour identifies work type, not implementation, hardware or quality.</p>'
            f'<div class="legend-items">{swatches}</div>'
            '<p class="muted">Nested/inclusive timings, overlapping ratios and subtotals are non-additive. '
            'Overlap may exceed 100%; bars are capped. Total and unattributed wall are labelled aggregates, not work categories. '
            '— means unavailable or not comparable. Negative time deltas mean lower measured time; budgets are goals.</p></div>')


def block_table(review, summaries):
    base = review["baseline"]
    after = review.get("treatment")
    aa, bb = blocks_by_id(base), blocks_by_id(after) if after else {}
    ids = ordered_ids(base) + ([i for i in ordered_ids(after) if i not in aa] if after else [])
    rows = []
    unit = SCALE[review.get("display_unit", DEFAULT_UNIT)][1]
    for key in ids:
        a, b = aa.get(key), bb.get(key)
        block = b or a
        label = link(block["label"], f"components/{key}.html", themed=True)
        if block.get("parent"):
            parent = (bb if b else aa)[block["parent"]]
            label = f'<span class="tree-child">↳ {esc(parent["label"])} /</span> ' + label
        x = stage_value(summaries[0], key) if a else None
        left = stage_cell(review, base, summaries[0], a)
        if after:
            y = stage_value(summaries[1], key) if b else None
            delta, pct = difference(x, y, lambda v: time_value(review, v), allowed=block_comparable(review, a, b))
            rows.append([label, left, stage_cell(review, after, summaries[1], b),
                         delta, pct, budget_text(review, a, b)])
        else:
            rows.append([label, left, budget_text(review, a), esc(a.get("frequency", "Not supplied"))])
    for key, label in (("exclusive", "Known disjoint wall subtotal"), ("residual", "Unattributed / uncaptured wall"), ("wall", "Total elapsed wall")):
        left = elapsed_cell(review, summaries[0], key)
        if after:
            x = summaries[0][key] if summaries[0] else None
            y = summaries[1][key] if summaries[1] else None
            delta, pct = difference(x, y, lambda v: time_value(review, v),
                                    allowed=can_compare(review) and key == "wall")
            budget = time_value(review, review.get("target_ms_per_unit")) if key == "wall" else "—"
            rows.append([f"<strong>{label}</strong>", left, elapsed_cell(review, summaries[1], key),
                         delta, pct, budget])
        else:
            budget = time_value(review, review.get("target_ms_per_unit")) if key == "wall" else "—"
            rows.append([f"<strong>{label}</strong>", left, budget, "—"])
    if after:
        headers = ["Functional block", f"Before ({unit}/unit)", f"After ({unit}/unit)",
                   f"Δ ({unit}/unit)", "Δ %", f"Working budget ({unit}/unit)"]
    else:
        headers = ["Functional block", f"Cost ({unit}/unit)",
                   f"Working budget ({unit}/unit)", "Frequency"]
    return (matrix_legend() + '<details class="panel functional-panel" open>'
            '<summary>Functional timings and budgets</summary>'
            + table(headers, rows) + '</details>')


def aligned_blocks(capture):
    blocks = blocks_by_id(capture)
    return {blocks[key].get("matrix_key", key): blocks[key] for key in ordered_ids(capture)}


def case_matrix(views):
    """Group multiple cases; compare within a pair, not causally across workloads."""
    groups = {}
    for meta, review, prefix, summaries in views:
        groups.setdefault(meta["group"], []).append((meta, review, prefix, summaries))
    sections = []
    for index, (group, cases) in enumerate(groups.items()):
        columns, labels, navigation = [], {}, []
        for meta, review, prefix, summaries in cases:
            navigation.append(link(meta["label"], prefix + "index.html", themed=True))
            captures = [review["baseline"]] + ([review["treatment"]] if "treatment" in review else [])
            reference_blocks = aligned_blocks(review["baseline"])
            for revision, (capture, result) in enumerate(zip(captures, summaries)):
                aligned = aligned_blocks(capture)
                for key, block in aligned.items():
                    labels.setdefault(key, block.get("matrix_label", block["label"]))
                edition = ("Before" if revision == 0 else "After") if len(captures) == 2 else "Current"
                columns.append((f'{meta["label"]} · {edition} · {EVIDENCE[capture["evidence_kind"]]}',
                                review, prefix, capture, result, aligned, revision,
                                reference_blocks, summaries[0]))
        rows = []
        for key, label in labels.items():
            cells = [esc(label)]
            for _, review, prefix, capture, result, aligned, revision, reference, base_result in columns:
                block = aligned.get(key)
                href = prefix + f'components/{block["id"]}.html' if block else None
                cell = stage_cell(review, capture, result, block, href)
                if revision and block:
                    before = reference.get(key)
                    # Only a stable within-case block id and matching timing class permit an update delta.
                    if before and before["id"] == block["id"] and block_comparable(review, before, block):
                        x = stage_value(base_result, before["id"])
                        y = stage_value(result, block["id"])
                        delta, pct = difference(x, y, lambda v: time_value(review, v, suffix=True))
                        if delta != "—":
                            cell += f'<small>vs before: {delta}/{esc(review["work_unit"])} ({pct})</small>'
                cells.append(cell)
            rows.append(cells)
        for key, label in (("exclusive", "Known disjoint wall subtotal"), ("residual", "Unattributed / uncaptured wall"), ("wall", "Total elapsed wall")):
            cells = [f"<strong>{label}</strong>"]
            for _, review, _, _, result, _, revision, _, base_result in columns:
                cell = elapsed_cell(review, result, key)
                if key == "wall" and revision and base_result and result and can_compare(review):
                    delta, pct = difference(base_result["wall"], result["wall"],
                                            lambda v: time_value(review, v, suffix=True))
                    cell += f'<small>vs before: {delta}/{esc(review["work_unit"])} ({pct})</small>'
                cells.append(cell)
            rows.append(cells)
        rows.append(["<strong>Pooled throughput (units/s)</strong>"] + [
            fmt(result["rate"] if result else None) for _, _, _, _, result, *_ in columns
        ])
        sections.append(
            f'<details class="panel case-panel"{" open" if index == 0 else ""}>'
            f'<summary>{esc(group)}</summary><p class="case-links">Case reviews: '
            + " · ".join(navigation) + "</p>"
            + table(["Functional responsibility"] + [column[0] for column in columns], rows)
            + "</details>"
        )
    return '<h2 id="case-matrix">Side-by-side functional case matrix</h2>' + matrix_legend() + "".join(sections)


def trial_table(review, capture):
    if not capture["runs"]:
        return "<p>No normal timed runs supplied.</p>"
    label = SCALE[review.get("display_unit", DEFAULT_UNIT)][1]
    rows = [
        [str(i), time_value(review, r["wall_ms"]), fmt(r["units"]),
         time_value(review, r["wall_ms"] / r["units"]), fmt(1000 * r["units"] / r["wall_ms"])]
        for i, r in enumerate(capture["runs"], 1)
    ]
    return table(["Run", f"Wall ({label})", "Completed units", f"{label}/unit", "Units/s"], rows)


def metrics_table(review):
    a = {m["id"]: m for m in review["baseline"].get("metrics", [])}
    b = {m["id"]: m for m in review.get("treatment", {}).get("metrics", [])}
    if not a and not b:
        return ""
    rows = []
    for key in dict.fromkeys((*a, *b)):
        left, right = a.get(key), b.get(key)
        m = right or left
        x = left.get("value") if left else None
        y = right.get("value") if right else None
        lx = f'{fmt(x)} {esc(left["unit"])}' if x is not None else "—"
        if "treatment" in review:
            ry = f'{fmt(y)} {esc(right["unit"])}' if y is not None else "—"
            compatible = (can_compare(review) and left and right
                          and left["unit"] == right["unit"] and left["definition"] == right["definition"])
            delta, pct = difference(x, y, allowed=bool(compatible))
            rows.append([esc(m["label"]), lx, ry, delta, pct,
                         esc(m["definition"]) if not left or not right or left["definition"] == right["definition"]
                         else esc(left["definition"]) + "<br>→ " + esc(right["definition"])])
        else:
            rows.append([esc(m["label"]), lx, esc(m["definition"])])
    headers = ["Metric", "Before", "After", "Δ", "Δ %", "Definition"] if "treatment" in review else [
        "Metric", "Value", "Definition"]
    return "<h2>Additional quantities and metrics</h2>" + table(headers, rows)


def checks_card(capture):
    content = f'<article class="card"><h3>{esc(capture["label"])}</h3>'
    checks = capture.get("checks", [])
    def result_label(value):
        text = esc(value)
        return f'<span class="verified">{text}</span>' if str(value).strip().lower() in ("pass", "passed", "verified") else text
    content += table(["Check", "Result", "Evidence"],
                     [[esc(c["label"]), result_label(c["result"]), esc(c["evidence"])] for c in checks]
                     ) if checks else "<p>No behavior checks supplied.</p>"
    return content + "<h3>Limitations</h3>" + (listing(capture.get("limitations")) or "<p>None supplied.</p>") + "</article>"


def comparison_note(review, summaries):
    if "treatment" not in review:
        return ""
    a, b = summaries
    comparison = review["comparison"]
    label = {"matched": "Matched conditions", "historical": "Historical / different conditions",
             "unassessed": "Comparability unassessed"}[comparison["status"]]
    verified_gain = (can_compare(review) and a and b and b["wall"] < a["wall"]
                     and review["baseline"]["evidence_kind"] == "measured")
    content = f'<div class="note{" success" if verified_gain else ""}"><strong>{label}.</strong> {esc(comparison["reason"])}'
    if can_compare(review) and a and b:
        delta, pct = difference(a["wall"], b["wall"], lambda v: time_value(review, v, suffix=True))
        content += f'<p>Wall change per unit: {delta} ({pct}); pooled throughput ratio: {fmt(b["rate"]/a["rate"])}×.</p>'
    else:
        content += "<p>Comparable deltas and speedup are withheld.</p>"
    if comparison.get("baseline_href"):
        content += "<p>" + link("Open the preserved baseline edition", comparison["baseline_href"], themed=True) + "</p>"
    return content + "</div>"


def series_comparison(review, before, after, *, allowed, label):
    """Comparison series use their own palette and scale, not case-wall shares."""
    if not allowed or before is None or after is None:
        return ""
    max_value = max(before, after)
    body = f'<div class="series-chart"><strong>{esc(label)}</strong><div class="series-rows">'
    for side, name, value in (("before", "Before", before), ("after", "Latest / after", after)):
        width = 100 * value / max_value if max_value else 0
        body += (f'<div class="series-row"><span><i class="series-swatch series-{side}" aria-hidden="true"></i>{name}</span>'
                 f'<span class="series-bar series-{side}" aria-hidden="true"><i style="width:{width:.6f}%"></i></span>'
                 f'<strong>{time_value(review, value, suffix=True)}/{esc(review["work_unit"])}</strong></div>')
    return body + '</div><small>Series bars scale to the larger observed value; their colours identify before/after, not timing categories.</small></div>'


def summary_comparison(review, summaries):
    if len(summaries) != 2:
        return ""
    a, b = summaries
    def accounted_ids(capture, result):
        return {key for key, block in blocks_by_id(capture).items()
                if block["kind"] == "exclusive" and result and key in result["stage"]}
    same_partition = (
        accounted_ids(review["baseline"], a) == accounted_ids(review["treatment"], b)
    )
    rows = []
    for key, label, formatter in (
        ("wall", "Amortized elapsed wall per completed unit", lambda v: time_value(review, v, suffix=True)),
        ("rate", "Pooled throughput (units/s)", fmt),
        ("exclusive", "Known disjoint wall per unit", lambda v: time_value(review, v, suffix=True)),
        ("residual", "Unattributed / uncaptured wall per unit", lambda v: time_value(review, v, suffix=True)),
    ):
        x, y = a[key] if a else None, b[key] if b else None
        compatible = can_compare(review) and (key in ("wall", "rate") or same_partition)
        delta, pct = difference(x, y, formatter, allowed=compatible)
        rows.append([label, formatter(x), formatter(y), delta, pct])
    return ('<h2 id="comparison">Side-by-side benchmark</h2>'
            + series_comparison(review, a["wall"] if a else None, b["wall"] if b else None,
                                allowed=can_compare(review), label="Observed elapsed wall per completed unit")
            + table(["Metric", "Before", "After", "Δ", "Δ %"], rows))


def overview(review, summaries, views=None, sizes=None):
    captures = [review["baseline"]] + ([review["treatment"]] if "treatment" in review else [])
    edition = "Before / after comparison" if len(captures) == 2 else "Baseline code review"
    body = (f'<p class="eyebrow">{edition}</p><h1>{esc(review["title"])}</h1>'
            f'<p>{esc(review["goal"])}</p><div class="note"><strong>Behavior contract:</strong> {esc(review["contract"])}</div>')
    if review.get("parent_matrix_href"):
        body += '<p>' + link("Return to all case comparisons", review["parent_matrix_href"], themed=True) + "</p>"
    body += '<div class="grid">' + "".join(capture_card(review, c, s, side)
                                          for c, s, side in zip(captures, summaries, ("before", "after"))) + "</div>"
    body += comparison_note(review, summaries)
    body += summary_comparison(review, summaries)
    if views and len(views) > 1:
        body += case_matrix(views)
        body += '<p class="muted">The sections below detail the primary case. Other case reviews are linked in the matrix.</p>'
    if "target_ms_per_unit" in review and not any(summaries):
        body += f'<p>Working target: {time_value(review, review["target_ms_per_unit"], suffix=True)} / {esc(review["work_unit"])} (not measured).</p>'
    body += '<h2 id="conditions">Capture identity and conditions</h2><div class="grid">' + "".join(map(context_card, captures)) + "</div>"
    body += '<h2 id="architecture">Source-traced architecture and execution</h2><div class="grid">' + "".join(
        architecture(c, side, sizes) for c, side in zip(captures, ("baseline", "treatment"))) + "</div>"
    body += ('<h2 id="blocks">Functional breakdown</h2><p class="muted">Open a block for its ownership, cadence, complexity, source and detailed evidence. '
             'Only exclusive wall is additive. Nested and overlapping costs are not extra elapsed wall. '
             '— means unavailable or not comparable. Negative time deltas mean lower cost; positive means higher cost. '
             'Budgets are goals, not measured results.</p>' + block_table(review, summaries))
    body += metrics_table(review)
    body += '<h2 id="trials">Normal trial inventory</h2><div class="grid">' + "".join(
        f'<article class="card"><h3>{esc(c["label"])}</h3>{trial_table(review, c)}</article>' for c in captures) + "</div>"
    body += '<h2 id="verification">Behavior and verification</h2><div class="grid">' + "".join(map(checks_card, captures)) + "</div>"
    decisions = review.get("comparison", {}).get("decisions", [])
    if decisions:
        body += "<h2>Intervention decisions</h2>" + table(
            ["Intervention", "Decision", "Reason / evidence"],
            [[esc(d["intervention"]), esc(d["status"]), esc(d["reason"])] for d in decisions])
    if review.get("next_steps"):
        body += "<h2>Review questions and next work</h2>" + listing(review["next_steps"])
    return document(review["title"], body, has_matrix=bool(views and len(views) > 1))


def source_detail(sources):
    body = ""
    for source in sources:
        title = link(source["location"], source.get("href"), "../")
        body += f'<div><p>{title}</p><small>Revision: {esc(source.get("revision", "Not supplied"))}</small>'
        if "snippet" in source:
            body += f'<details class="panel"><summary>Source excerpt</summary><pre><code>{esc(source["snippet"])}</code></pre></details>'
        body += "</div>"
    return body or "<p>No source definitions supplied.</p>"


def component_card(review, capture, result, key, side, sizes=None):
    block = blocks_by_id(capture).get(key)
    series = "before" if side == "baseline" else "after"
    body = f'<article class="card series-{series}"><h3>{esc(capture["label"])}</h3><span class="badge">{EVIDENCE[capture["evidence_kind"]]}</span>'
    if block is None:
        return body + "<p>Block unavailable in this capture; absence is not a zero-cost measurement.</p></article>"
    body += stage_cell(review, capture, result, block)
    if "budget_ms_per_unit" in block:
        body += f'<p>Working budget: {time_value(review, block["budget_ms_per_unit"], suffix=True)} / {esc(review["work_unit"])}</p>'
    body += fields((label, block.get(field)) for field, label in BLOCK_FIELDS)
    body += "<h3>Source definitions</h3>" + source_detail(block.get("sources", []))
    body += "<h3>Capture architecture and execution context</h3>" + figure_panel(capture, side, "../", compact=True, sizes=sizes)
    if block.get("profile"):
        body += '<details class="panel"><summary>Separate profile (not additional wall)</summary>' + fields(
            sorted(block["profile"].items())) + "</details>"
    children = [b for b in capture["blocks"] if b.get("parent") == key]
    if children:
        body += "<h3>Nested responsibilities</h3><ul>" + "".join(
            f'<li>{link(b["label"], b["id"] + ".html", themed=True)}</li>' for b in children) + "</ul>"
    return body + "</article>"


def component(review, summaries, key, sizes=None):
    base, after = review["baseline"], review.get("treatment")
    a = blocks_by_id(base).get(key)
    b = blocks_by_id(after).get(key) if after else None
    title = (b or a)["label"]
    body = f'<p class="eyebrow">Functional block</p><h1>{esc(title)}</h1>'
    if after:
        x, y = stage_value(summaries[0], key), stage_value(summaries[1], key)
        delta, pct = difference(x, y, lambda v: time_value(review, v, suffix=True),
                                allowed=block_comparable(review, a, b))
        body += f'<p class="note">Change per completed unit: {delta} ({pct}). {esc(review["comparison"]["reason"])}</p>'
        body += series_comparison(review, x, y, allowed=block_comparable(review, a, b),
                                  label="Observed functional cost per completed unit")
    body += matrix_legend()
    body += '<div class="grid">' + component_card(review, base, summaries[0], key, "baseline", sizes)
    if after:
        body += component_card(review, after, summaries[1], key, "treatment", sizes)
    body += "</div>"
    return document(f"{title} — {review['title']}", body, "../")


def build(review, *, diagram_sizes=None):
    validate(review)
    # Canonical saved input makes freshness checks and regeneration independent of key order.
    canonical = json.dumps(review, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    review = json.loads(canonical)
    views = []
    for meta, pair, prefix in case_views(review):
        summaries = [pool(pair["baseline"])]
        if "treatment" in pair:
            summaries.append(pool(pair["treatment"]))
        views.append((meta, pair, prefix, summaries))
    files = {}
    for _, pair, prefix, summaries in views:
        sizes = {name[len(prefix):]: size for name, size in (diagram_sizes or {}).items()
                 if name.startswith(prefix)}
        files[prefix + "review.json"] = (
            json.dumps(pair, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
            if prefix else canonical
        )
        files[prefix + "index.html"] = overview(pair, summaries, views if not prefix else None, sizes=sizes)
        ids = list(blocks_by_id(pair["baseline"]))
        if "treatment" in pair:
            ids += [key for key in blocks_by_id(pair["treatment"]) if key not in ids]
        files.update({prefix + f"components/{key}.html": component(pair, summaries, key, sizes) for key in ids})
    return files


def write_review(review, output, *, check=False):
    validate(review)
    output = Path(output)
    populated = output.exists() and any(output.iterdir())
    if populated and not check:
        saved = output / "review.json"
        canonical = archify_figures.json_bytes(review)
        if not saved.is_file() or saved.read_bytes() != canonical:
            raise ValueError("Output already contains a different edition; choose a fresh directory to preserve it")
    # Every capture of every case must succeed before publishing any wiki pages.
    diagrams = {}
    for _, pair, prefix in case_views(review):
        diagrams.update({prefix + name: content for name, content in
                         archify_figures.artifacts(pair, output / prefix, existing=check or populated).items()})
    files = {**diagrams, **{name: content.encode("utf-8") for name, content in
                           build(review, diagram_sizes=figure_geometry(diagrams)).items()}}
    if check:
        stale = [name for name, content in files.items()
                 if not (output / name).is_file() or (output / name).read_bytes() != content]
        if stale:
            raise ValueError("Missing or stale generated artifacts: " + ", ".join(stale))
        return len(files)
    for name, content in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Source-bound review JSON")
    parser.add_argument("--output", type=Path, required=True, help="Directory for this review edition")
    parser.add_argument("--check", action="store_true", help="Check freshness without writing")
    args = parser.parse_args()
    try:
        review = json.loads(args.input.read_text(encoding="utf-8"))
        count = write_review(review, args.output, check=args.check)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))
    print(f"{'Checked' if args.check else 'Generated'} {count} artifacts: {args.output / 'index.html'}")


if __name__ == "__main__":
    main()
