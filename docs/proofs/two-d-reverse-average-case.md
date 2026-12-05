# 2D-Reverse average-case formulas

Let $n$ be the input count and
$b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
For a constant answer $a$, the mean is $2n+3+a$ steps and
$$b(2n+1+a)+b(n)+5+
\tfrac12\sum_{i=0}^{n-1}(b(i)+3)+a(b(n)+3)$$
written bits. The input row writes a one to cell $(i,0)$ on
half the rows, and a constant one adds a one at $(n,0)$.
The first memory grows monotonically; the second and the
heading stay unchanged. The dump writes one bit.

For a lookup let $S_0$ be the step count on the all-zero row,
$v$ the number of vertical inputs, and $p$ the fraction of one
outputs. Its exact mean is
$$S_0-(2^v-1)+3(p-f(0)).$$
Both horizontal arms have equal length. A vertical input of
weight $w$ takes $2w$ extra steps on zero, for the down and up
columns. The one-output exit adds three steps over the zero
exit. The all-zero path cost $S_0$ is given by the traversal
below with every input fixed to zero.

For diagram steps and both layouts' workspace, walk the padded
grid symbolically. Skip the common $2n+1$ commands for the start,
setters and eastward memory moves. Initialize memory 1 with
$(B_i,0)$ at $(i,0)$ for independent fair bits $B_i$ and its
pointer at $(n,0)$. The prefix's memory width peaks there and
its pointer widths peak at the next program cell.

Each symbolic cell is constant or has two values indexed by one
input bit. Increments and rotations act on both possible values;
swaps exchange whole cells. Memory moves and mirrors are
deterministic along a path. At `X` test whether the current
cell is zero, and at `x` whether its horizontal coordinate
is nonzero. If the mirror choice differs for the two values of
an unfixed bit, split into two equally weighted paths and fix
that bit in each. Stop at `@`, charging the halt and dump.
The mean steps are the weighted sum of the path lengths including
the common prefix. A path fixing $k$ inputs has weight $2^{-k}$.

For either memory at each boundary, sum the widths of its nonzero
entries. At address $(i,j)$ with value $(h,v)$ the cost is
$b(i)+b(j)+b(h)+b(v)$, or zero if the cell is zero. Each entry
therefore contributes a function of at most one input. Add the
functions and take their pointwise maximum across boundaries
to get the memory peak. These operations can use ordered decision
diagrams with integer leaves, splitting at the earliest unfixed
input in either operand and merging equal children. At a terminal
path, average each peak over its free inputs. A memory that never
changes has cost zero, since it began empty.

Also take the maximum sum of coordinate widths for the program
pointer and, separately, for the two memory pointers together.
Count the heading's maximum width only on paths that turn. Add
one for the printed flag. Weight the resulting workspace by the
terminal path probabilities and sum. Source setters use no
runtime input cursor.
