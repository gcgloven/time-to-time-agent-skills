---
lede: [[State what kind of model this is (e.g. discrete-time, continuous, event-driven, statistical), what it computes, and what it deliberately does not model.]]
---
<!--
Every number here should be generated: a ::gen block that reads the config at the pinned commit, or a
{{facts.x}} value from plugins.py. Every equation must be read off the code, in the code's order, with
the code's precision and clamps. See references/04-equations.md.
-->

## Parameters

[[Generated table of parameters from the config file, e.g. ::gen params-table from plugins.py, and a link to [the config](json:config/params.json#section).]]

## State and update

[[Define every symbol in prose before the first equation: state, inputs, parameters, step size.]]

$$x_{k+1} = [[update rule, read off the code]]$$

## Assumptions and limits

| Assumption | Consequence | Where |
| --- | --- | --- |
| [[What the model takes as given or leaves out.]] | [[What that means for a result.]] | [[[code](sym:...)]] |

> **[[Not modeled]].** [[List what a reader might expect that the model does not include.]]
