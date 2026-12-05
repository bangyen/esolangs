# Decleq average-case formulas

Choose a valid binary row uniformly. Let $B$ be the initial
sign-magnitude memory size, plus the bit lengths of the image
length and input count $n$. Those last two terms are the written
cursor peaks on every row. Use the layout actually emitted by
the generator's source-length race.

A constant takes $n+3$ steps and $B+6$ written bits on every row.
A decision tree with $r$ retained inputs uses $B+5n+5$ written
bits on every row. These are the constant and normalization
peaks in the [resource proof](decleq-size.md#commands-and-written-bits).

For tree steps, give each print gadget cost three, including
the jump and terminal decrement. At an unconditional jump add
one to the target's cost. At a selector branch take one plus
the mean of the zero target and the fall-through costs. Selectors
occur in increasing input order on every path, making the next
tested bit fair even on paths entering a shared node. The mean
is the root cost plus $1+n+47(r+1)+46$ for entry, reads and
normalization. The same recurrence works with either tree
emission order.

For a packed image write $G$ for the number of groups, $P$
for the words per page and $L$ for the word width. Let
$h=\log_2 G$, $p=\log_2 P$, $k=\log_2 L$ and $r=h+p+k$.
The mean step count is
$$
n+8+\begin{cases}1&h=0\\2&h>0\end{cases}
+\frac{5h}{2}+p+k+\frac{P+L-2}{2}.
$$
Each heap level loads a child and tests a bit, with one extra
decrement on a one. The root or page load takes one command
without a heap and two with it. The word load takes two.
There are $p+k$ lower guards and the decrements count the
page index and window offset, each uniform. Entry and reads
take $1+n$ commands. Patching, testing, printing, jumping
and the terminal decrement take five.

For memory, index groups by physical order $j=0,\ldots,G-1$.
Let $H_j$ be the sum of the heap patch gains for that physical
group, as in the resource proof. Write $g(x)=\operatorname{bitlength}(x)-1$
for positive addresses. For a word at address $a$ with literal $v$,
put $F_a=g(a+1)+5[G=P=1\text{ and }r<n]$. Then mean peak
written bits are
$$
B+1+5r+
\frac{1}{GP}\sum_{j=0}^{G-1}\sum_{a\text{ in page }j}
\left[
H_j+g(a)+\frac1L\sum_{t=0}^{L-1}
\max\{F_a,g(v-1-t)+g(v-2-t)+1\}
\right].
$$
Uniform selector bits choose each physical word and offset with
equal probability. The fetch and output stages retain the same
heap and payload patches. The offset subtracts $t$ from both
live dictionary addresses in the output stage. A single word
with ignored reads retains the extra scratch byte at fetch.
Thus the per-row peak comparison in the resource proof applies
at the selected offset. The inner sum can also group consecutive
offsets between address bit-length changes.
