# Fargo average-case formulas

Let $p$ be the fraction of ones in the fixed truth table. The exact
mean steps are $E$ and mean peak written bits are $F+2-D+p$.
Here $D=1$ for the sole print call `$` and zero otherwise.
Compute $E$ and $F$ from the emitted program using the existing
[execution and frame recurrences](../../src/esolangs/languages/fargo/proof_formulas.py).

Every generated expression evaluates eagerly, including the mask
selectors. A function call's token pays for entry, and its body
adds its token costs and one return step. Each top-level call adds
both entry and return. Summing first over definitions and then over
top-level calls gives $E$ on every row.

For $F$, price each definition in dependency order. A frame holds
its token strings, name, parameter names, position, result and
pending calls. The result, bound values and arguments retained
by a pending call have one bit each. Binary index literals can
have more bits but are consumed by unary `@` on arrival. Every
partially applied binary operator or user call retains only Boolean
arguments (the output position in `%` is zero). Thus frame
widths and their sequence are independent of the row. On a call
boundary add the callee peak to the suspended caller after removing
the completed pending call. Take the largest top-level frame peak.
This accounts for inline, shared and fixed mask lookup expressions.

The top-level cursor peaks at width $2-D$. Input and input cursor
are fixed at entry. The output component contributes one bit
exactly when the result is one, since it starts at zero. The
written-state measure sums component peaks, so averaging that
last bit adds $p$.
