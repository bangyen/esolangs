# Unsquare average-case formulas

Let $n$ be the physical input count, $m$ the essential input count,
$L$ the source length and $b(x)=\max(1,\mathrm{bitlength}(x))$.
Constants execute $L=2n+10$ or $2n+28$ commands for zero or one,
respectively. Both write $b(L)+2b(n)+12$ bits. The stack and
accumulator each peak at six bits, and no loop is entered.

For a nonconstant table, the first $d=\max(0,\lfloor(m-3)/2\rfloor)$
essential bits select a leaf of the generated branch tree. Average
over its $2^d$ leaves with equal weights. Each leaf pushes
$H=2^{m-d}$ table digits. Let $g$ count ignored reads before the
last branch, and $h$ count ignored reads after it. For $d=0$ all
ignored reads belong to $h$. Let $C$ be the selected leaf's push cost.
A literal run of length $r$ costs $r$. A counted run with setup
length $a$ costs $a+5\lfloor r/2\rfloor+(r\bmod 2)$, since each
trip executes both brackets, two pushes and the decrement.

An essential read takes 76 steps through `iA>-<x>`. The digit's
code point, 48 or 49, needs 24 three-command trips to become 0
or 1. The next doubling and opener dispatch the bit. Each branch
adds six commands beyond those 76. The taken one arm executes
`IA<x->`, and the zero arm executes `x->` and `OA<`. A tail
essential read of weight $w$ adds $w+3$ steps on a one and zero on
a zero. The final formatting suffix takes 27 steps. Thus the mean is
$$27+2(g+h)+82d+\mathbb E[C]+
76(m-d)+\tfrac12\sum_{w\text{ in tail}}(w+3),$$
where the sum uses essential weights only.

For workspace, the instruction cursor and input counters contribute
$b(L)+2b(n)$. The stack peaks at $H+6$ bits when the first tail read
pushes a digit above the full leaf stack. Earlier reads occur before
that stack is built. Branch markers use one bit, later reads have
no more entries beneath them, and formatting replaces one bit by
six. The accumulator peak $A$ on a leaf is the maximum of six and
$b(2\lfloor r/2\rfloor)$ for its counted runs. Their Horner setups
reach the initial counter monotonically and the loops decrease it.

To compute the jump-stack peak, charge $b(j-1)$ bits for an active
opener at zero-based source position $j$. The generator's openers
are all at positions $j\ge1$. Follow the selected branch and add
the widths of its enclosing arm openers to each width seen in
digit conversion or a counted run. Include the arm openers
themselves. Take the maximum of these sums and the widths of all
tail conversion openers to obtain $J_0$. Tail reads have no
enclosing branch opener. Their pop openers, with widths $v_i$,
are entered independently with probability one half. Consequently
the conditional mean jump peak is
$$\mathbb E[J\mid\text{leaf}]
=J_0+\sum_{k>J_0}(1-2^{-\#\{i:v_i\ge k\}}).$$
The exact mean written workspace is
$b(L)+2b(n)+H+6+\mathbb E[A+J]$.
