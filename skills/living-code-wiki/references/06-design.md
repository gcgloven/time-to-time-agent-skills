# Design with Hallmark

Hallmark designs pages that look made rather than generated, and its `sloplint.mjs` checks a page
against its floor rules. In this skill Hallmark owns the reading pages and the home page; Archify owns
only the figures inside them.

## The shipped theme

`assets/site/wiki.css` is a Hallmark long-document layout in the Console theme: graphite by default,
paper when the reader's system prefers light, one amber accent for people and the current position,
one cool blue for instruments and measured highlights. It provides:

- a sticky top bar with the pinned commit;
- three columns on wide screens: side navigation, a reading column of about 46rem, and an
  "On this page" contents rail; figures widen into the rail;
- the order strip (`.stages`), tables that become label and value cards on phones, display math that
  scrolls sideways when it must, callouts with a hairline border, review chips, bars, layer stacks;
- a status record at the foot of each page: pinned commit, number of citations, where it runs, human
  review, rebuild command.

If the user requests a custom look and the pinned Hallmark is installed, read its
verified skill instructions before using it (`/hallmark redesign docs/wiki/src/site/wiki.css`, or its
build mode with a prompt describing an engineering wiki) and keep the class names the builder emits.
If unavailable, retain the bundled theme; report that optional Hallmark lint was skipped.
Keep the stamp comment on the first line of the CSS.

## Floor rules that matter for a wiki

From linting real wiki pages, these are the rules most often broken:

- **No dashes in copy.** Write ranges as "a to b", and use a comma, colon or parentheses elsewhere.
- **Typographic apostrophes.** The builder converts `it's` to `it’s` in prose; code is untouched.
- **No eyebrow label above a section heading.** A small "Runs on" or status line above an `h2` fails;
  that is why such facts live in the page's status record.
- **A meta description per page.** The builder uses the lede.
- **Hairline callouts,** not a thick left stripe.
- **Focus styles and `overflow-x: clip`** on every page, redirect stubs included.
- **Tokens only.** Colours, spacing and type sizes come from the custom properties at the top of the CSS.

Long reference pages exceed Hallmark's word guideline for landing screens; that warning is expected
for documentation. Record it as waived in Hallmark's log if the project keeps one.

## Lint and look

```sh
for page in docs/wiki/*.html; do node <hallmark>/scripts/sloplint.mjs "$page"; done
```

Then look at the pages. Lint cannot see a clipped figure or an equation running off a phone screen.
A short Playwright script gives repeatable screenshots:

```python
import asyncio
from playwright.async_api import async_playwright

async def main(pages, root):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for width, scheme in ((1440, "dark"), (1440, "light"), (390, "dark")):
            ctx = await browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
            for name in pages:
                page = await ctx.new_page()
                await page.goto(f"file://{root}/{name}.html", wait_until="networkidle")
                await page.wait_for_timeout(1500)  # KaTeX and figures
                await page.screenshot(path=f"shots/{name}-{width}-{scheme}.png", full_page=True)
        await browser.close()
```

Check in each screenshot: the order strip fits; tables are readable; figures show their whole drawing
with no inner scrollbar; equations fit or scroll on purpose; the light theme has enough contrast; on
a phone, content comes before navigation.
