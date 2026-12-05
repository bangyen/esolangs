# Unary average-case formulas

Choose a valid input row uniformly. A one enters an empty loop,
so mean time to halt is infinite whenever the table has a one.
The finite step counts below measure time to halt or first
repeated state. The empty loop keeps workspace fixed thereafter.

Let $b(z)$ be the bit length of positive $z$. Constant zero takes
$n$ steps and averages $2b(n)+8(1-2^{-n})$ written bits. Its tape
contributes eight bits if any read stores 255. Constant one takes
$n+3$ steps to repeat and uses $8+b(n)+b(n+2)$ bits. The decrement
leaves 254 or 255, and the cursor repeats at the closing bracket.

For a projection of input $k$ (one-based), let $e$ be one for
negation and zero otherwise. Its decoded length is
$L=n+2+e+2[k<n]$. The mean step count is $L-1/2$.
Half the rows skip the loop in one step and reach cursor $L$.
The others take two steps to repeat at cursor $L-1$.
Mean workspace is
$$
b(n)+\frac{b(L)+b(L-1)}2+[k<n]+T,
$$
with mean tape contribution
$$
T=\begin{cases}
8-(8-e)2^{-n}, & k=n,\\
\frac{25}{2}-7q+3q(1-2^{-(k-1)}),\quad q=2^{-(n-k)}, & k<n.
\end{cases}
$$
With one cell, all-zero reads leave it untouched unless negation
writes one. With two cells, after the move the first holds bit $k$
and the second reaches 255 if any later read is one. Their peak
costs two bits plus seven for each cell reaching 255 after the
move. If both stay zero but some earlier read was one, the
single-cell peak raises the tape cost from two to eight bits.
The move allocates the second cell and writes the pointer.
Negation fits within the peak already reached.

For two-input AND, rows 00, 01, 10 and 11 take 4, 7, 4 and 7
steps. Tape peaks are 2, 9, 9 and 16 bits, instruction peaks are
4, 4, 4 and 3 bits, and the pointer and input cursor add three
bits. The means are $11/2$ steps and $63/4$ written bits.

The source cap permits nine decoded commands. For $n\ge2$ the
AND chain takes $5n-2$. A general tree uses $6n-4$ commands for
reads and moves before its first decision, which adds at least
eleven. This leaves constants, projections and two-input AND.
