# Living Code Wiki

Turn an existing codebase into a readable engineering wiki pinned to a Git commit, with traceable code citations, execution order, concurrency, design rules, equations, and measured performance. The builder flags pages for review when their cited code changes.

## Install

```sh
npx skills add gcgloven/time-to-time-agent-skills --skill living-code-wiki
```

For Codex, append `-a codex`, or copy the entire `skills/living-code-wiki/` folder into `.agents/skills/` in your project.

## Requirements

- Python 3.10+ and Git for the standard-library builder.
- Archify 3.2+ and Node.js 18+ for interactive figures, when needed.
- Hallmark 2.x recommended for design and linting; Chromium/Chrome optional for screenshot review.
- KaTeX for math rendering; use a vendored copy for offline viewing.

See [SKILL.md](SKILL.md) for dependency details and the complete workflow.

## Example request

> Use living-code-wiki to document this repository for a new engineer. Pin the wiki to HEAD, explain the execution order and concurrency, cite code for each claim, document equations and assumptions, and include only benchmark results supported by actual measurements. Build and check the wiki before handing it over.

The skill ships a Python builder, reference guides, site assets and editable templates. The generated wiki describes committed code, not uncommitted work. A human must review and sign each page; installing the skill does not grant access or publication permissions.
