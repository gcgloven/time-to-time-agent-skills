# Equations and assumptions

The models page and any numerical component page state the mathematics the code actually computes.
Read it off the code; do not reconstruct it from a paper or a docstring.

## Procedure

1. **Name the state.** List the state variables carried from one step to the next, with units and
   where they live (array columns, struct fields). Note their precision (float32, float64).
2. **Name inputs and parameters.** For each parameter, its symbol, unit, value and source: a config
   key (cite with `json:`), a constant (cite with `sym:` or `span:`), or a code default the config
   does not set. Generate the parameter table from the config so it cannot drift.
3. **Find the step size and indexing.** Discrete time uses $k \to k+1$ with $\Delta t$; say what sets
   $\Delta t$ and whether it is fixed.
4. **Translate line by line, in code order.** Keep each saturation, clamp, wrap or threshold as a
   named operator: $\operatorname{clip}(x, a, b)$, $\operatorname{wrap}(\theta)$, cases for branches.
   Write which value each update uses (previous, new, or midpoint); that is where implementations
   most often differ.
5. **Write the termination and tolerance conditions** (arrival, convergence, rest) with their numbers.
6. **Compare implementations.** When a reference path and an optimized path exist, add a table:
   precision, integration scheme, operators that differ, and whether results should match exactly.
7. **List assumptions and omissions** in a table: assumption, consequence, where enforced. End with a
   "Not modeled" callout listing what a reader might expect that is absent.
8. **Derive bounds the reader needs** from the parameters (largest change per step, stability limit,
   worst-case distance per step) with a `::gen` block from `plugins.py`, so they follow the config.
9. **Show one worked example** with the real parameter values when a rule has thresholds or caps
   (generate the numbers).

## Notation and typesetting

- Define every symbol in prose before the first equation that uses it.
- One equation per idea; a short sentence before it says what it computes.
- Use `\operatorname{name}` for named functions, `\text{...}` for words, `\lvert x \rvert` for absolute values.
- Anything longer than about sixty characters goes into rows:

```tex
$$\begin{aligned}
v_{k+1} &= v_k + \operatorname{clip}\left(v^{*} - v_k,\; -a\,\Delta t,\; a\,\Delta t\right) \\
x_{k+1} &= x_k + v_{k+1}\,\Delta t
\end{aligned}$$
```

- Cases for branches:

```tex
$$y = \begin{cases} a & \lvert e \rvert > \varepsilon \\ b & \text{otherwise} \end{cases}$$
```

- Inline math for symbols in prose: `$\Delta t$`. Keep inline math short; long inline formulas wrap badly.
- Units sit outside the math in prose ("$\Delta t$ = 10 ms"), or as `\,\mathrm{ms}` inside it.

KaTeX renders in the browser from jsDelivr by default. For offline reading, vendor KaTeX into the
wiki (for example the `dist` folder of the `katex` npm package) and set `"katex": "assets/katex"` in
wiki.json; vendoring third-party code into a repository is the project owner's call.

## Assumption table pattern

| Assumption | Consequence | Where |
| --- | --- | --- |
| Fixed boundary values | Edge cells never change | `sym:...` |
| Parameters constant over a run | No adaptation to load or state | `json:...` |
| Unset damping defaults to zero | Motion never decays unless configured | `sym:...` (default) |
