# Suffolk average-case formulas

Let $L$ be the emitted command count and $j$ the one-based
position of its first input command. A row runs the whole source
once and then its first $j$ commands, ending at EOF. While the
cursor positions overlap across the two passes, their input
positions differ. Thus the exact mean is $L+j$ steps.

For workspace let $b(x)=\max(1,\mathrm{bitlength}(x))$.
Unroll those $L+j$ commands and use an ordered decision diagram
with integer leaves for each changing value. Input variables are
independent fair bits in read order. For a binary operation on
two diagrams, split both at the earliest variable present at
either root, repeat the unsplit operand in both branches, and
apply the operation at pairs of leaves. Merge equal children.

The pointer and tape length are deterministic. Start with one
zero cell and zero accumulator. A right move extends the tape
with zero if needed. A read from the tape adds the current cell
to the accumulator and rewinds the pointer. On a write, replace
the current cell $c$ by $\max(0,c+1-a)$ for accumulator $a$,
then reset the accumulator and pointer. At input $i$, add the
diagram with leaves 48 and 49 on bit $i$. At the final input
command, set the accumulator to zero. Printing leaves these
values intact.

At each boundary update the accumulator peak diagram $A$ with
the pointwise maximum of its previous value and $b(a)$. Update
the tape peak diagram $H$ with the maximum of its previous
value and $\sum_c b(c)$ across the allocated tape. The tape
sum can be maintained by adding one on extension and replacing
the old cell width on a write. Take this sum before the maximum
to count the tape as one component. Both components are written
on every row, so include their initial widths.

Write $P$ for the largest pointer reached. The mean written
workspace for $n$ inputs is
$$b(L-1)+b(n)+[P>0]b(P)+1+\mathbb E[A]+\mathbb E[H].$$
The first terms are cursor, input position, pointer and EOF flag.
Evaluate each expectation recursively by averaging a node's two
child values, starting from the integer leaves. The recurrence
covers the shared NOR circuit, both countdown sweep layouts
and the constant route.

For constant answer $y$, this reduces to $15+b(L-1)+b(n)$
bits with $L=2n+158+3y$. The tape peaks at seven bits, the
accumulator at six and the pointer at one. Here $j=2$ for
$n>1$ and $j=7$ for $n=1$.
