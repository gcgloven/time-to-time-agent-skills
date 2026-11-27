---
lede: [[What this part decides or computes, where it runs, and where it sits in the order, in one or two sentences.]]
runs_on: [[thread, process or device]]
---
<!--
One page per component, named as readers say it. Duplicate this file for each component, add it to
wiki.json "pages" and point its stage in "stages" at it. Light its stage(s) below.
-->
::stages s1

## What it guards

| Rule | Where |
| --- | --- |
| [[An invariant or refusal this component enforces.]] | [[[function](sym:package.module:Class.method)]] |

## In order

[[Numbered list: the steps inside this component, in call order, each citing its function.]]

1. **[[Step]].** [[What happens and why.]]

<!--
A sequence figure from src/figures/<id>.sequence.json when calls cross components:
::figure <id> caption="What to look at in this figure."
-->

## Inputs and outputs

| Call | Reads | Writes |
| --- | --- | --- |
| [[`call`]] | [[...]] | [[...]] |

<!--
Equations belong here when this component computes them (see references/04-equations.md), or on the
models page when several components share them.
-->

## The code

::code sym:[[package.module:Class.method]]
