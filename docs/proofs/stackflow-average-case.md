# StackFlow average-case formulas

Let $b(z)=\max(1,\mathrm{bitlength}(z))$ and let $m$ be the
number of retained inputs. An internal diagram node costs two
steps: its rule pushes both children and selects the input stack,
then the input rule selects the child. A leaf and the halt
symbol cost two further steps. Start with probability one at the
root and propagate half of each internal node's incoming weight
along each child edge. If $V$ is the sum of incoming weights
over internal nodes, the exact mean steps are $2+2V$.

For workspace, assign symbol IDs in each stack's rule order,
starting at zero, as the interpreter does. A symbol with ID
$j$ costs $b(j)$ bits. Let $I$ be the mean initial sum of all
stack widths. Each fixed symbol contributes its width and
each input slot contributes half the sum of its two widths.
In particular, the identifiers are local to a stack even
when two stacks use the same printed name.

To price the stack peak, follow the diagram with a running
difference $d$ from the initial sum and a running maximum
$h$, both initially zero. At an internal node let $w$ be
the width of its symbol on the selected continuation stack,
and $w_0,w_1$ the widths of its children on stacks 1 and 2.
Update
$$d'=d-w+w_0+w_1,\qquad h'=\max(h,d').$$
Neither child push discards the prior stack. The route for
input bit $a$ continues with difference $d'-q_a$, where
$q_a$ is that bit's symbol width on the read stack. Both
successors have equal probability since the read stack's
top input is fresh. The unchosen child remains in the sum.
At a leaf the output is written directly, and the remaining
pops can only reduce the sum, so return $h$.

The exact mean stack peak is $I+\mathbb E[h]$. Each row's
peak is its own initial width plus its peak difference, so
linearity of expectation applies even when the two terms are
correlated. The stacks change on every row. For a nonconstant,
add $b(m+2)$ for the next-stack component, whose greatest
index is the zero-based halt stack at $m+2$. The constant's
next stack changes from zero to absent and costs one bit.
There is no runtime input cursor or written output flag.

Thus either constant takes two steps and writes $n+3$ bits:
the $n$ disposable output-stack inputs, two fixed symbols
and the one-bit next-stack component.
