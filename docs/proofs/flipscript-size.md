# Flipscript worst-case source size

Let $W(n)$ be the maximum emitted length and $T=2^n$. The priced maxima
at one through nine inputs are 64, 114, 197, 303, 296, 367, 450, 625 and
940 characters. At five inputs the packed lookup holds one 32-bit word,
at most ten decimal digits, which prices it at 296. For $10\le n\le57$, with $G=2^{n-9}$ banks,

$$
W(n)=1190+24(n-10)+206(G-2)+\operatorname{digits}(G)-1.
$$

These figures price each program written out, a read as `num X = input`. The
generator now loops repeated lines, drops those spaces, spends one line a word
flag and races counts and walks, which only shorten it, so they are upper bounds.

Above 57 retained inputs a Gray-order scan ships, bounded by $256T$ below. The
source size is linear in $T$ at every arity.

## Beyond binary64 addressing

For a 63-input counterexample to the original diagram, split the row into a 56-bit prefix $a$
and a seven-bit suffix. Use the suffix to index the 128-bit word
$2^{62}+a$, most significant bit first. All $2^{56}$ words are distinct
and nonconstant, so the diagram starts with a complete breadth-first tree.
Node $i$ (root zero) reads at line $2i+1$ and jumps at $2i+2$, counting
from zero. Its children require offsets $2i+1$ and $2i+3$. At the first
node of depth 52, input one requires $2^{53}+1$; the emitted
`jump X*2+9007199254740991` moves $2^{53}$ lines and misses the read.
A native replay supplying lines on demand printed one for row 1,024,
whose suffix is zero and whose answer is zero. The same layout rule
matched every emitted line of the 9- and 14-input controls.

A universal linear command bound is impossible at unbounded arity.
A finite binary64 jump moves fewer than $J=2^{1024}$ lines. In $s$
commands the interpreter can inspect only $2Js+1$ line positions around
the start. Its commands cannot observe the absolute start index. Each
position takes at most $B=4001\cdot21$ bits to describe: 4,000 Unicode
characters with padding and markers for an absent or overlong line.
Longer lines error if visited. Thus these programs compute at most
$2^{B(2Js+1)}$ different tables within $s$ commands. Supporting all
$2^{2^n}$ tables requires $s\ge(2^n/B-1)/(2J)$ in the worst case.
At $n=1053$ this already exceeds $2n+3$, and doubling the table at
each further input preserves the inequality. The generator now admits a nonconstant diagram only when
its entire line range fits the exact integer range.

## Packed lookup

The generator races the diagram against a lookup for five or more essential
inputs.
The lookup reads every physical input and uses the essential ones, five or
more. For $r$ retained bits let $g=\min(r,9)$.
The high $r-g$ bits select a bank. Of the $g$ low bits, the first $g-4$
give $y$. Dividing $y$ by three gives a word index and a remainder.
The last four bits give an offset $b$. Repeated squaring and multiplication
by $1+x$ on input bit $x$ compute $2^b$. Multiplying by the remainder's
factor $1,2^{16},2^{32}$ selects the bit within a 48-bit word.

Flag $i$ is one when the word index is at most $i$, or minus one in the
later half, whose terms are negated to match. Each is one line: of $-x$,
`x%c-x/c` is $\lfloor x/c\rfloor$, 0 or 1 as $x<2c$, for $x$ what the index
is short of the last, or in the later half the index. In the left-to-right word expression,
multiplication by zero discards earlier differences. Subsequent differences
telescope to the selected word after adding the last literal. Every partial
sum is a word or a difference of two words and fits binary64 exactly.
Power-of-two division preserves the selected bit, which the decoder floors
and reduces modulo two.

Two unused lines, one on either side of the banks, make the entry and
return distances $2(H+1)$ and $2(G-H)$. Here $0\le H<G\le2^{53}$.
The guest computes the sum or difference first and then doubles it exactly.
The diagram may win only when its line differences are also exactly representable.

## Attaining the price

A bank uses 48-bit words and a final word of 16 or 32 bits. Differences
cost at most 15 decimal digits. Each signed term adds a sign, a multiplication
and a one-letter flag. A leading negative difference needs an extra
`0-` in place of an unsigned first term. At six inputs a negative first
difference has at most five digits, so a positive 15-digit difference wins.
A zero difference or a zero final literal only shortens the line.
Including `num W=`, the maximum word-line lengths at $g=6,7,8,9$ are
29, 54, 103 and 198. The full 512-row bank costs 206 with its return and
line separators. At ten inputs the fixed text and two banks cost 1,190.
Each additional high input adds 24 characters and the bank count literal
grows by its decimal width. Dropping a retained input saves at least the
12 characters needed for its discarded read, including across the first
bank boundary. Hence full support maximizes this ceiling for $n\ge6$.

In each bank use high bits `011` and `111` on alternating full words,
and `111` on the short word. Adjacent full words differ by more than
$3\cdot2^{45}>10^{14}$, and the final difference is at least
$3\cdot2^{45}-(2^{32}-1)>10^{14}$. The short literal
has its full decimal width. This attains every word-line maximum.
Only the last three positions of any aligned 16 rows can be reserved.
Encode the aligned 128-row block number in its first free positions.
There are 104 free positions and at most 55 tag bits. Make the first
block's weight odd with a spare bit. Each block is nonconstant, the tags
distinguish all blocks, and odd weight forces every suffix input to matter.

For $6\le n\le15$, `packed_witness` and direct generation checked the
diagram is at least as long, until 295b98eaf. From 16 through 57, at each depth $h=0$
through $n-7$ the $P=2^h$ distinct nonconstant nodes each cost at least
24 characters plus the decimal width of their zero offset. Counting
backwards, those offsets are at least $1,3,\ldots,2P-1$. The sum across
these depths exceeds the packed price throughout this finite interval
(27,328 versus 27,292 at 16). The same table therefore attains the race.

Every packed path runs the decoder and one word line. Each discarded read
costs one command. The full-support witness realizes the longest path,
which exceeds the diagram's $2n+3$ commands throughout this range. At
halt the line and input cursors reach $R$ and $2n$. Each one-letter
numeric variable costs 96 bits, and the three indexed names cost an extra
byte each. Packed paths reach halt with all their variables live.

## Gray scan

Above 57 retained inputs the bank and word index, one number, is not exact
in binary64, and
the generator scans the rows instead. Each retained input is stored
inverted in a match flag, and tail $j$ is the product of the flags from
$j$ up, so the first tail is one exactly when the row under the scan is
the input row. Rows come in Gray order: a step that changes bit $c$
toggles one flag and refreshes the $c+1$ tails below it. Three more
lines a row stop, or print the row's answer, on the first tail. No jump
is emitted, and each input is read once.

Bit $c$ changes on $T/2^{c+1}$ rows, so a row costs one toggle and two
refreshes on average beside its three fixed lines: six commands and
about 104 characters with one-letter name suffixes. A suffix gains a
letter only from index 26, on a $2^{-26}$ share of the rows. Then
$256T$ characters and $6T+3n+4$ commands bound this at every $n\ge58$;
neither is claimed attained. A diagram no longer than the scan ships
instead. The $2n+1$ flags and tails are the written state.
[Reduced-range run](../../src/esolangs/languages/flipscript/tests/test_sweeps.py)

## Counting the emitted jumps

The remaining estimates describe the standalone diagram's text.

At height $j$ there are at most $a_j=\min(2^{n-j},2^{2^j}-2)$ distinct
nonconstant nodes. Write $a_0=0$. The constant read runs and outputs use
at most $s_0=2n+1$ lines. Put $s_j=s_{j-1}+2a_j$ and let $d_j$ be the
decimal width of $s_j$. The initial line, terminal reads, two outputs and
stop cost at most $28(n-1)+37$ characters, including separators. A
constant table also fits this allowance for $n\ge2$.

Each node emits a read and a jump. When both children are newly encountered
internal nodes, they occupy consecutive entries in zero/one order, and the
jump is `jump X*2+z`. This costs 24 characters including the read and
both newlines, plus the digits of $z$. A different jump can cost at most
$d_{j-1}+1$ extra: both target lines are in the lower suffix, and reversed
targets add two characters. For actual counts $P,C$ on consecutive layers,
at most $\min(P,2P-C)$ parents need this allowance. Each internal child
first occurs under a first occurrence of its parent. All $C$ first visits
are therefore represented by the $2P$ emitted child slots.

Count the zero offsets backwards within a layer. The $k$th parent from its
end has $z\le s_{j-1}+2k$. At full capacity, summing these decimal widths
over all layers counts each odd number from $s_0+2$ to $s_n$ once.
At partial occupancy, the mean over the first $P$ offsets is at most
the full mean $b_j$. Thus charge $(24+b_j)P$ and the revisit allowance
above. Increasing $P$ by one can lose at most $d_j+1$ in the parent
layer. It gains more than that locally: $b_j>d_j-2$. Indeed the fraction
of offsets below any decimal cut $10^i$ is at most $10^i/s_j$, since
$s_{j-1}+2k\ge k s_j/a_j$. Summing over the cuts below or equal to $s_j$
loses fewer than $10/9$ digits on average. With the revisit count clipped
at zero outside feasible profiles, the total charge is nondecreasing
in every count. Substituting all $a_j$ gives the ceiling.

## Tables approaching the ceiling

Choose the largest height $h$ where all $c=2^L-2$ nonconstant masks fit,
with $L=2^h$ and $p=2^{n-h-1}$ parent positions. Then $c\le2p$ and
$p<(c+2)^2-2$. Since $p$ and $(c+2)^2$ are powers of two,
$p\le(c+2)^2/2$. Hence $L=\Theta(n)$ and $p=T/(2L)=\Theta(T/n)$.

List the masks in numerical order. If $c>p$, make $c-p$ consecutive
pairs of fresh masks, then pair each remaining fresh mask with rank zero.
Here $c=2p-2$, so only two jumps need wide differences. If $c\le p$,
start with $(0,1)$ followed by $(i,0)$ for $2\le i<c$. Fill the
remaining positions with pairs of positive ranks in decreasing order of
their absolute difference, taking both orientations. There are enough
pairs at distance at least $\lfloor c/8\rfloor$: the positive ranks alone
supply $(c-1-g)(c-g)$ ordered pairs at distance at least $g$, which exceeds
$(c+2)^2/2$ for $g=\lfloor c/8\rfloor$ and $c\ge254$. Concatenate the
paired masks. All $p$ pairs are distinct, so every higher position is
distinct. Every mask is present, so every lower layer is complete.

For any layer of $P$ parents, the zero offsets from its end are at least
$2k-1$, $1\le k\le P$. Their total digit count is at least
$P\log_{10}P-O(P)$ by summing $\log_{10}k$. From the root through the
$p$ pairs the layer sizes are $1,2,4,\ldots,p$ and the whole diagram has
$O(p)$ lines. Summing either the lower or upper digit charges gives
$2p\log_{10}p+O(p)$, since $\sum_{i\ge0}(i+1)/2^i$ converges.

Above the $p$ pairs both children are fresh. At the pairs themselves the
long differences contribute $\min(p,2p-c)\log_{10}c+O(p)$ digits in both
the ceiling and the witness. For $c\le p$ the initial rank differences
$1,2,\ldots,c-1$ lose only $O(c)$ against their widest spelling, and the
remaining differences are at least $\lfloor c/8\rfloor$. At height $h$,
zero offsets contribute $c\log_{10}c+O(c)$. Put $m=2^{L/2}-2$.
The complete layer contains every ordered pair of the $m$ internal
children. At each positive rank distance $i$ there are $2(m-i)$ pairs.
Their differences of $2i$ collectively lose only $O(m^2)$ digits against
width $\log_{10}m$, because $\sum_{i=1}^m\log(m/i)=O(m)$. The $O(m)$
diagonals and terminal pairs also fit this error. Thus the layer adds
another $\tfrac12 c\log_{10}c+O(c)$ difference digits. All lower layers
together use $O(m)$ nodes and $O(m\log c)=O(p)$ characters. Fixed syntax
and terminal reads cost $O(p)$. These estimates apply to the witness and
the ceiling, proving the additive gap.

Writing $D(n)$ for the standalone diagram maximum, $r=c/p$ and $u=(\log_2 p)/L$ gives the normalized result

$$
\frac{D(n)}{T}=\log_{10}2\left(u+\tfrac12\min(1,2-r)+\tfrac34r\right)+O(1/n).
$$

Along any subsequence where $r$ tends to a positive limit, $u\to1$.
When $r\to0$, every limit of $u$ lies in $[1,2]$. The lower endpoint
for $D/T$ is attained in the limit with $p=2^{L+\lfloor\sqrt L\rfloor}$,
and the upper with $p=2^{L-1}$. The exact finite maximum above 20
inputs of the diagram alone remains open. At 21 inputs its emitted witness has 6,370,395
characters against a ceiling of 6,573,083. At 22 the figures are
10,668,282 and 10,964,027.
