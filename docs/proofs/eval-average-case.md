# Eval average-case formulas

Choose an input row uniformly. Let $L$ be the filled program's
length and $b$ the bit length of positive integers. All generated
values are zero or one. No generated layout enters a nested frame.

Scan the emitted commands, assigning $+1$ to a literal push or
duplicate, $-1$ to a print, drop or conditional test, and zero
to every other command. Let $P$ be the largest prefix sum.
The exact mean peak workspace is
$$
8L+b(L)+P+[\text{the source contains a stack switch}].
$$
The single frame stores the entire source and reaches cursor
$L$. The sum of both stack heights is the prefix sum on every
row. A conditional skips only a reversal or stack switch,
both with zero height change. Every layout with switches
executes at least one unconditionally. The pointer then adds
one written bit. There is no runtime input cursor.

Mean steps equal $L+1$ minus the expected skips. The extra
step returns the exhausted frame. A constant skips nothing.
For an ordered, counted or two-stack lookup every conditional
tests a fair input bit, including the copied bit in a counted
round and the stack-selector bit in a two-stack lookup.
Subtract half the number of conditionals. Correlation between
tests of a copied bit does not affect this sum.

For a diagram, use the emitted group boundaries. At depth
$a$, let $w_a$ be the identifier width and $I_a(u)$ the index
of the residual table after prefix $u$. The generator numbers
distinct residuals at each depth in first-seen order. Prefixes
are in the generator's reading order, which reverses the
original input order. A group spanning depths $a$ to $z$
that emits a table skips an expected
$$
\frac{z-a}{2}
+2^{-a}\sum_{u\in\{0,1\}^a}
\left(w_a-\operatorname{popcount}(I_a(u))\right)
$$
commands. Its fresh input bits are fair, and its other tests
are the previous group's identifier bits. The Gray ordering
chooses the correct residual despite carried reversals, so
the identifier has the frequency of that residual among
prefixes. Groups that only drain inputs have no conditional
skips. Sum these contributions over the emitted groups.
