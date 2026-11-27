# Keeping the wiki current

Code changes every week; a wiki that silently drifts is worse than none. The builder splits the work:
everything mechanical is regenerated, and everything that needs judgement is flagged for a person.

## What follows the code automatically

On every `build`, at the commit HEAD points to:

- citations are re-resolved, so links and line numbers follow moved code;
- generated tables and values (parameters, modules, layers, sizes, benchmark numbers) are recomputed;
- figures whose resolved spec changed are re-rendered;
- the manifest records each page's citations, fingerprints and output hash.

A citation that no longer resolves (a renamed function, a deleted key) fails the build with the page
and the name. Fix the page; do not loosen the citation.

## What needs a person

Prose can become wrong while every link still resolves. Fingerprints catch that:

- `sym:` fingerprints the Python AST of the symbol, so comments and formatting do not count, but
  any change to logic or docstring text does.
- `span:` fingerprints the block with comment lines and whitespace runs removed.
- `json:` fingerprints the value; `file:` the whole file.
- Pages that use benchmark numbers also cite the campaign file, so a new campaign asks for a re-read.

`sign PAGE --by NAME` stores the current fingerprints in `reviews.json`. From then on:

- if any cited fingerprint changes, the page shows a warning listing what changed, the home page marks
  it, `stale` lists it with file and line, and `check` warns (`--strict` fails);
- the reader of that warning re-reads the cited sections against the code, edits the prose if needed,
  and signs again.

## The loop for each change

1. Merge the code change.
2. `build`. Fix any citation that no longer resolves.
3. `stale`. For each listed page, read the cited code, update the prose, `sign`.
4. Commit the wiki together with, or right after, the code.

When a component is added: add a page and a stage in `wiki.json`, write the page, and add its row to
the overview's order table. When the order of stages changes, the overview and the strip change first.

## In CI

Copy `templates/test_wiki.py` into the test suite and set its `WIKI` path. It runs `check`, which fails
on: a citation that no longer resolves, a broken internal link, a page edited by hand instead of
through its source, a coverage rule a page no longer meets, a placeholder left in a page or in
wiki.json, example benchmark data, or an absolute machine path in the output. Run `check --strict` on
release branches to also fail on stale reviews and out-of-date builds.

## Agents and people

An agent may analyse, draft pages, add citations, run `build`, `check` and `stale`, and summarise what
changed for a reviewer. Only a person runs `sign`: the signature records that someone read the page
against the code at that commit. Never sign on someone's behalf.

## Hygiene

- Keep Archify scratch out of git (`.livewiki-build/`, or `LIVEWIKI_BUILD_DIR` elsewhere).
- Never commit absolute machine paths; `check` scans the output for them.
- The wiki describes the commit; uncommitted work is reported by `build` and left out.
