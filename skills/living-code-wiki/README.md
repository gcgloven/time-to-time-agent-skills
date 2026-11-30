# Living Code Wiki

Turn an existing codebase into a readable engineering wiki pinned to a Git commit, with traceable code citations, execution order, concurrency, design rules, equations, and measured performance. The builder flags pages for review when their cited code changes.

## Install

```sh
npx skills add gcgloven/time-to-time-agent-skills --skill living-code-wiki
```

For Codex, append `-a codex`, or copy the entire `skills/living-code-wiki/` folder into `.agents/skills/` in your project.

### Install with dependencies (Codex)

Run these from the target project directory to install the skill and its companion skills together, at project scope:

```sh
npx -y skills@latest add gcgloven/time-to-time-agent-skills --skill living-code-wiki --agent codex --yes
npx -y skills@latest add https://archify.si --skill archify --agent codex --copy --yes
npx -y skills@latest add Nutlope/hallmark --skill hallmark --agent codex --yes
```

Or ask your agent: **"Install living-code-wiki with its Archify and Hallmark dependencies in this project, verify their versions and scripts, and report anything missing."** The skill now includes a dependency preflight; the agent checks what is already installed before taking action. Installation of companion skills is separate from installation of Python, Git, Node.js and any browser runtime. Review third-party sources before installation. See [Archify](https://archify.si/) and [Hallmark](https://github.com/Nutlope/hallmark).

## Requirements

- Python 3.10+ and Git for the standard-library builder.
- Archify 3.2+ and Node.js 18+ required for the overview execution-flow diagram unless the user explicitly approves a text-only wiki.
- Hallmark 2.x recommended for design and linting; Chromium/Chrome optional for screenshot review.
- KaTeX for math rendering; use a vendored copy for offline viewing.

See [SKILL.md](SKILL.md) for dependency details and the complete workflow.

## Example request

> Use living-code-wiki to document this repository for a new engineer. Pin the wiki to HEAD, explain the execution order and concurrency, cite code for each claim, document equations and assumptions, and include only benchmark results supported by actual measurements. Embed a code-cited Archify sequence diagram in the overview. Build and check the wiki before handing it over.

## Refresh an existing wiki

> Use living-code-wiki to refresh the existing wiki in docs/wiki against HEAD. Upgrade the vendored builder from the installed skill, preserve existing pages and reviews, add a code-cited Archify sequence diagram to the overview, then rebuild and validate. Do not use --no-figures.

The skill ships a Python builder, reference guides, site assets and editable templates. The generated wiki describes committed code, not uncommitted work. A human must review and sign each page; installing the skill does not grant access or publication permissions.
