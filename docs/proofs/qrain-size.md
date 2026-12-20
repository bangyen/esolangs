# Qrain worst-case source size

The exact maxima from one through six inputs are 53, 97, 136, 178, 249
and 364 characters. From four inputs put $k=\min(n-1,\lfloor\log_2(3n)\rfloor+2)$,
with $n-2$ for $n-1$ from six, $w=2^k$ and $B=2^n/w$. The worst case is

$$
B(2w+3k+13)+n+8k+3w+50.
$$

The first three maxima follow by exhaustion. At ten inputs the formula gives
2,844, at seventeen 297,467. [Integer price](../../src/esolangs/languages/qrain/proof_formulas.py)

## Word layout

The first $n-k$ inputs select a word. Each full fork costs 16 characters.
It reads a byte, raises the neighboring zero-arm guard, and clears that
guard when the low input bit takes the one arm. Every leaf finishes one
cell past the farthest flag any word sets, and each level moves one cell
further: the one arm's loop exits on that empty cell, and the zero arm's
test one cell on fails there. Equal halves need only a read, two moves to
the child and one after it. A leaf sets the chosen flags with one enqueue
apiece and walks the whole word. The word is walked back once, at the end.

Two flags follow each scratch cell. Each of the next $k-1$ inputs advances
one group unconditionally and skips a power-of-two number of groups on a
set bit. All these reads reach fresh scratch. The two flags in the selected
group say whether to toggle the initial result for last input zero or one.
The final byte loses its low bit on either branch. Printing the one-bit
result followed by this seven-bit tail emits exactly the answer byte.

Cell $i$ of the word is at offset $3(k-1+\lfloor i/2\rfloor)+1+(i\bmod2)$.
Its last offset is $L=3k+3w/2-4$, so a leaf walks at most $L+1$ cells
and the final return at most $L+1+n-k$. Compare marking ones from an
initial zero, two characters dearer, and marking zeros from an initial
one. Together they enqueue $2^n$ marks, so the cheaper pays at most
$2^{n-1}+1$. Unfolding an equal-child prefix adds twelve characters and a
nonnegative leaf or subtree price. The full tree has $B-1$ forks. The fixed
suffix costs $6(k-1)+3(w/2-1)+77$ characters. Adding these prices gives the
displayed bound, which also
covers direct constants. For a projection retain the $r$ essential inputs.
An ignored byte costs nine commands in a fresh read queue or one final read
in the spent guard. Each occurs in at most $B_r$ copies, where $B_r=2^r/w_r$.
Increasing arity by one adds at least $2\cdot2^r\ge16B_r$ to the displayed
price: the word width stays fixed or doubles, and the other terms are
nondecreasing. This pays $9B_r$ per omitted position from four retained inputs onward,
and the prefix-free layouts of two and three retained inputs read it once.
The one- and two-input layout prices are 82 and 104, a difference of 22
for one copy of an ignored read.
[Emitter](../../src/esolangs/languages/qrain/lookup.py)

A path uses at most 13 commands per prefix fork, $L+1+w$ at the leaf,
$L+1+n-k$ getting back to the word, $6(k-1)+3(w/2-1)$ selecting the
pair and 79 for the final read and print. In total this is at most
$14n-2k+11w/2+64\le80n+64$. The per-program execution and workspace
formulas include the discarded reads and follow both outcomes of each unresolved input bit.

## Attainment against the flag tree

The witness uses eight balanced octets ending in 01 and their complements.
Their nibbles are distinct and nonconstant. Some word ends in one and
some in zero, so either layout walks the full word. Clear one interior set
bit of the first octet. This gives one fewer mark for the direct layout
and one more for its complement, exactly offsetting the two-character
difference between initial results. At three inputs the only word ends
in zero and needs no edit. The finite witnesses through nineteen inputs
attain the formula in the public generator.
[Witnesses](../../src/esolangs/languages/qrain/tests/resource_witnesses.py)

For $n\ge20$ write the octet index as $(U,A,V)$, with $m=\lfloor(n-6)/2\rfloor$
low bits in $V$, four bits in $A$, and $u=n-7-m$ high bits in $U$.
Start the octet rank at $A\mathbin{\mathrm{xor}}1$, flip its high bit by
the parity of $V$, and XOR the $t$-th three-bit chunk of $U$ into its
low bits for each set bit $t$ of $V$. At fixed $U,V$, varying $A$ visits
the alphabet once. Since $w/8\le2^m$, word endings balance across $A$.

Sibling blocks within a $V$ range differ in the parity bit. Each full
$V$ range identifies $A$ from its first rank and $U$ from ranks at positions
$2^t$, since $3m\ge u$. Hence all larger blocks are distinct. The edited
octet has odd weight and occurs just once, preserving every prefix split.
It also makes every within-octet input essential.

The old generator can defer at most one residual per depth. For aligned
blocks of $2^j$ octets, $0\le j\le m$, their rank differences at positions
$2^t$, $0\le t<j$, fix $\min(3j,u)$ bits of $U$. At fixed $U$ and aligned
start in $V$, the first rank fixes $A$. A single deferred value therefore
covers at most $2^{-4-\min(3j,u)}$ of the octets. The exceptional edited
block is unique. Above a full $V$ range there are no repeats. Summing the
fractions gives at most $1/14+(m+1)/2^{u+4}<0.081$ for $n\ge20$.

A surviving octet starts and ends at its own flag, with the result six
cells beyond its first bit. Count only this tour. For each possible
deferred nibble (none or 1 through 14) and pair (none, 01 or 10), the
sixteen octet tours total at least 818 characters and each costs at most
106. This counts the zero guard and the actual activation in place of a
deferred child. It omits the shared definitions and all ancestor framing.
The single-definition form fits the command budget as shown below, so a
table with repeats always races at least that form. The same tour charges
apply to each admitted form and to the unshared zero-guard tree.
[Finite tour count](../../tests/proofs/flag_word_bounds.py)

With $M=2^n/8$ octets the old tree thus costs at least
$(818/16-106\cdot0.081)M-106$, dropping the edited octet entirely.
This exceeds $42M$ from twenty inputs. The packed price is below $20M$:
$k\ge7$ gives $8(3k+13)/2^k\le17/8$ beside the $16M$ of $2\cdot2^n$, and
the fixed remainder is at most $9n+36n+50$. The same witness attains the race at every larger arity.

## Flag-tree bounds

The earlier flag-tree certificates below price the retained competitor.
Their registered witnesses are in revision `158b8fa13`.

At $n\ge5$ put $N=2^{n-2}$, the number of four-row slots. The input and
output framing costs $11n+26$ characters. Count each subtree from its own
flag back to that flag. Entering from or leaving at another cell adds at
most the distances to the flag. For the root the two trips cost $4n-2$.

### Command budget

A path through a two-sided test costs at most nine
local commands and five moves to and from the next flag. A one-sided guard
costs three, plus two moves to its bit and at most six for its child.
Skipping a test costs at most four moves. The final test fits fourteen
commands including the result flip. Hence a path of $r$ levels costs at
most $14r$ from its flag and back. A constant also fits this allowance.

For a single definition at depth $d$, the main path either traverses at
most $n$ tests or activates the pending flag within $d$ tests. The latter
prefix costs at most $14d+1$ from the root flag and back, including the
activation. Entering the root from the result and leaving for the pending
flag adds $2n-1+2d$. Dispatch and final travel add at most $3+2n-2d-1$.
Only the active path pays the $14(n-d)$ definition cost. Both paths fit
$18n+2$ commands, below the remaining $25n+34$ budget. Whenever a repeat
exists, the single definition therefore competes in the generator's size
comparison.

### Source accounting

A two-sided test adds eleven characters plus at
most nine moves around its child tours. Sibling folds and one-sided guards
fit the same twenty-character allowance with their unused child omitted.
A four-row tour costs at most 43. A constant or missing four-row slot
can be charged eight. A constant with $r\ge2$ remaining inputs costs at
most $4r$, covered by expanding its $s=2^{r-2}$ slots at eight each and
its $s-1$ internal nodes at twenty each.

Suppose the selected block spans $s$ four-row slots and has $c$ live
copies. At most one copy per sibling pair survives folding. The main and
definition together retain $N-a$ slots where $a=(c-1)s$, counting unused
slots at eight. They save $(c-1)(s-1)$ internal nodes, pay $c$ activations
and three dispatch glyphs. The pending flag lies between the root flag and
the result, preserving the root's total boundary travel. If $V$ bounds
the retained slot charges, the size is therefore at most

$$
15n+4+20N-20(c-1)(s-1)+c+3+V.
$$

The generator selects the largest repeated span saving. Any live four-row
block of multiplicity $m$ thus satisfies $4(m-1)\le4a$. Moving one copy
into the definition can only reduce multiplicities. For $s=1$ the selected
block appears exactly once among the retained slots and every other block
appears at most $c$ times. Without a repeat, all live nonconstant blocks
are distinct and the size is at most $15n+4+20N+V$. Enumerating these
price limits gives 536, 981 and 1,849 characters at five, six and seven
inputs. The registered tables attain each value.

For a uniform upper bound take $t=167/5$. Only four four-row tours exceed
$t$, with prices 43, 43, 40 and 40. Their total excess is $t-1$, so
$V\le t(N-a)+(t-1)(a+1)$. Substitution leaves at most
$(20+t)N+15n+t+7-21(c-1)(s-1)$. The no-repeat case also fits that bound.
Dropping the nonpositive last term and rounding down gives
$\lfloor(267\,2^n+808)/20\rfloor+15n$ characters.

### Eight inputs

The single-definition count gives 3,570. Only a
four-row definition can exceed 3,552. Write $w$ for its type, $c$ for
its multiplicity and $p_i$ for a four-row price. If any slot is constant
or missing, reserve one unselected slot at price eight. The remaining
multiplicity count gives at most 3,552. This covers folds above the
four-row level, including equal children of an eight-row node.

Otherwise the 32 eight-row nodes are ordered pairs of distinct live
types. If all pairs are distinct, cap every price at 40 and charge
exactly 40 for $w$. Restore the price differences at multiplicity $c$.
Positive differences bound the refund since every type occurs at most
$c$ times, and the adjustment for $w$ is exact. Sum the 32 largest
adjusted ordered-pair prices, deduct $(c-1)p_w$ for omitted copies,
and add $1407+c$ for framing, nodes and dispatch. Taking the smaller
of this and the original count gives at most 3,552.

If a pair repeats, the multiple-definition form selects one such pair.
Starting with the four-row definition, account for the remaining selected
definitions from deepest to shallowest. Adding a definition replaces
$r\ge2$ copies of its charged subtree by $r$ activations, retaining one
body and paying three dispatch characters. Deeper definitions do not
remove occurrences at the level being added. At the eight-row level
the charged body costs at least $20+1+11=32$: the distinct children
cannot both activate $w$, and the cheapest nonconstant tour costs eleven.
The charge drops by at least 27. Each shallower definition also reduces
the charge since its root alone is charged twenty. Boundary travel
telescopes through the increasing dispatch flags. On any execution the
active segments together test at most eight levels. With $b\le6$ stages
the command charge is at most $14n+(4n-2)+4b$, including one activation
and three dispatch commands per stage, within $25n+34$ at $n=8$.
Thus the form competes and its size is at most $3570-27$.

For equality take all ordered pairs of distinct digits in 769be8 and
subdivide two edges through d. The registered construction retains ten
copies of each original digit and emits 3,552 characters.

### Nine inputs

The single-definition count gives 7,004. Only a four-row
definition can exceed 6,916. Its multiplicity $c$ bounds every live type's
degree. Among the 128 original slots let $k$ be constant or missing, each
charged eight. Reserve these before filling the other slots at their degree
caps. Let $r$ be the maximum multiplicity of a live eight-row block, or one
if none repeats. The picker's span comparison gives $2(r-1)\le c-1$.

Each intact octet is an ordered pair of distinct nonconstant types, usable
at most $r$ times. At most $k$ octets contain a constant or missing slot.
For any price cap $t\ge8$, put $q_i=\min(p_i,t)$ except $q_w=t$ for the
selected type. Charge an incomplete octet at $8+\max q_i$. Take the top
64 charges, refund $c\sum_i(p_i-q_i)$, subtract $(c-1)p_w$, and add
$2702+c$. This and the reserved-slot count bound the same single-form
charge. An entirely absent octet also fits its incomplete-pair charge.

When $r>1$, sharing the selected octet saves $(r-1)$ copies of its
charged body for $r+3$ added characters. An incomplete selected octet
requires $k\ge r$ and is charged at least $20+8+1=29$. Otherwise one
endpoint $a$ differs from $w$: reserve $r$ copies of $a$ at its price
before filling the other slots. The body costs at least $21+p_a$, or
ten more if its other child also emits a tour. Shallower definitions
only reduce this accounting. The eight-input command argument applies
with $n=9$ and at most seven dispatch stages.

The integer checks in test_nine_size.py leave only $c=21,k=0,r=2$ with
a selected pair containing $w$. For these cases, charge $w$ at $p_w+8$,
cap other prices at 40 and use the same degree refund. Reserve both copies
of the selected ordered pair and fill the other 62 slots with two copies
of the 31 most expensive remaining pairs. The resulting bound is 6,916.
The registered witness covers all directed edges between six digits twice
except one edge, then adds five edges incident to a seventh digit.

### Ten inputs

The same slot count with 256 slots and 128 ordered pairs
gives 13,857 before the pair refinement. Apply the nine-input refunds,
reserving all $r$ copies of the selected ordered pair when necessary.
After reservation only the other ordered pairs may occupy the remaining
slots. The execution allowance still fits with at most eight stages.
The integer checks leave only $c=41,k=0,r=4$ with the two price-31
types (7 and d) forming the selected pair.

Take the six types comprising $w$ and the five types priced 43, 43, 40,
40 and 32. Their internal ordered edges have capacity $30\cdot4=120$.
The internal edges incident to $w$ have capacity 40, of which at most
37 are used: four copies from its degree of 41 go to the other price-31
type. Hence at most 117 pairs are internal. The 11 other pairs contribute
at least 11 outside endpoints, each priced at most 31. After the 41
copies of $w$, at most 204 endpoints can use the five higher prices.
Filling in decreasing price order gives 13,627 after sharing. Four
passes over the internal arcs attain equality: omit d8 on three passes
and insert the eleven external arcs listed by the witness construction.

### Eleven inputs

With 512 slots the single-definition count is 27,541.
Apply the ordered-pair count to 256 octets. If a repeated incomplete octet
contains $w$, reserve its $r$ copies at $q_w+8$ each. At most $k-r$ of
the remaining octets are incomplete. Otherwise its charged body is at
least $20+8+8$, so each removed copy saves at least 36. As before,
the degree of $w$ is exact, so its adjusted price can lie on either
side of the cap. The integer pair counts give at most 27,034, with the
command allowance covering up to nine dispatch stages.

For equality, traverse the 30 internal ordered arcs on d69be8 eight times.
Omit four copies of d8 and one of de. Add eight copies of d7, four of e7,
and three each of 67, 97 and b7. The eight coprime strides modulo 30 order
these arcs so that the adjacent octet pairs are distinct.

### Twelve inputs

For 1,024 slots, the single-definition count is 54,894.
The same ordered-pair inequalities for 512 octets give 53,825. The budget
covers at most ten dispatch stages. Sort the 256 octets of the eleven-input
witness, placing d7 first. Pair each octet at index $i$ with the octet at
$(17i+8)\bmod256$. This doubles every octet multiplicity, and all 256
sixteen-row blocks are distinct. The resulting program attains the bound.

### Thirteen inputs

Doubling to 2,048 slots gives 109,592 before the pair
refinement and 107,392 after it. Up to eleven stages fit the command budget.
Apply the same construction to the twelve-input octets using
$(33i+16)\bmod512$. The 512 ordered pairs are distinct and attain 107,392.

### Fourteen inputs

The 4,096-slot single-definition count is 218,973.
Pricing the 2,048 octets gives 214,519, with up to twelve dispatch stages
within budget. At equality the four-row type d occurs 661 times and the
octet d7 occurs 63 times. Start with 63 copies of every directed arc on
d69be8. Omit 29 copies of 8d and three of de, add the d7 copies, and
bring each degree of 6, 9, b and e to 661 with arcs to 7.

To form distinct sixteen-row blocks, take the octet of highest remaining
degree and pair each of its occurrences with the highest-degree available
neighbor. Use each neighbor at most twice, reversing direction on the
second use. Starting the resulting sequence at a d7 arc selects the
required shared definitions. The witness emits 214,519 characters.

### Fifteen inputs

The single-definition count for selections above the
four-row level gives at most 421,478. For four-row selections the ordered
octet screen has 4,096 octets. The next sharing stage prices sixteen-row
blocks with maximum multiplicity $h$. With $h>1$ it fits the command budget
by the same telescoping allowance and saves at least $50(h-1)-h-3$ in
the padded count. The charged root costs twenty, at most one child has a
one-character activation, and the other octet costs at least 29. This
becomes 53 for two copies when there are fewer than two missing slots,
or when every missing slot belongs to the selected octet. With fully live
octets, reserving the actual other child gives its exact padded charge.

To constrain octet degrees, take a set $G$ of $g$ distinct octet types.
At most $hg(g-1)$ sixteen-row blocks have both children in $G$. Each
outside type supplies at most $2hg$ cross endpoints and no more than its
degree. Thus for any disjoint set $H$ of outside types,
$2\sum_G d + \sum_H d \le 4096+2hg(g-1)+2hg|H|$.
The incomplete selected octet has its own degree variable. Other
incomplete octets can contribute to the unbounded outside endpoint
allowance. For fixed degrees and multiplicities the verification rounds
solver-proposed multipliers to integers, then re-evaluates each constraint
and each variable's interval using integer arithmetic. This gives a
source upper bound of 428,689.

Replay with `uv run --with scipy python scripts/qrain/fifteen_bound.py`.
The witness pairs the degree sequence with a fixed permutation of its
sixteen-row blocks. It emits 428,689 characters.

### Sixteen inputs

With 16,384 four-row slots, sharing a larger residual
in the single-definition form gives at most 842,699. The octet screen
bounds the remaining single and double definitions at 857,251. At least
seven copies of the selected sixteen-row block save 290 characters.
For one through six copies, apply the degree inequalities with 8,192
octets. Each integer certificate is affine in the selected four-row
degree, the missing-slot count and the selected octet multiplicity,
so the same certificate can cover multiple profiles.

For the three-, four- and five-copy profiles still above the witness,
charge both octets of the repeated sixteen-row block. If neither is the
selected octet, both pay their bodies. Otherwise reserve the selected
octet and the required copies of the sibling, then price that sibling's
four-row slots. Incomplete siblings use a missing-slot surrogate, whose
copies count against the same missing-slot budget. These checks cap the
size at 856,998.

The witness pairs each sixteen-row block of the fifteen-input witness
with its cyclic successor. All 2,048 larger blocks are distinct, and
the emitted program has 856,998 characters. Replay the bound with
`uv run --with scipy python scripts/qrain/fifteen_bound.py 16`.

### Seventeen inputs

With 32,768 four-row slots, the octet screen gives
1,714,200. Twelve copies of a sixteen-row block save at least 535
characters, and each additional copy saves at least 49 more. For one
through eleven copies, apply the same degree certificates to 16,384
octets. Only multiplicities six through nine require pricing the sibling
octet. Reserving its copies as in the sixteen-input case caps the
source at 1,713,674. The registered witness attains that size.
Replay with `uv run --with scipy python scripts/qrain/fifteen_bound.py 17`.
