"""Project-specific additions to the wiki builder. Optional: delete what you do not use.

GENERATORS   name -> function(page, **options) returning ("md", markdown) or ("html", html).
             Use it in a page as ::gen name key=value. page.ctx.rev reads files at the pinned commit,
             page.ctx.config is wiki.json, page.ctx.bench holds the benchmark campaigns.
FIGURES      figure id -> function(ctx) returning (archify_type, spec). Use as ::figure id.
values(ctx)  returns {"key": "text"} for {{facts.key}} in pages.

Generate every number a page states from the code or config at the pinned commit, so it cannot go stale.
"""

import json


def per_step_limits(page, **options):
    """Example: derived bounds from a config file, e.g. the largest change one step can make.

    ::gen per-step-limits file=config/params.json rates=30,60
    """
    params = json.loads(page.ctx.rev.read(options["file"]))
    rows = ["| Step rate | Largest change per step |", "| --- | --- |"]
    for rate in (float(r) for r in options.get("rates", "30").split(",")):
        rows.append(f"| {rate:g} Hz | {params['max_rate_of_change'] / rate:.4g} |")
    return "md", "\n".join(rows)


GENERATORS = {
    # "per-step-limits": per_step_limits,
}

FIGURES = {}


def values(ctx):
    return {}
