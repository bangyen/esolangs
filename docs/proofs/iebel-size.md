# IEBEL worst-case source size

The exact maxima at one through five inputs are 47, 74, 138, 208 and 342
characters. Shared chains and word banks alone reach 587 at six and the full
word-bank price $F$ below from seven, both attained by one truth table. From
six inputs register banks join the race, so these are upper bounds.

## Register banks

Take $q=2^k$ registers a bank, $k=\max(1,\min(4,\lfloor(n-5)/2\rfloor))$. The
first $n-k-3$ inputs are read into registers and a tree of tests picks one of
$T/8q$ banks. A bank is $q$ lines `a v 0`, each loading eight rows as the byte
$v$ into register $a$. The line loads only if registers $a$ and $v$ agree, so
$v$ must name an empty register or $a$: the loads are ordered for that, and a
byte still naming a full register is stored as the nearest free value and
stepped back by `-4` or `-5`. A bank runs on into the next one its row's tests
reach when that bank's first load must find unequal registers, and jumps.

The next $k$ inputs pick a register, which is counted down as another counts
up. The last three inputs set a shift; each step halves the copy by taking two
and adding one elsewhere, then copies back. An empty register counted down
wraps through 256 steps to zero, so no test guards it. At shift zero the parity
of what is left is the answer. An ignored input is one more read into the
register of the next one.

The source is $O(T)$: $T/8$ loads of bounded length and fewer than $T/8q$ tests
with addresses of $O(n)$ digits. [Their prices](../../src/esolangs/languages/iebel/tests/bank_formulas.py)
bound the run by a maximum over every byte and shift plus one path of tests and
one bank of fully corrected loads, and the written bits by each register at its
peak. Both exceed the other routes' maxima, derived below, from six inputs.

## Dispatch and size

Write $T=2^n$. Take the largest $s$ with $w=2^s$ and
$w+2s\le n+[s\ge3]$. Put $k=\min(5,\lfloor(n-s-2)/2\rfloor)$, $q=2^k$, $h=n-k-s$ and
$G=2^h$. The first $k$ inputs set exactly one of $q$ zeroed registers
to its own nonzero index. An $h$-input positional tree picks a bank.
Each bank compares the selector registers with register zero in order.
Equality writes zero back and falls through. Inequality jumps to the
selected $w$-bit word. The last test jumps unconditionally. A word reads
the next input, jumps to its left half on zero and selects its right
half otherwise. Equal halves need only the unconditional jump. The two
one-bit entries print and halt. Thus every row reads $n$ bytes in order.

Store only the words and half-words that occur. At a complete level with
$a$ children there are $a^2$ ordered pairs. Each block reads once and
all but its $a$ diagonals have two jumps. The level has $3a^2-a$ lines.
The decoder starts with four print/halt lines. Write $L$ for its full
line count, $c=2^w$ for its top alphabet size and $M=qG=T/w$.

Insert the decoder after a bank's final jump. After $j$ banks the insertion
address is
$$
4q-1+qj+2(j-1+h-\operatorname{popcount}(j-1)).
$$
The last term counts earlier internal nodes in preorder. Take the first
such boundary where all full top-word entries have the same decimal width
$d$. Their interval begins after the lower decoder levels and ends two
lines before the decoder ends. If it crosses a decimal cut, every later
start below the same cut still crosses it. The integer boundary check below
covers $7\le n\le1024$. Above that range $w\ge512$, $c\le T/w^2$,
$L<4c$, and successive boundaries differ by at most $q+2h<c$. Take the
first boundary whose top-word start reaches the smallest power of ten
at least $4c$. Such a boundary exists because $M\ge cw$, the first
start is below $4c$, and the cut is less than $40c$. Even with the
overshoot the whole interval fits in that decimal decade, below $45c$.

Deleting unused words removes lines and only moves surviving entries
earlier. Every dispatch operand in the full decoder already costs the
same $d$ digits. Consequently the full-alphabet price bounds every
emission and every table containing all $c$ words attains it.

[The integer formula for $F$](../../src/esolangs/languages/iebel/tests/bank_formulas.py)
counts the selector setup, all $G-1$ prefix reads and right jumps, all
$M$ dispatch tests, and the full decoder, with one final newline removed.
At depth $i$ a node of rank $r$ follows $p=r2^{h-i}$ banks and
$p+i-\operatorname{popcount}(r)$ internal nodes. Include $L$ more
lines if the decoder precedes this node. In a word layer, entry $r$
starts $3r-\lceil r/(a+1)\rceil$ lines after the layer start because
the diagonals are multiples of $a+1$. Every child address appears
$2a-1$ times. Summing widths at the decimal cuts prices all operands.
The full program has $R=4q-1+(q+2)G-2+L$ instructions.

## Why the size witness wins both layouts

Use the joint read/jump witness constructed below. Since $w+s\le n$,
the $T/w\ge2^w$ entries let all $w$-bit words occur. At seven inputs the chain emits 880 characters
and the banks emit 859. For the remaining comparison let $H$ be the
largest height with $H+2^H\le n$, $C=2^{2^H}$, and $P=T/(2\cdot2^H)$.
At the mixed layer $f=\max(C/2,\lceil\sqrt P\rceil)$ parents claim a
child and $u=P-f$ do not. Let $D(x)$ sum the decimal widths of $1$ through
$x$. The chain's fixed syntax costs at least $34+7B+5J$. Its prefix
jumps add at least $D(P-1)$ digits for distinct addresses.

The first $f$ mixed jumps reach unclaimed heads at addresses at least
$P$. In the other $2u$ jumps the child claimed by parent $i$ has address
at least $P/2^{1+r(i)}$, where $r(i)$ counts trailing ones. This loses
at most $1+\lfloor r(i)/3\rfloor$ digits against the width of $P$.
The first $b$ ranks have total $r(i)\le b$. Left ranks in the unmatched
pairs have nonincreasing multiplicity, so their sum is at most $u$.
Right ranks omit the diagonal in each row. A full row of $f-1$ slots
has sum at most $f$, and a partial row of $b$ slots at most $b+1$.
Thus deducting $\lfloor(8u+2\lfloor u/(f-1)\rfloor+2)/3\rfloor$ digits
from $(2P-f)\operatorname{digits}(P)$ suffices. In each complete layer
below, the diagonals claim every child and each receives $2(a-1)$ jumps,
adding at least $2(a-1)D(a)$ digits.

[The finite comparison](../../src/esolangs/languages/iebel/tests/test_banks.py)
checks this lower bound at each $n=8,\ldots,1024$. It charges every prefix
jump at the width of $R$ and every decoder jump at the top-word width.
The chain lower bound exceeds even this upper price of the banks.

For $n\ge1025$, maximality of $s$ gives $n/w<2+2(s+1)/w\le2.05$.
The top entries need at most $.302w+3$ digits and $R<T$ gives at most
$.302n+1$ digits for prefix targets. There are fewer than $1.01c$
word blocks across the decoder. Each word costs at most $17+2d$
characters, each dispatch at most $6+d$ and each prefix node at most
$12+\operatorname{digits}(R)$. Setup and printers fit in 1,024 characters.
Since $q=32$, the full price satisfies
$$
F/T\le1024/T+(.302w+9)/w+(13+.302n)/(32w)+1.01(23+.604w)/w^2<.405.
$$

Let $A=\log_{10}P>.297n$. The prefix contributes at least $P(A-1)$
digits by summing $\log_{10}i$; mixed jumps contribute at least
$(2P-f)A-3P$. If $C\le P/8$ then $f<.064P$, giving more than
$(2.936A-4)P$ digits. Otherwise the first complete layer alone adds
at least $(C-\sqrt C)\log_{10}C-2C$ digits. Here $\log_{10}C>A-1$,
$C\le2P$, and $f\le C/2+\sqrt P+1$, giving more than $(2.99A-10)P$
digits in total. Both exceed $.405T$ since $T\le2nP$. This proves
attainment for every arity. The bank size and construction cost are
$O(T)$; ordering all word masks costs at most $O(cw^2)\subseteq O(T)$.

## Commands and written workspace

Without register banks the exact command maximum from seven inputs is
$\max(3n+2,2n+s+q+5)$. The bank path uses two setup commands,
$2k$ selector tests and reads, one flag store, then at most $q$ commands
for its join and dispatch combined. The last selector skips the join.
Add $2h$ prefix commands, at most $3s$ suffix commands and two output
commands. A chain uses at most three commands per input and always has a
fall-through at the first two levels. Its two setup and two output commands
therefore give $3n+2$. On the four-residual witness the two initial zeros
enter the path and every remaining one takes both jumps. At 7 through 13 inputs
the native path tests attain the larger price. The bank path stays the
longer through 38 inputs (50 against 41 at 13, 70 against 47 at 15); from
39 the chain bound dominates, since $q=32$ and $s\le n-35$. Its witness has at most four nodes per layer, hence
costs at most $41+4n(17+2n)<6T/n$ characters, below the $M$ dispatch
lines alone (the actual prelude covers the final newline). The inequality
holds from 13, as $2^n$ grows faster than the cubic on multiplying by $n$.

The bank's register file peaks at $270+\mathrm{bl}(q+3)$ bits. It writes
three six-bit ASCII registers and one selector whose largest index is
$q+3$. The full-alphabet witness on its last selector attains this peak,
$R$ at halt and $n$ bytes consumed. Thus the peak is $270+\mathrm{bl}(q+3)+
\mathrm{bl}(R)+\mathrm{bl}(n)$. The chain register cost below is 271.
At 7, 8 and 9 inputs its line caps 124, 204 and 364 are below four times
the corresponding bank counts 123, 167 and 263. For $n\ge10$ the chain
has at most $12P$ lines. Summing its saturated layers gives
$5P-f+3C+\sum_{a=4,16,\ldots,\sqrt C}a\le5P+3.5C\le12P$.
The banks have at least $M\ge2P$ lines. The three extra selector bits
cover the possible larger chain cursor. Constants also fit the chain bound.

## Shared-chain derivation

For a nonconstant table, each distinct parent block emits one read. In a layer
with $p$ parents and $c$ children, let $h$ parents fall through and let $l$
parents have equal children. There are $p-l$ conditional jumps and $p-h$
unconditional jumps. All singleton parents claim their child first. An
unmatched parent uses two different, already claimed children, so
$p-h\le h(h-1)$. Only matched parents can expose an unclaimed child, at most
one each, so $c\le2h$. There are only $c(c-1)$ off-diagonal pairs. Thus the
maximum possible jump count for the layer is bounded by

$$j(p,c)=2p-\max(\lceil\sqrt p\rceil,\lceil c/2\rceil)
             -\max(0,p-c(c-1)).$$

### Upper bound across layers

Start with the two output leaves. At depth
$d$ set the parent cap to $P=\min(2^d,C^2)$, where $C$ is the child cap.
At fixed $p$, increasing $c$ by one loses at most one unit of $j$.
At fixed $C$, increasing $p$ up to $P$ gains at least one per parent.
Indeed the square-root deduction already equals $C$ when the singleton
deduction starts to grow. Hence
$j(p,c)\le j(P,C)-(P-p)+(C-c)$, also when an intermediate pair of counts
cannot occur. Summing cancels the interior deficits. The root and the two
leaves attain their caps. Write $B=\sum P$ and $J=\sum j(P,C)$.

### Joint witness

At a capped layer let $h=\max(\lceil\sqrt P\rceil,
\lceil C/2\rceil)$. If $h<C$, set $t=C-h$. Start with the $h$ pairs
$(h+(i\bmod t),i)$ for $0\le i<h$. The emitter prefers the right child,
so each parent claims $i$ and exposes at most one of the other $t$ children.
Append $P-h$ distinct off-diagonal pairs of claimed children in row order.
There are enough since $P\le h^2$. No appended parent falls through.

If $h=C$, take the necessary $l$ diagonal pairs first. Pair each remaining
right child $i$ with $(i+1)\bmod C$ on the left, then fill with unused
off-diagonal pairs. A complete alphabet starts with all diagonals. For
the complete two-child alphabet use 01, 00, 10, 11: the emitter still
claims both diagonals first. This ordering also attains the character
ceiling at five and six inputs.

Rename the child symbols of each pair list in first-encounter order, using
the previous layer's list for their truth tables. A repeated parent cannot
introduce a child. The root table therefore exposes every layer in its
chosen order, attaining $B$ reads and $J$ jumps together. Constants have
only $n$ reads and no routing jumps.

### Characters

The last line index is at most $K=B+J+5$.
Setup and two print/halt pairs cost at most 41 characters after dropping the
final newline. A read costs seven, and each jump costs five plus the decimal
width of its target. This gives $U=41+7B+(5+\mathrm{digits}(K))J$. The
first four maxima come from exhaustive generation. At five and six inputs
the witness emits both halts and every target has two digits, attaining
342 and 587 characters.

Every head after the root is a distinct jump target. For actual counts
$b,j,l$ of reads, jumps and singletons, there are $j-b+l+1$ non-root
heads: subtract the number of fall-through edges from the $b+2$ nodes
and omit the root. At depth $d\ge1$ at most half the children start
chains, so there are at most $2^{d-1}$ heads at that depth. Counting the
root as head zero, head $a$ has depth at least $\mathrm{bl}(a)$, where
$\mathrm{bl}(0)=0$. A chain starting at depth $d$ has at most
$2(n-d)+2$ instructions, including a terminal jump or a print/halt pair.
After the two setup lines, non-root head $i$ therefore starts by

$$A_i=2+2\sum_{a=0}^{i-1}(n+1-\mathrm{bl}(a))
     =2((n+1-k)i+2^k),\qquad k=\mathrm{bl}(i-1).$$

For every decimal cut $10^e\le K$, deduct a digit for each such head
with $A_i<10^e$. Use the first $\max(0,j-B+1)$ heads. Substituting $J$
for $j$ can add at most one discounted head per extra jump, and its
discount is less than the width already charged for that jump. Thus
$U-D$ remains an upper bound with $D$ computed at the caps. Inverting
the linear pieces of $A_i$ counts these discounts without enumerating
the exponentially many heads.

### When a short chain reaches a shared child

At a layer attaining its
jump cap, write $r=P-h$ for the number of unmatched parents. All $r$
use distinct off-diagonal pairs of claimed children. Excluding any one
of those children leaves at most $(h-1)(h-2)$ pairs. Each claimed child
thus receives at least $r-(h-1)(h-2)$ explicit jumps from these parents.
It is a fall-through target, so its address discount adds to the discounts
for chain heads.

Otherwise, at that cut the prefix chains end at or above this layer.
Through its depth $d$, a chain starting at depth $a$ uses at most
$2(d-a+1)+1$ instructions. For each cut use the smaller of the forced
jumps into one claimed child and the additional short non-root heads given
by this truncated length, counting only heads in the positional prefix.
If either count misses its cap, losing one read
already costs seven characters; losing one jump costs at least six even
after releasing one head discount. Thus up to six extra digits of this
full-profile deduction apply to the global bound. The formula includes
them in $D$.

At ten inputs $B=275$, $J=399$ and $U=5158$. Losing a read costs at
least seven characters and losing a jump costs at least eight. To exceed
5151 both counts must be full, hence every individual layer attains its
cap. The layer at depth seven has $P=128$, $C=16$, $h=12$. Any claimed
child with address below 100 accounts for at least $116-110=6$ two-digit
or shorter jumps in addition to the five short head targets already
forced by the ordinary head count.

Otherwise the first seven non-root heads must start before 100.
The positional prefix has 128 heads through depth seven. A chain starting
at depth $d$ can emit at most $2(8-d)+1$ instructions through its
depth-seven node, including its last unconditional jump. Starting at
address 2 and using the minimum successive head depths gives start bounds
19, 34, 47, 60, 71, 82 and 93. At each step, continuing beyond the
depth-seven node before the stated bound would put its claimed child below
100, excluded in this case. Each head therefore saves at least one digit.
This proves $W(10)\le5151$, attained by the joint witness.

### Address loss

Put $T=2^n$. Let $w$ be the largest power of two with
$w+\log_2 w\le n$, and $C=2^w$. The last positional layer above this
complete alphabet has $P=T/(2w)$ parents. Here $C/2\le P<C^2$ and
$w=\Theta(n)$. All earlier layers double in width. All later ones are
complete and take successive square roots. Consequently $B,J,K=O(P)$.

In the positional prefix each parent falls into its unique right child.
A chain head at depth $d\ge1$ starts after at least $2^{d-1}$ earlier heads.
The $2^d$ jumps at depth $d$ target left children that head their own
chains. Their combined digit deficit relative to the width of $K$ is
$O(2^d(1+\log_2(P/2^d)))$. Summing over the prefix costs $O(P)$ digits.

At the mixed layer, parent $i$ lies on a chain headed at its own depth
minus the number $r(i)$ of trailing ones in $i$. Its address and every
later address on that chain are at least $\max(1,P/2^{r(i)+1})$.
A child starting its own later chain loses only $O(1)$ digits. A child
claimed by parent $i$ loses at most $O(1+r(i))$. For every initial
interval of $k$ indices, $\sum_{i<k} r(i)=\sum_{a\ge1}\lfloor k/2^a\rfloor
\le k$.

The first $h$ mixed-layer parents jump to unclaimed children. Among
the remaining row-ordered pairs, each full row visits each claimed right
child at most once. A partial row costs at most one full row's $O(h)$
deficit on the right. On the left, each of the first $k$ row indices
occurs at most $h-1$ times, with all but the last row full. Thus both
sides together lose $O(P+h)=O(P)$ digits.

Among the mixed layer's children the first $2t$ ranks alternate unclaimed
and claimed, then all remaining ranks are claimed. In any initial interval
of child ranks, the claiming parents therefore form an initial interval
of indices $i$. The total deficit of its first $k$ ranks is $O(k)$.
In each complete layer below, diagonal parent $i$ falls into child $i$.
The same initial-interval bound passes to all descendants. Each of the
$c$ children receives $2(c-1)$ jumps from the off-diagonal pairs, hence
that layer loses $O(c^2)$ digits. The four jumps at the special bottom
layer can lose at most $O(\log P)$ even with its different ordering.

Summing gives $U-O(T/n)\le W(n)\le U-D$, where $W$ is the maximum emitted
character count. Omitting a final halt changes the gap by seven characters.

The separate numbered-word witness concatenates words 0 through $m-1$,
with $m=T/w$ and $w$ the smallest power of two allowing $m\le2^w$.
Its $m-1$ prefix decisions have distinct jump targets, giving the direct
lower bound $12(m-1)+\sum_{i=2}^{m}\mathrm{digits}(i)$.

## Shared-chain workspace

A nonconstant program writes registers 1, 2 and 3, each holding a six-bit
ASCII digit after the first read. The other 253 registers cost one bit
each, so the register file peaks at 271 bits. At halt the input cursor
is $n$ and the instruction cursor is the number of instructions. The
constant route writes at most 266 register bits and has at most $n+2$
instructions.

For $n\ge3$ the exact maximum instruction count is $R=B+J+6$. The
six instructions are setup, two prints and two halts. Take the joint
read/jump witness above. All four bottom pairs occur. The two diagonals
claim the two printers, so neither printer starts a chain. The last
chain head and its path to the bottom layer depend only on the layers
above it. If this chain ends above the bottom it ends in a jump and
both halts remain. Otherwise, complement the output on every odd row
if necessary. This permutes the four bottom pairs, preserving all
higher edges and their order, and exchanges diagonal and off-diagonal
pairs. The last chain can therefore end at an off-diagonal pair, whose
two jumps retain both halts. At one input the longest program has seven
instructions. At two inputs both the joint witness and the upper bound
have a four-bit halt address.

Thus the worst chain workspace is 275 bits at one input and
$271+\mathrm{bl}(n)+\mathrm{bl}(B+J+6)$ thereafter. At seven inputs
the 124-instruction witness reaches 281 bits. At twelve inputs the
1,940-instruction witness reaches 286 bits.
