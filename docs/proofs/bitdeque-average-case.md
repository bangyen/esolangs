# Bitdeque average-case formulas

Choose the input row uniformly and count the final dump as one
step. Let $L$ be the filled source's command count and write
$b(L)$ for its bit length. Every generated run ends at that
cursor. The register and render flag each contribute one
written bit, so the mean workspace is $b(L)+2$ plus the mean
maximum deque length.

A default constant $y$ takes $3n+3+y$ steps and peaks at
$n$ deque bits. For a tree, the mean steps are
$$
5+n\lambda+E(i,r,?^n).
$$
Here $i$ is the first tree command, $r$ is the known register
after the load, and $?$ denotes a fresh fair bit. Use
$\lambda=2$ for the default load and 11 for the narrow load.
Entry costs four commands. Each narrow load executes 12 or
10 commands on its two equally likely branches. The tree
deque peaks are $n$ and $n+1$ respectively. The narrow load
temporarily adds two sentinels before removing them, and the
tree body only consumes inputs before pushing its answer.

Compute $E$ on the filled tree's instruction graph with state
$(i,r,q)$ consisting of cursor, register and a deque of known
bits or fresh fair bits. The end cursor has cost zero. Each
command adds one to its successor cost. Invert changes $r$,
GOTO uses $r$, and PUSH and INJECT insert the known $r$.
A removal pops the corresponding end, setting $r$ to zero
if empty. If it removes a fair bit, average the two successor
costs with the shortened deque. Cache equal states. Each
unknown bit is removed at most once, and every copied bit
is already known. Complementing fixed load positions preserves
uniformity.

For a bank layout, let $r$ count retained inputs, $s$ selector
bits, $k$ suffix bits and $h=r-s-k$ prefix bits. Put $q=2^s$.
Use the suffix words after the generator's alternating load
complement. Let $C(v)$ price a suffix word using the recurrence
$$
C(00)=6,\quad C(01)=2,\quad C(10)=5,\quad C(11)=5.
$$
These are the mean command counts of the four final handlers
including the final inversion. For longer words with halves
$a,b$, use $4+C(a)$ when the halves agree and
$3+(C(a)+C(b))/2$ otherwise. An equal pair saves and restores
the register while discarding the bit in four commands.
An unequal pair spends four on zero and two on one.

Let $\bar C$ be the mean over positional suffix words, counting
repeated words with multiplicity. The mean step count is
$$
4+2r+5(n-r)+2s+2h+\bar C+
\frac1q\sum_{j=0}^{q-1}
\bigl(2+[j\text{ even}]+[j>0]\cdot(j+2)+2(j+1)\bigr).
$$
The first four commands cover entry, load reset and dump.
A selector leaf puts a one below $j$ zero flags, at the cost
given by the first three terms of the summand. The positional
leaf spends two commands per flag, including the final one.

Let $A$ be the largest load length, the maximum of $r$ and
two plus the number of preceding retained bits at each
discarded slot. The mean deque peak is
$$
\frac1q\sum_{j=0}^{q-1}\max(A,r-s+j+1).
$$
After consuming the selector bits the leaf adds $j+1$ flags.
The positional lookup consumes them. A suffix handler can
temporarily add one cell, already covered by the selector
peak since $r-s\ge k$.
