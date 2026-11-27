---
lede: [[The headline in one sentence with generated numbers, e.g. "The default configuration runs at {{bench.case-id}}, {{bench.case-id.gap}} short of the {{bench.target}} target."]]
---
<!--
The numbers come from a frozen benchmark campaign (references/05-benchmarks.md). Never type a measured
number into prose; use {{bench.*}} values or ::gen bench-* blocks.
-->
## How it was measured

::gen bench-protocol

## Every configuration

::gen bench-cases

## [[Variable A]] against [[variable B]]

::gen bench-matrix rows=[[variable]] cols=[[variable]] where=[[other=value]]

## The effect of [[variable]]

[[One sentence on what changing this variable does, holding the others equal.]]

::gen bench-effect var=[[variable]]

## Where the time goes

::gen bench-split case=[[case id]]

[[One sentence applying Amdahl's law: removing the largest stage entirely would save at most its share.]]

## Measure again

```bash title="From the repository root"
[[the exact commands that produce and freeze a new campaign]]
```
