# Globe best-case bounds

For every $n\ge1$, constant zero attains all three minima on every row:
$n+58$ characters, one rewrite and two written bits.

The constant header has $n$ one-character input slots, one answer symbol
and the three characters ending the header. The sole rule is `I0:$`,
48 increments, a print and a newline. Constant one adds an increment.
Every nonconstant header still includes all $n$ slots and at least one
table symbol. Its initial rule retains the 48 increments and a target
state, and the final state's rules supply the print and halt.

Every program starts in state I and must rewrite to reach the halt
state. On a constant row the sole rule prints the digit and halts in
that rewrite. The state index changes from zero to the signed halt
index $-1$, requiring two bits. The constant rule leaves every symbol
in place. Its increments and print run in the same step, so the sampled
counter starts and ends at zero. No other workspace component changes.
