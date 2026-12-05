# Whitespace average-case formulas

Let $n$ be the physical input count, $m$ the essential input count,
and $b(x)=\max(1,\mathrm{bitlength}(x))$. Each input is a digit
followed by a newline. A constant takes $2n+3$ steps and writes
$$3+b(2n+3)+b(2n)+2(1-2^{-n})$$
bits on average. Its stack peak is two bits, END writes one bit,
and its single heap address holds a one if any read is one.

For a nonconstant program let $s$ indicate positional indexing
rather than popcount indexing, and let $c=[m\ge2]$ indicate a shared
reader. Each essential read takes seven commands, two more for
squaring in positional mode, and three more for call, mark and
return when shared. Ignored reads take two commands. Initialization
and output take seven together. The mean steps are
$$7+2(n-m)+m(7+2s+3c).$$

Let $B$ be the packed table's width. Before essential read $j$,
let $Q_j$ be the address used by that read, after any squaring.
The mean exponent $e_j=\mathbb E[\log_2 Q_j]$ is $2^{j-1}-1$
in positional mode and $(j-1)/2$ in popcount mode. These follow
from doubling the preceding binary prefix or summing its bits,
respectively. In either mode $\Pr(Q_m=1)=2^{-(m-1)}$.

At essential read $j$, the stack peaks at
$B+\max(2b(Q_j),b(Q_j)+2)$. The peak comes from duplicating the
address or stacking the retrieved bit and literal one above it.
Squaring's input duplication is covered since the address is
at least the incoming power. The addresses are nondecreasing.
An ignored read adds one bit to the live power and table widths,
and the live power has width at most $b(Q_m)+1$. Output pushes
a two-bit divisor above a quotient at most as wide as the table.
Thus the exact mean operand peak is
$$B+2(1+e_m)+2^{-(m-1)}.$$

Every essential one adds a permanent heap entry of width
$b(Q_j)+1$. The next read after a one uses a strictly larger
address, and further zero reads at that address add nothing.
The mean final width from essential entries is
$\tfrac12\sum_{j=1}^m(2+e_j)$. Ignored reads instead use address
zero. Let $t$ be the physical position of the last essential one,
or a sentinel before all reads if there is none. Let $g(t)$ count
ignored reads after $t$, plus one if any precede $t$. The extra
two bits at address zero can raise the heap peak only when the
essential entries have reached their final width. Earlier they
are short by at least two bits. At and after $t$, address zero
can be one from the latest ignored read before $t$ or any after
it. These $g(t)$ bits are fair and independent of $t$.

The mean heap peak is therefore
$$\tfrac12\sum_{j=1}^m(2+e_j)+
2\sum_t\Pr(t)(1-2^{-g(t)}).$$
For essential read $j$, its position has probability
$2^{-(m-j+1)}$ of being $t$. The sentinel has probability $2^{-m}$.

Add the operand and heap means to $1+b(2n)+b(K-c)+R$ for exact
mean workspace. Here $K$ is the parsed instruction count.
The cursor reaches $K$ inline and $K-1$ with the shared reader,
whose last instruction is return. The return-stack peak $R$ is
zero inline and the width of the last call's return address
(the call's zero-based index plus one) when shared.
