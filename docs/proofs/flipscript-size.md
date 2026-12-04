# Flipscript's worst-case source size

Let $W(n)$ be the maximum emitted length and $T=2^n$. The exact maxima
at one through nine inputs are 64, 114, 197, 303, 517, 367, 450, 625 and
940 characters. For $10\le n\le62$, with $G=2^{n-9}$ banks,

$$
W(n)=1190+24(n-10)+206(G-2)+\operatorname{digits}(G)-1.
$$

Above 62 inputs, groups of exactly addressed banks attain the swept lookup
price below. The source size is linear in $T$ at every arity.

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

The generator races the diagram against a lookup for six or more inputs.
The lookup reads every physical input and uses at least six positions,
including every essential one. For $r$ retained bits let $g=\min(r,9)$.
The high $r-g$ bits select a bank. Of the $g$ low bits, the first $g-4$
give $y$. Dividing $y$ by three gives a word index and a remainder.
The last four bits give an offset $b$. Repeated squaring and multiplication
by $1+x$ on input bit $x$ compute $2^b$. Multiplying by the remainder's
factor $1,2^{16},2^{32}$ selects the bit within a 48-bit word.

Flag $i$ equals one when the word index is at most $i$. For a power of
two $m$ covering all indices, the decoder forms $s=\text{index}+m-1-i$.
It computes $1+((s\bmod m)-s)/m$. In the left-to-right word expression,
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
Dropping a zero difference or a zero final literal only shortens the line.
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

For $6\le n\le15$, `packed_witness` and direct generation check the
diagram is at least as long. From 16 through 62, at each depth $h=0$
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

## Swept lookup

For $n\ge63$ let $h=n-60$, $G=2^h$ and $B=2^{51}$. Read the first
60 inputs into the direct decoder. Group $q$ contains the rows congruent
to $q$ modulo $G$. Its $B$ banks can therefore use the same decoded
prefix throughout the run. The longest skips over a group are $2B+7$
and $2B+8$. These and every within-group jump are exact binary64 integers.

Visit groups in bit-reversed suffix order. Adjacent groups differ in the
first unread bit. Their parents differ in the next bit, and so on. Emit
each parent just after its two children. Forward pass $j$ reads suffix
bit $j$ into Q. On pass one each group looks up its prefix and writes
the result to U or V according to its side. Subsequent passes skip its
banks. Reverse passes skip every bank and leave the registers alone.

A height-$j$ node has $j-1$ one-shot timers. Each early forward pass
consumes one timer and skips the node body. On pass $j$ its two children
have supplied U and V. The left-to-right expression `V-U*Q+U` selects
the appropriate one. A nonroot node initializes a local decay with
budget one plus the selected bit and executes it once. On the next pass
it clears Z and the remaining budget sets Z exactly when the saved bit
was one. It writes Z to the parent register for its side, then expires.
Thus the root outputs the selected row on pass $h$. Each input is read once.

Write $d(x)$ for decimal width and
$C=206B+86+d(2B+7)+d(2B+8)$ for a widest group. Then

$$
W(n)=1947+57+GC+162(G-2)+83+36(G-h-1).
$$

The decoder costs 1,947 characters and the sweep framing costs 57.
Each group contributes its banks and two skips. Each of the $G-2$
nonroot nodes costs 162 before timers, and the root costs 83. Each
timer costs 36 and there are $\sum_{j=1}^h(j-1)G/2^j=G-h-1$.
A direct lookup with at most 62 retained bits costs at most
$W(62)+12(n-62)$ by the discarded-read count above. This is smaller
at 63 inputs and the swept price grows by more than 12 per input.
Racing an eligible diagram can only shorten the result.

To attain the price, split a row into a 56-bit tag $a$, a seven-bit
selector $i$ and the extra $n-63$ bits. In each group, reserve the
last three rows of every aligned 16-row block. Set them to `110` in
even full words and `111` in odd or short words. This attains the
198-character word lines as above. On free rows use bit $i$ of $a$
for $i<56$, one for $i=56$, and zero otherwise. XOR this value with
the parity of the extra bits. Selectors 0 through 103 are always free
because the low four bits of the 60-bit prefix are $\lfloor i/8\rfloor$.

With the extra bits zero the selectors distinguish $2^{56}$ different
nonconstant subtables at depth 56. Their two lines per node already
exceed the diagram cutoff. All tag bits matter by their selector.
With $a=1$, selector zero differs from every one-bit selector.
Every extra bit flips a free row. Thus projection retains all inputs
and the generator emits the widest swept lookup at every $n\ge63$.

For the command count each group costs eight steps on the first pass,
three on each later forward pass and two on each return. At level $j$
put $t=j-1$. Across $h$ forward passes, the node reaches timer bodies
$ht-t(t-1)/2$ times, in addition to $h(2+t)$ timer tests and framing
steps. Its other forward steps total $t+3$ at the root and
$t+11+2(h-j-1)$ elsewhere. Each return visits all $6+2t$ root lines
or $10+2t$ nonroot lines. Summing over $G/2^j$ nodes per level and
adding the decoder and turns gives `sweep_steps`. The swept witness
attains this count. A direct decoder with discarded reads or a diagram
executes only $O(n)$ steps, at most $n+183$ or $2n+3$, respectively.

Each visited decay retains its source line index and one budget bit.
The run visits all decays, writes all decoder and reduction registers,
and reaches the last line and input cursors at halt. This gives the
written-state price in `workspace_terms`. There are $\Theta(G)$ counters,
a constant fraction at indices requiring $\Theta(n)$ bits each. Both
worst-case steps and written workspace therefore grow as $\Theta(nT)$.
At 63 inputs the witness has 3,710,966,092,953,292,851 characters.
Native execution with indexed bank lines reaches 611 commands and
4,220 written bits. On the original counterexample it now prints zero
at row 1,024. Reduced-width controls compare every indexed line with
the materialized source.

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
in every count. Substituting all $a_j$ gives `_jump_ceiling`.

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

## Best-case bounds

Constant zero minimizes source at $\min(14n+20,12n+273)$ characters.
Its diagram wins through 126 inputs, its six-selector lookup thereafter.
Constant one keeps the diagram through 137 inputs and attains the minima
of $n+2$ executed lines and
$96+\operatorname{bitlength}(n+2)+\operatorname{bitlength}(2n)$ written
bits throughout that range.

The constant diagram has a start, $n$ copies of `num X = input` and
one literal output. Counting newlines gives $14n+20$. Every other
diagram contains at least these lengths along a path, since each
physical read has its own line and both outputs have the same width.

A direct lookup has one input line of at least eleven characters per
physical bit. After these reads and their newlines are charged, the
six-selector zero lookup has 273 characters left. Its two Y bits
require one accumulation line, its four divisor bits use two update
lines apiece, and the decoder needs the remainder, three P entries,
at least one flag, a word assignment and the output tail. Every direct
lookup has at least two Y bits, the same divisor and tail, and a word
line at least as long as `num W=0`. Extra flags only increase the
source; larger flag moduli never shorten the first flag's operands.
For six retained positions the zero word meets every floor and each
ignored input adds exactly twelve characters. Below six inputs only
the diagram is eligible. At $n\ge63$ the swept layout has at least
$2^{n-9}$ word lines, already exceeding $12n+273$ in characters.

For constant one the six-selector word line is 22 characters longer,
giving $12n+295$ for its direct candidate. Comparing with $14n+20$
gives the 137-input cutoff. The diagram executes each line once.
Every complete run executes a start, $n$ reads and an output.
Every image has at least $n+2$ lines: the swept layout can reuse a
suffix read but its word lines alone exceed this floor. Forward exit
and the generated stop both take the line cursor to the image length.
One named binary64 input variable costs 96 bits, and the canonical
newline-delimited input advances the cursor to $2n$. The constant
diagram writes just that variable and the two cursors. For $138\le n\le2^{52}-33$ the minimum execution is $n+3$.
Both constants lose their diagram race from 138 onward. Every nonconstant
diagram executes the root jump, and every packed layout executes a
divisor update in addition to the start, reads and output.

Take the OR of the first 63 inputs. Its diagram has 63 read/jump
pairs, a zero run with $n-63$ reads, and a one run with $n-1$ reads.
Including the start, two outputs and stop gives $2n+66$ lines, within
the generator's $2^{53}$ limit throughout this range. All 63 selectors
are essential. Even charging 64 characters per line (two jump operands
of at most 16 digits each) gives less than $2^{n-9}$ characters at
138 and thereafter, so the generator accepts the diagram before the
swept lookup. With the first input one, the root jump goes straight
to the one run. Its output is the last line and needs no stop.
At 138 inputs the 4,706-character diagram executes 141 lines.

For $n\ge2^{52}-1$ the minimum execution is $n+24$. Take a deepest
nonconstant node, at depth $d$. Its two constant children differ, so
both answer runs owe at least $n-d-1$ reads. Its path contains at least
$d+1$ read/jump pairs. Counting the start, stop and two outputs gives
at least $2n+4$ lines, above the exact-address limit. The six-selector constant-zero
lookup executes its whole straight-line image. Beyond the start, reads
and output it executes at least one selector accumulation, the divisor
initialization and eight divisor updates, six remainder and power-table
setup lines, three flag lines, one word assignment and two extraction
lines. These 22 extra lines are mandatory in every direct layout.
A swept layout executes the 60-selector setup with ten three-line
flags before its first group, already exceeding the direct overhead.
Put $N=2^{52}$. At $n=N-32$ use the OR of the first 60 inputs:
its $2n+63$ lines fit. Its two draining runs cost at most $28n$
characters, with fewer than 10,000 more for the 60 read/jump pairs
and framing. The direct lookup costs at least $12(n-60)+42\cdot2^{51}$:
apart from the first bank, each all-one bank emits
`num W=281470681743360*M+4294967295`, a return and two separators.
The first bank costs six characters more. The diagram wins and
executes $n+3$ lines when the first bit is one.

For $N-31\le n\le N-2$, every compact enough nonconstant diagram
loses the source race. Let $h$ count nodes outside a deepest path,
and let $e_0,e_1$ be the earliest depths with a constant child of
each value. Its exact line count is
$2n+4+2h+(d-e_0)+(d-e_1)$. Put $e=\min(e_0,e_1)$. Every essential
level before $e$ has a node with distinct nonconstant children, hence
an extra node at the next level. With $r$ essential inputs this gives
$r\le h+d-e+1$. The line count is therefore at least $2n+3+r+h$.
The address limit forces $r+h\le59$ throughout this interval.

Every such diagram costs at least $25n-1$ characters: a read/jump pair
costs at least 25 with separators, and two draining reads cost 28.
The deepest path and its two answer tails alone supply $d+1$ pairs
and at least $2(n-d-1)$ draining reads. For $r\le57$ the direct
lookup costs at most $12n+4000+206\cdot2^{48}$, strictly less.
Here 4000 covers the fixed decoder and retained setup by the bank
price above, including padding to six selectors.

For $r=58,59$ there is at most one node outside the deepest path.
After projection, at most four prefixes reach a nonconstant bank:
at an essential level with a single node and a single node on the
next level, its children differ, so at most one is nonconstant.
Branching into two live children can therefore occur only at the extra
node's level or immediately before it. Ignored levels can be fixed to
zero in the projection. Consequently all but at most four banks cost
at most 42 characters each (constant zero is shorter). The direct
length is at most $12n+4000+42\cdot2^{50}+4\cdot206<25n-1$.
Thus only packed programs are emitted from $N-31$ onward, giving
$n+24$ steps there and completing the execution minimum.

Write $b$ for bit length. Whenever a packed image wins, every direct
run writes X, Y, D, R, P0, P1, P2, W and at least one flag. These
persist through halt and cost at least $9\cdot96+24=888$ bits including
the three extra name bytes. A swept run writes all of these during
setup and its first bank. Its root stop sets the cursor to the image
length, as does falling off the direct image. Each direct image has
at least $n+24$ lines by the executed-line count (all jumps are forward);
the swept image has at least $2^{n-9}$ word lines. Thus from 138 inputs
the exact minimum among emitted packed programs is
$$888+b(n+24)+b(2n).$$
Constant zero attains it with a six-selector straight-line decoder.
This gives the global workspace minimum for every $n\ge2^{52}-31$.

For $138\le n\le2^{52}-33$ the global minimum is between
$$96+b(2n+4)+b(2n)\quad\text{and}\quad96+b(2n+66)+b(2n).$$
Every eligible diagram is nonconstant, needs at least $2n+4$ lines by
the deepest-node argument, and writes X. The 63-input OR attains the
upper bound; the packed floor exceeds it since $2n+66<4(n+24)$.
Hence the lower bound is exact whenever the two line counts have
the same bit length. Otherwise just one bit separates them.
Native runs at 138 and 1,000 inputs give 114 and 119 bits for the
OR diagram and 905 and 910 for the constant-zero decoder.

At $n=2^{52}-32$ the 60-selector witness also attains the deepest-node
workspace floor: its line count is $2^{53}-1$, the same bit width as
$2n+4$. The one-bit cases have the following exact rule.
Within $138\le n\le2^{52}-33$, the two line widths differ precisely
at $n=2^j-t$, $8\le j\le52$, $3\le t\le33$. Use the lower price if
$2t-4\ge j+8$ and the upper price otherwise. At 246 and 247 inputs
the native minima are 114 and 115 bits.

To attain the lower width a diagram must have fewer than $2^{j+1}$
lines. The essential-input bound above then gives $r+h\le K=2t-4$.
If $K\ge j+8$, use the OR of the first $r=j+8$ inputs. Its $2n+r+3$
lines fit. Its diagram beats the direct candidate throughout this
finite comparison. Otherwise every candidate under the line ceiling
loses the source race. An essential level can double the number of
live projected prefixes only if that level or the next has multiple
nodes. There are at most $h$ such multiple-node levels, hence at most
$4^h$ nonconstant banks. Ignored levels are fixed during projection.
The 63-selector OR already attains the upper width.

The arithmetic below reproduces both length comparisons without large
truth tables. For each $(j,t)$ use the decoder setup for
$k=\max(6,r)$ retained bits and charge $12(n-k)$ for ignored reads.
Use the ordinary framing and extraction lines. Put $g=\min(9,k)$ and
$G=2^{k-g}$. For the OR, price $G-1$ all-one banks and one bank with
only its first bit zero. Price the diagram's jumps at lines $2i+2$
for $0\le i<r$: the zero child is the next line, including at the
last node, and the one child is line $n+r+3+i$. Its two answer runs
have $2n-r-1$ reads in total. Over $K\ge j+8$ the least packed
length minus diagram length is 1,947 characters at $(8,10)$.

For $K<j+8$, take each $1\le r\le K$. Charge the maximum word-line
width (29, 54, 103 or 198 for $g=6,7,8,9$) for
$\min(G,4^{K-r})$ banks and the all-one word-line width for the rest.
For padded selectors $k=6$ there is only one bank. Include the return
and separators as usual. The smallest difference between $25n-1$ and
this packed upper bound is 253 characters at $(9,10)$, over the same
45 exponents and 31 offsets. This excludes every diagram with the
lower cursor width in those cases.
