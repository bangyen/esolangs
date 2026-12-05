# Blindfolded Arithmetic average-case formulas

For a fixed generated program, every row executes exactly the number
of assignments in the source, including the final division by zero.
The input is positive and all earlier divisors are positive.

Let $w(x)=\max(1,\operatorname{bitlength}(|x|))+[x<0]$.
For either constant on $n$ inputs, the mean workspace is
$6+n+(n+2)2^{-n}$. Its widest configuration is the initial one, with
input $r+1$ uniform on $1,\ldots,2^n$. The other registers, cursor
and stop flag contribute seven bits.

For a lookup, split each row into its essential bits $x$ and ignored
bits $y$, each written in their original order. Let $m$ be the
essential count, $H=2^{n-m}$ and $r$ the row formed by interleaving
$x$ and the binary expansion of $y$. The following formulas give
the configuration widths used to compute $W_x(y)$.

During table construction evaluate the emitted signed digits (or
parity digits) once with input 1. Use $r+1$ for register i in these
configurations. The lookup begins by replacing i with $r$ and e
with 1. At bit position $h$ counted from the least significant end,
let $q=\lfloor r/2^{h+1}\rfloor$ and $z=\lfloor r/2^h\rfloor\bmod2$.
An ignored bit replaces the current counter with $q$.
An essential bit writes $q$ to scratch and successively writes
$q+z$, $z$, and $ze$ to the counter. A mirrored lookup then writes
$(1-z)e$. Add one to the counter and divide b by that value,
rounding down. Before the next essential round, if any, write
$e+2$ to the old counter and replace e by $e(e+2)$. Scratch then
becomes the counter. Unlisted registers retain their old values.

After the last essential round, e receives $\lfloor b/2\rfloor$
and then twice that value. The output register i receives b minus e,
optionally complemented, and e is cleared. At each of these
boundaries and during setup, sum $w$ of the six registers and the
zero-based assignment index. Define $W_x(y)$ as the maximum of
these sums plus one for the stop flag. The configuration is a
single written component. The input cursor was consumed at entry.

For fixed $x$, each configuration's width is nondecreasing in $y$.
The table digits, divisors and output depend only on $x$, and the
remaining row-dependent values are nonnegative quotients or sums
of a quotient and a fixed bit. Thus $W_x$ is nondecreasing.
For $s>W_x(0)$, let $j_x(s)$ be the least ignored index with
$W_x(j_x(s))\ge s$, found by binary search. The exact mean peak is

$$
2^{-m}\sum_x\left(W_x(0)+
\frac1H\sum_{s=W_x(0)+1}^{W_x(H-1)}(H-j_x(s))\right).
$$

Each term counts the ignored rows reaching a workspace threshold.
