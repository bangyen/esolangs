# Chicken average-case formulas

For a fixed generated table on $n$ inputs, choose the input row
uniformly. A constant bit $y$ takes $1+y$ steps and $8n+5+4y$
written bits on every row.

For a nonconstant table let $m$ be the number of essential inputs,
$I$ the inversion flag, $a$ the pushed base and $c_j$ the parsed
chicken count of source line $j$. Put $H=2^{m-1}$ and
$b(x)=\max(1,\operatorname{bitlength}(x))$. The mean step count is
$9m+1+2I$. The mean peak written bits are

$$
8n+122+I+b(10m+4+2I)+\sum_j b(c_j)
+\frac1H\sum_{k=0}^{H-1}b(aH+2k).
$$

The last mean can be computed by thresholds. Start at one and add
$\max(0,H-\max(0,\lceil(2^j-aH)/2\rceil))/H$ for each
$j=1,\ldots,b(aH+2H-2)-1$.

The base push, seven commands per selector, two doubling commands
between selectors, final load and exit give the step count. Inversion
adds a push and subtraction. Each load skips its descriptor line.

The written-state measure sums the component peaks. The instruction
pointer ends at $10m+4+2I$, the stop flag costs one bit and the input
cursor is fixed at entry. The array permanently holds the input,
parsed counts and one-bit pad, with a zero-bit self reference.
Inversion holds one extra bit during selection.

Immediately before the first comparison in selector block $j$,
numbered from zero, the temporary stack contains the accumulator,
an eight-bit input character and two 56-bit strings. Within a block
this is the array peak. The index operand is smaller than the
120 bits of character and strings (the truth table fits in a Python
sequence). The comparisons shrink their operands, and the add grows
the accumulator by at most one bit. A doubling push adds two bits
temporarily and the multiplication grows the accumulator by at most
one. The final load and optional subtraction replace operands by
single-bit results. The accumulator before comparing is nondecreasing
across blocks. In the last block it equals $aH+2k$, with $k$ the
prefix of the projected row before its last bit. Every prefix occurs
with probability $1/H$.
