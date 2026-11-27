---
lede: [[How the code is organised in one sentence: the layers, and which way dependencies point.]]
---
## The layers

<!-- For a Python package: ::gen py-layers package=src/yourpackage. Describe each module in wiki.json "descriptions". -->
[[::gen py-layers package=src/yourpackage, or a hand-written layer table for other languages.]]

## Each module

[[::gen py-imports package=src/yourpackage]]

## Size

::gen code-size root=src depth=1

## Entry points

| Command or entry | What it does | Code |
| --- | --- | --- |
| [[`command`]] | [[...]] | [[[entry](sym:...)]] |

## Where to start a change

| To change | Start in |
| --- | --- |
| [[a behaviour]] | [[`path/to/file`]] |
