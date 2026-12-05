# Monotonic Boolfuck average-case formulas

Choose a valid ASCII input row uniformly. Use the
[Boolfuck command graph](boolfuck-average-case.md) for control,
output and step counts. Replace the two tape transfers by
$B_a\gets R$ for a set command at address $a$ on arriving row
set $R$, and $B_a\gets B_a\cup(R\cap X)$ for a read, where
$X$ is the set of rows on which the incoming bit is one.
Restrict each tape set to the arriving rows when taking a
branch. These transfers apply to constants and pointer-divergence
trees as well as the counted layout.

The tape never loses a set cell. If $J_a$ is the union of rows
where address $a$ is set at exit, the exact mean written
workspace is
$$
w(n)+2^{-n}\left(
\sum_{t\ge1}\left|\bigcup_{s:c_s\ge t}R_s\right|
+\sum_a w(a)|J_a|
\right).
$$
Use the same sign-magnitude width $w$, control widths $c_s$
and visit sets $R_s$ as for Boolfuck. Each row consumes all
$n$ bytes. The second sum needs only final marginals because
each row's tape peaks at exit.

## Counted layout

Let $d=2n+3$ be the block width, $u=(n+1)d-1$ the setup
offset of address zero and $L$ the emitted command count.
The exact mean steps are $L-nd/2$. An input zero skips the
$d$ moves and the closing bracket. An input one executes
the full block and retests its opening bracket once. With
one half probability for each, the mean correction per input
is $-d/2$.

Let $A$ be the set of addresses written by setup. The exact
mean tape peak is
$$
\sum_{a\in A}w(a)
+\sum_{i=0}^{n-1}\sum_{j=0}^{i}
\frac{\binom{i}{j}}{2^{i+1}}w(jd+3+2i-u).
$$
A one at input $i$ sets its fresh read cell in block $j$,
where $j$ is the count of preceding ones. The other seven
bits are read onto an already set cell. The coordinates
charged by different reads on a run are distinct.

For a smaller control recurrence, store the distribution
of the control peak at each pair $(i,j)$ of consumed inputs
and ones. Initialize it with the deterministic setup peak.
At $(i,j)$ the read block starts at address $jd+3+2i-u$.
Its source index is the first read index plus $i(d+14)$.
Both buffers are empty. Compute the local peak for either bit
by pricing the six control fields along that block. A zero
skips the walk and a one crosses $d$ cells and retests on
the next block's fresh zero. Replace each incoming peak by
its maximum with that local peak and send half its mass to
$(i+1,j+x)$ for input bit $x$. At $i=n$, include the return
to the selected block's output atom and its print suffix.
The weighted mean of these final peaks plus the mean tape
peak and $w(n)$ gives the exact counted workspace.
