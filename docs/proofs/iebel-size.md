# IEBEL worst-case source size

The exact maxima at one through five inputs are 47, 74, 138, 208 and 342
characters. Shared chains alone reach 587 at six. From six
inputs register banks join the race, so these are upper bounds.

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
with addresses of $O(n)$ digits.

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
