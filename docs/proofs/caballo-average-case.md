# Caballo average-case formulas

Let $n$ be the input count and
$b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
A constant answer $a$ takes $n+a+1$ steps and has mean written
workspace $26+b(n+a)+n+a2^{1-n}$ bits. For the distribution term, let
$J$ be the last one position, or zero if absent. The initial
signed distribution has width $J+1$, with
$\mathbb E[J]=n-1+2^{-n}$. For constant zero it is written only
when $J>0$. For constant one the final increment always writes
it and the peak is $1+\max(J,1)$. The sole sequence frame and
the stop flag supply the other bits.

For a nonconstant, let $f$ indicate complement emission and
let $p$ be the fraction of ones in the emitted tree's table.
For any emitted subtree define $E$ as its command count on
an empty distribution and $M$ as its mean count on a live
input suffix. These exclude the sequence's completion step.
Use the following recurrence, with subscripts for children.

| Subtree | $E$ | $M$ |
| --- | ---: | ---: |
| Live leaf with $h$ inputs left | $h$ | $h$ |
| Equal children, keep one | $1+E_0$ | $1+M_0$ |
| Only child one can be live | $2+E_1$ | $2+(E_1+M_1)/2$ |
| Only child zero can be live | $1+E_0$ | $7+(E_0+M_0)/2$ |
| Both children can be live | $1$ | $12+(E_0+E_1+M_0+M_1)/2$ |

An empty distribution skips a whole group in one step. A live
zero selector enters its sum and completes both branches for
seven steps. A live split runs both selector branches, but exactly
one child receives a live distribution. Its twelve overhead
steps include group entry and both sequence completions.
The outer sum, the fallback branch and the final selector give
exact mean steps $n+5+f+M_{\rm root}+(4+f)p$.

For nonconstant workspace, apply a structural recurrence to the
parsed sequence tree. Start with the input stack of independent
fair bits at weight one, stripping its trailing zeros. A pop
removes the top, a decrement drops the entry on zero and
otherwise decrements the top and strips trailing zeros. The
increment raises the top, the literal one is identity, and
negation reverses the weights. After a map or an addition,
combine equal stacks and drop zero weights.

For a sequence with position $i$, charge its `seq` frame
with width $24+b(\mathrm{id})+b(i)$. Enter a live
sum by advancing its parent position and adding a sum frame
and a child frame at position zero. The sum frame costs 24 bits
plus the widths of all child IDs, the next branch index, the
saved incoming distribution and the accumulated result. Execute
each child from that same saved distribution. At child completion
add its output to the accumulator and either start the next
child or resume the parent with the sum. An empty sum advances
only its parent frame. These updates give the boundary sequence
without charging formatting characters.

At each boundary take the sum of frame widths and separately
the distribution width $\sum_{(s,w)}(b(w)+\sum_{x\in s}b(x))$.
Take their maxima $P$ and $H$ including entry, and let $W$
indicate a change from the initial distribution. The exact mean
workspace is $1+\mathbb E[P+WH]$. For evaluation, condition
first on $J$ with probabilities $2^{-n}$ at zero and
$2^{-(n-j+1)}$ at positive $j$. Keep the earlier bits fair.
Expand on an unresolved bit when a decrement test or stack
comparison needs it, and average the branches. Equivalently,
the recurrence can be evaluated for each concrete prefix under
that conditioning. The input is loaded before the first snapshot
and the halt contributes one flag bit.
