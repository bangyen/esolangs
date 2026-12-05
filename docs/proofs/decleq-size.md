# Decleq’s worst emitted length

The shared tree attains 108, 148, 196, 269, 396, 606 and 900 characters
at one through seven inputs. The first four maxima follow by exhaustion.
The manifest gives the four-row recurrence for the next three. From eight
inputs the exact maximum is the full-support packed price $D(n)$, including
1,143 at eight, 1,785 at ten and 932,343 at twenty-one.
[Integer price](../../src/esolangs/languages/decleq/proof_formulas.py)

## Packed price

Use words of $w=8$ bits through twenty inputs and $w=16$ thereafter. A
binary de Bruijn cycle with its first $w-1$ bits repeated contains every
word once. Store zeros as 1 and ones as 2. Rotate the cycle so cells 48
and 49 hold 1 and 2. Each ASCII input then supplies the address of a
single native branch. A word literal points two cells past the end of its
window. The first decrement copies its end plus one, the selected offset
decrements it further, and the last copy installs the address to test.

With $r$ retained inputs, pad to $r\ge\log_2 w$ using ignored positions when
necessary. Set $p$ to the smaller of $2^r/w$ and the least power of two
at least $4n$. A heap of $G-1$ child pointers addresses $G=2^r/(wp)$
pages. Each page record points past its last word. Set bits decrement
the page or window cursor, so words and bits appear in reverse order.

Price the actual fixed operands with one separator each, omitting the last
separator. The dictionary costs $2(2^w+w-1)$ characters. Child addresses
form stride-two runs and page records a stride-$p$ run. Count entries beyond
each decimal threshold. Each of the $2^r/w$ payload cells costs at most one
separator plus the digits of $2^w+w+5$, the largest word literal.

At fixed $n$ the price depends on the number of retained reads. Moving
them just permutes their destination fields, all other reads address cell 4.
Adding a page bit prepends its guard and decrement run. Once the page is full,
adding a heap level prepends a copy, guard and decrement, relocating the old
code and directory forward. On the first level the single root load becomes
a page-record fetch as well. The old root operand can be charged to the new
root load. Guard destinations, skip addresses, heap and page pointers can
only gain digits (the last heap level's one-cell correction is smaller than
the relocation). One additional read now targets a guard. Thus full support
bounds every projection. Constant programs fit in the read block and fixed
decoder. A tree accepted before building the dictionary fits in the
dictionary alone.

## Attainment in the race

At eight inputs take the first 32 words in numeric order having three-digit
pointers. The tree costs 1,304 characters and the lookup 1,143. For larger
arities form an alphabet from $2^{w-1}$ nonconstant words whose pointers
have maximum decimal width. At least 170 eight-bit or 55,558 sixteen-bit
words qualify before excluding constants. Both popcount parities occur.
Put an opposite-parity word at rank $2^{w-2}$ relative to rank zero.

Let $s$ be the smallest power of two at least $2w$ such that each half of an
$s$-row block holds $3+\lceil\log_2(K)/2\rceil$ bits of alphabet ranks,
where $K=2^n/s$. Write the low and high halves of each block index into its
left and right halves, least significant rank first. Reserve a bit for
the side, a bit for membership in the rightmost $K/32$ blocks, and a
spare high bit. Flip the spare in the first left half if needed to give the
first block odd weight. Every payload word attains full width. Odd weight
makes every within-block input essential, and distinct block indices make
every higher input essential. A threshold or its complement has at most
$n+1$ distinct cofactors at a level. These tables have $K>n+1$.
[Witness construction](../../src/esolangs/languages/decleq/tests/resource_witnesses.py)

Through fifteen inputs the emitted trees on these witnesses have lengths
1,517, 2,526, 4,606, 8,628, 9,437, 18,205 and 35,374 at nine through fifteen.
Each exceeds the packed price. For $n\ge16$, the tree visits the marked
rightmost group first. Its $K/32$ distinct blocks force subsequent new
targets to addresses at least $K/32$. The remaining $M=31K/32$ blocks
occupy 31 aligned subtrees. Their interiors have $M-31$ branches above
the blocks, each with a fresh zero-side child. The $M$ block branches
also have zero targets in the unmarked region, because side and region
tags distinguish halves. At most $H=2^{\lceil\log_2(K)/2\rceil}$ right
halves can fall through on their first appearance. Further occurrences
require a copy jump to an unmarked address. Each charged instruction costs
at least $5+\operatorname{digits}(K/32)$ including separators. Each block
branch additionally has two input-cell operands of at least two digits.
This gives the tree lower bound
$(3M-31-H)(5+\operatorname{digits}(K/32))+2M$.

Integer comparison verifies this exceeds the packed price through 1,023
inputs. From 1,024 inputs, rounding $(16/15)(n+8)$ up to a power of two
suffices for $s$, so $s<2.151n$. Then $3M-31-H>2.90K$ and
$\operatorname{digits}(K/32)>.296n$, giving a tree longer than
$.398\cdot 2^n$. The payload costs $6\cdot2^n/16$. The directory has fewer
than $2G\le2^n/(32n)$ entries of at most $.302n+3$ characters. Including
the dictionary, fixed code costs at most $200000+500n^2$ (fewer than $45n$
code cells, each address below $2^{n+1}$). Together these cost less than
$.387\cdot2^n$. The same coarse packed upper bound is used for the finite
comparison from 64 inputs.
[Integer comparison](../../src/esolangs/languages/decleq/tests/test_packed_lookup.py)

## Commands and written bits

A packed run uses $n$ reads, at most three instructions per heap level,
one guard per page or window bit, at most $p-1+w-1$ pointer decrements
and twelve fixed instructions. Since $p<8n$ and $w\le16$, the tree's
$50n+96$ maximum still bounds the race. Its copy-jump witness has ones
at rows $2^n-1-2^k$ for $1\le k<n$. All inputs are essential. Through
seventeen inputs the emitted diagram wins. Thereafter at most $n(n-1)$
nonconstant prefixes suffice. The diagram uses at most $8n^2$ cells of
at most $n/3$ characters each with separator, hence fewer than $3n^3$
characters. Even two decimal digits per word literal cost $3\cdot2^n/16$
with separators, larger from eighteen inputs onward.

For workspace, count sign-magnitude memory bits plus the final PC and
input-cursor widths. A diagram adds $5n+5$ bits to initial memory at
normalization pass 16, and a direct constant adds six. For packed memory
let $g(x)=\operatorname{bitlength}(x)-1$ be the gain from replacing zero
with an address. Entry and the retained ASCII reads add $1+5r$. For each
page add $g$ of each patched heap operand along its path, including the
page-record address when the heap is nonempty. For each word cell $a$
on that page with literal $v$, add
$g(a)+\max(g(a+1),g(v-1)+g(v-2)+1)$, and take the maximum over all words.

The first term in the maximum is reached when fetching the word. The
second is reached at window offset zero after the final jump changes cell
zero from −1 to −2. Other offsets only decrement the cursor. Before word
fetch, the largest page cursor occurs at the page end, itself a possible
fetch. With a single word and ignored reads, add five to the fetch term:
no guard clears scratch before the fetch. Earlier heap addresses are smaller; a temporary child address
before selection exceeds the selected one by at most one. Installing the
next address covers that potential extra bit. An ignored ASCII input can
add five bits before the first guard. In a multiword image only the
first root load precedes that guard; the two live fetch addresses cover
the load and scratch. The PC and input cursor reach their final widths on
every row.

## Best-case bounds

Either constant takes exactly $n+3$ commands on every row: $n$ reads,
one print, a jump and the terminal decrement. Every nonconstant tree and
packed lookup also executes an entry jump, all reads, a print and the
terminal decrement. This proves the command minimum for every $n$.

Through 64 inputs the same constants minimize characters and written bits.
Let $d=3n+6$. Form the cell sequence $C$ from the triples
$(-1,d+1,3i+3)$ for $0\le i<n$, followed by
$(-2,d,d-3,d+2,d+2,d+3,48,0,0,d,d,d+3)$.
For a sequence $X$, let $L(X)$ count its decimal characters including
single separators, and $B(X)$ sum its magnitude bit lengths (one for
zero) plus one per negative sign. The minima are $L(C)$ characters and
$B(C)+6+\operatorname{bl}(d+6)+\operatorname{bl}(n)$ bits.
The shared scratch changes from zero to an ASCII bit, gaining five bits.
The jump changes a zero to $-1$, gaining one more. The terminal decrement
preserves the digit's width. The instruction and input cursors peak at
the image length and $n$.

The following finite comparisons use only the layout at each arity.
For $1\le n\le64$, take the single-selector tree built by
`_CodeBuilder("01", n, [0])`. Keep its prefix through the preamble
(the first `builder.code + 3*n + 9` cells), replacing the two END
operands at indices 8 and 14 by zero. For this prefix $P$,
$L(P)\ge L(C)$ and $B(P)\ge B(C)+6$ throughout the range.
Every nonconstant tree contains that header and read block, one or more
selector decrements and the two loop controls. Retaining only the first
selector decrement gives operands at least as wide as in $P$.

For $8\le n\le64$ the packed image has $D=2^w+w-1$ dictionary cells
and $3n$ read operands. Each read's third operand exceeds $D$. Direct
substitution gives $2(D+3n)-1\ge L(C)$ and
$D+n(3+\operatorname{bl}(D))\ge B(C)+6$.
Both nonconstant layouts write memory and fall off images at least as
long in cells as the constant, so they also pay both cursor peaks.

For $n\ge65$ the exact minimum source length is $\min(L(C),L(P_1))$.
Here $P_1$ is a single packed word with its four selectors in the
first four input slots. Use the first 16 dictionary digits, reversed
and decoded, as the projected table: `1111011111110111`. This is
nonconstant, costs literal 22, and padding its essential inputs to
four recovers those same slots. At 50,000 inputs the constant costs
813,030 characters and the single word costs 719,931.

Every tree reads to $17+i$ instead of the constant's $3n+7$. Its
fall-through addresses are larger. Sum the possible decimal-digit
savings of the read destinations by powers of ten. The highest
threshold costs at most $n$ digits and all lower thresholds together
cost at most $(3n+7)/9$. The tree header alone has at least $n+17$
cells, costing at least $2(n+17)$ characters counting one separator
per cell. After paying for the read savings this covers the constant's
twelve trailing cells: they cost at most
$12(1+\mathrm{digits}(3n+9))+1$ including the negative sign.
The inequality holds at 65 and at each later decimal-width jump;
between jumps only the available allowance grows. Charging separators
this way adds one to both complete lengths.

For packed programs, read positions permute destination fields without
changing total length. The fixed code and directory prices are
nondecreasing as retained inputs are added, by the packed-price
comparison above. Every word literal takes at least two digits, so
one word at 22 attains the payload floor as well. If $P_1$ is shorter
than the constant, its tree is longer, and it passes the early tree
cutoff since even the packed dictionary exceeds that cutoff. The
generator therefore emits the winning candidate.

Constants also attain the exact workspace minimum above through
10,920 inputs. In fact every tree meets the constant workspace floor
for all $n\ge65$. Immediately after the reads, its $n$ distinct
initially zero destination cells have each gained five bits. As for
source length, sum the read-destination width savings over thresholds,
now powers of two. Those below $n$ sum to less than $2n$. At most
two others can contribute $n$ each since $3n+7<4n$. Thus the tree
has more than $n$ bits left from the gains, plus at least $n$ bits
of initial header. Together these cover $C$'s twelve trailing cells
and its six gained bits: $12(b(3n+9)+1)+6\le2n$ for $n\ge65$,
where $b$ is bit length. The entry decrement does not decrease the
header cost, and both cursor floors still hold.

For $65\le n\le10911$ the packed dictionary alone costs 98,332 bits.
In the read block, $-1$ and the destination (at least 4) cost at least
five bits per triple. The fall-through addresses are $65556+3i$ for
$i=1,\ldots,n$. Adding these three terms gives at least $B(C)+6$
throughout this range. The finite comparison needs only two running
sums: add $b(65556+3n)$ to the packed sum and $b(3n)$ to the
constant sum at each arity, then price the repeated operands and
twelve-cell tail directly. At 10,912 the packed floor is 338,396
memory bits against 338,406 for $C$. For larger arities with $L(P_1)\le L(C)$ the exact minimum is the
smaller of the constant workspace and
$B(P_1)+26+g(a)+g(a+1)+b(|P_1|)+b(n)$, where $a$ is its payload
address and $|P_1|$ counts cells. The fixed-layout monotonicity argument
for packed size applies equally to bit lengths, and literal 22 has
minimum width. Every fetch adds the entry bit, five bits per retained
read, and the gains at its two live addresses, each at least as wide
as in $P_1$. A multiword layout retains at least five inputs; a
single-word layout retains four and still holds the ignored byte.
Thus every packed row meets the displayed floor. For $P_1$ the fetch
dominates both later dictionary addresses (literal 22), and the tree
length bound ensures the generator selects the packed image. The same minimum holds whenever another single word of minimum bit
width wins its own tree race.

The packed floor also settles the nine arities immediately beyond
10,911. Substituting $n=10912,\ldots,10920$ in the displayed workspace
prices gives packed minus constant differences of 568, 558, 548, 538,
528, 518, 508, 497 and 483 bits. Hence the constant wins throughout.
At 10,921 its repeated read destination $3n+7$ crosses 32,768;
the constant costs 349,652 bits and the packed floor drops below it
at 339,201 bits.

In particular, use `1111111101111111` on the last four inputs. All four
are essential, so the ordinary tree races a single packed word. Literal
26 costs the same five bits as 22, and moving the read destinations
preserves both packed prices. At 25,906 inputs the emitted tree and packed
candidates cost 430,812 and 430,803 characters respectively. Through
50,000 inputs the packed length grows by exactly twelve per added
input: the ignored read costs twelve characters including its separator,
and all relocated decoder addresses retain six digits. The tree adds a
read with at least five digits in each address. Its aligned header
cannot shrink, and moving the four selectors and branch targets forward
cannot shorten any existing field. Hence the packed candidate keeps
winning throughout this interval and attains the workspace floor.
Beyond 50,000 inputs the packed candidate is shorter than the constant.
Put $k=\mathrm{digits}(3n+7)\ge6$. Switching every read destination to
cell 4 saves $n(k-1)$ characters. Moving the fall-through addresses
forward by 65,556 shifts the stride-three sequence by 21,852 terms.
Cancel the overlap. The last 21,852 addresses have at most $k+1$ digits
each, while the first 21,852 average at least four (all but the first
333 have at least four digits and more than 999 have five).
The dictionary and entry cost fewer than 131,120 characters. The four
retained destinations and the remaining decoder, directory, word and exit
have fewer than 200 fields, each costing at most $k+3$ with separator.
Thus the extra cost is at most $131120+21852(k-3)+200(k+3)$, below
$50000(k-1)$ for every $k\ge6$. The remaining workspace gap is
13,900–25,799 inputs.

For 25,889 through 25,905 inputs, wider single-word literals win first.
In the table, $F$ is the displayed single-word workspace floor (literal
22). Each winning literal of width $k$ costs $F+k-5$: its fetch term
$g(a+1)+5=22$ covers the later output term even for $k=11$.

| Inputs | Minimum bits | Winning literal |
| --- | --- | --- |
| 25,889 | $F+6$ | 1492 |
| 25,890–25,893 | $F+4$ | 406 |
| 25,894–25,895 | $F+3$ | 136 |
| 25,896–25,902 | $F+2$ | 120 |
| 25,903–25,905 | $F+1$ | 52 |

To verify the finite comparison, invert each dictionary pointer below
2048 to its reversed 16-bit table and omit constants. Project onto its
$m$ essential inputs. Placing these last maximizes the tree length:
only their read-cell operands move and all other fields retain their
widths. Padding a shorter projection can restrict these placements,
so this gives an upper bound; each winning literal uses all four inputs.
For the emitted decision nodes alone count decimal characters with a
separator per cell. Add $14m$ for the normalization triples and subtract
the literal's decimal width. All remaining terms of tree length minus
packed length are common at fixed arity. Throughout the interval the
late read cells have five digits and emitted node addresses six, so this
score is independent of arity. Its maxima at bit widths 5 through 11
are 138, 149, 201, 206, 236, 236 and 240, attained at literals
27, 52, 120, 136, 406, 757 and 1492. At each arity add the score
difference from 138 to the actual tree-minus-packed length for literal
27 on the last four inputs. The first width with a strictly positive
result gives the table. Literals of greater width already exceed the
winning fetch floor. A second word requires at least one more retained
read, replacing a three-bit destination by an eighteen-bit guard
address in the initial image. This alone exceeds the six-bit largest
premium. Direct substitution in the constant formula exceeds every
listed price, and the tree floor covers the constant.

The complete single-word comparison closes four more arities. Use the
same length score for all 65,534 nonconstant words. For literal $v$, a
lower bound on the premium over $F$ is
$b(v)-5+\max(0,b(v-16)+b(v-17)-1-22)$: every row fetches the word and
the final two dictionary addresses are smallest at offset 15. At premiums
0 through 10 the largest score is 240, at premiums through 16 it is
259, and over all words it is 263. Literal 5790 attains 259 at premium
11 and literal 21300 attains 263 at premium 17. For both, the largest
dictionary addresses (offset zero) have the same bit widths as the
smallest, so the workspace formula attains the lower bound on every row.

At 25,884 through 25,888 inputs the tree-minus-packed margins for
literal 27 are respectively −135, −124, −120, −116 and −105.
Adding the score difference from 138 excludes all single words at
25,884, gives $F+17$ at 25,885 and $F+11$ at 25,886 through 25,888.
A multiword layout adds at least 15 initial bits for a guard destination
and five for the extra literal, exceeding both premiums. The constant
workspace exceeds both by direct substitution.

No single word wins anywhere in the remaining gap. From 12,000 through
25,884 each added input costs the tree at least 15 characters for its
read, and all other fields are nondecreasing with the essential slots
placed last. The packed length grows by exactly twelve as above.
Thus even the longest placement loses throughout. For 10,921 through
12,000 the tree is bounded by its length at 12,000: literal 27 costs
193,184 characters there and every decision suffix plus normalization
costs at most $263+5$ (using the six-digit node address upper bound).
The single-word packed length already exceeds 251,500 at 10,921.

Two-word lookups attain the next fourteen minima. Let $F_2$ price the
two-word image with literals (27, 26), including its cursors and fetch
peak. In this range both payload addresses and their successors have
18 bits. The five retained reads and entry add 26 bits, and fetching
either word adds another 34. With literal widths summing to $k$, every
row therefore costs at least $F_2+k-10$. Taking the word of smaller
width attains this floor for the witnesses below: its width is at most
eight and its output term is below the fetch term of 17. Four or more
words add at least two five-bit payload cells and another retained
guard destination. The constant and tree floors exceed these prices.

| Inputs | Minimum bits | Literals in table order |
| --- | --- | --- |
| 25,871 | $F_2+7$ | 462, 216 |
| 25,872–25,875 | $F_2+6$ | 121, 406 |
| 25,876 | $F_2+5$ | 255, 90 |
| 25,877–25,881 | $F_2+4$ | 90, 89 |
| 25,882–25,883 | $F_2+3$ | 90, 51 |
| 25,884 | $F_2+2$ | 90, 27 |

Enumerate ordered dictionary literals $u,v$ with $b(u)+b(v)\le17$,
where $b(x)$ denotes bit length. Concatenate their reversed dictionary
windows and require five essential inputs, the generator's condition
for a two-word candidate. Place these last to maximize tree length.
Count decision-node characters with separators and subtract the decimal
widths of both literals. Normalization is common to all five-input
projections. For width sums 10 through 17 the maximum scores are
183, 194, 227, 238, 271, 275, 304 and 309. The first two are attained
by (27, 26) and (52, 27); the remaining witnesses appear in the table.
Comparing their emitted lengths gives first strict tree defeats at
25,891, 25,889, 25,884, 25,882, 25,877, 25,876, 25,872 and 25,871,
respectively, within the interval 25,870–25,891. The packed length adds
twelve characters per input and the tree adds at least fifteen, as in
the single-word comparison. Larger width sums exceed every listed price.

For two words let $z=\min(u,v)$. Every row costs at least $F_2$ plus
$b(u)+b(v)-10+\max(0,b(z-16)+b(z-17)-18)$: even at offset 15 the
output term can exceed the 17-bit fetch term. Enumerating width sums
through 22 suffices for premiums through 12. At premiums 8 through 12
the maximum scores are 314, 314, 338, 343 and 348 respectively.
At 25,865 through 25,870 inputs the tree-minus-packed margins for
(216, 406), score 309, are −35, −31, −20, −16, −12 and −1.
The first strictly winning score gives the following minima. In each
case selecting the smaller literal keeps the output term within the
fetch peak even at offset zero. Four or more words already add at
least 25 initial bits over the two-word floor before any literal premium.

| Inputs | Minimum bits | Literals in table order |
| --- | --- | --- |
| 25,865 | $F_2+12$ | 5724, 406 |
| 25,866 | $F_2+11$ | 390, 2684 |
| 25,867–25,869 | $F_2+10$ | 390, 1365 |
| 25,870 | $F_2+8$ | 408, 406 |

The last six two-word minima are:

| Inputs | Minimum bits | Literals in table order |
| --- | --- | --- |
| 25,859–25,860 | $F_2+26$ | 5790, 19549 |
| 25,861 | $F_2+25$ | 9410, 5790 |
| 25,862–25,864 | $F_2+14$ | 31960, 406 |

To enumerate all ordered pairs, price each distinct nonconstant
aligned slice of 32, 16, 8, 4 or 2 bits at $30-5H$, where $H$
counts its constant halves. This includes both the branch and a
fall-through jump. Deduct eleven for each nonroot slice first seen
on a one edge: the builder emits its body there without a jump.
First occurrences follow right-to-left order among aligned slices
of the same width, since the builder visits one first and a repeated
parent introduces no new children. Subtract both literal widths in
decimal characters to obtain the score.

Compute the two half scores separately, omitting incoming-edge
discounts at their roots. Add the root price and subtract eleven
if the one half is nonconstant. For each common slice remove its
price once and restore eleven if its first occurrence in the zero
half had a one-edge discount. The one half was visited earlier.
Every overlap correction reduces the score, so independent half
scores also bound a pair before checking intersections. Require
distinct halves and all four lower inputs essential in their union.

The maximum scores at premiums through 13, 14, 24, 25 and 26 are
348, 366, 366, 371 and 384; 384 is also the unrestricted maximum.
For the score-366 witness the emitted tree minus packed lengths at
25,858 through 25,864 are −20, −16, −12, −1, 3, 7 and 18.
The table follows by strict length comparison and the preceding
smaller-literal workspace bound, attained by selecting that literal
at offset fifteen. Directly pricing the all-22 four-word layout at
these arities gives a workspace floor of $F_2+62$, also covering
larger layouts. At 25,858 even score 384 loses by two characters;
the read-length increments above exclude two words back to 12,370.

Four-word lookups attain the minimum at 25,813 through 25,858
inputs. Let $F_4$ be the all-22 four-word initial image in bits,
plus 31 for entry and the six retained reads, 34 for the live fetch
addresses, and the final PC and input-cursor widths. Each row costs
at least $F_4+s$, where $s=\sum_{i=1}^4(b(v_i)-5)$. At 25,825 through 25,858 the smallest listed literal is at most
424, so its output addresses fit within the fetch peak and attain this floor. Through 25,829 the eight-word
floor is $F_4+82$ by direct pricing of the two all-22 layouts at each
arity; larger layouts cost at least as much. From 25,830 onward the
four extra five-bit payload cells alone exceed every listed premium.

| Inputs | Minimum bits | Dictionary literals in table order |
| --- | --- | --- |
| 25,825–25,827 | $F_4+20$ | 974, 2956, 225, 773 |
| 25,828 | $F_4+18$ | 480, 424, 797, 710 |
| 25,829 | $F_4+17$ | 225, 472, 933, 710 |
| 25,830–25,832 | $F_4+16$ | 225, 216, 974, 773 |
| 25,833 | $F_4+14$ | 225, 112, 480, 710 |
| 25,834–25,835 | $F_4+13$ | 241, 225, 462, 216 |
| 25,836–25,837 | $F_4+12$ | 225, 112, 974, 113 |
| 25,838–25,839 | $F_4+11$ | 98, 121, 209, 406 |
| 25,840 | $F_4+10$ | 98, 121, 472, 112 |
| 25,841–25,844 | $F_4+9$ | 98, 121, 209, 112 |
| 25,845 | $F_4+8$ | 121, 27, 98, 406 |
| 25,846–25,848 | $F_4+7$ | 27, 90, 225, 112 |
| 25,849–25,851 | $F_4+6$ | 121, 27, 98, 112 |
| 25,852–25,853 | $F_4+5$ | 35, 27, 90, 89 |
| 25,854–25,858 | $F_4+4$ | 26, 27, 89, 90 |

Use the two-word slice score on all 64 rows, subtracting all four
literal digit counts. For premiums through $s=0,\ldots,10$ the
maximum scores are 345, 356, 389, 400, 433, 444, 470, 480, 491,
513 and 523. To reproduce them, group ordered literal pairs by
their bit premium. Combine two groups whose premiums sum to $s$,
requiring six essential inputs. The sum of their independent scores
plus 25 bounds the combined score: the new root costs at most 25
after its incoming-edge discount for a new nonconstant one child
or its one-digit jump to a constant. Overlapping slices only lower
the sum as above. Sorting each group by decreasing score therefore
allows early termination against the best score already attained.

With the six essential slots last, literals (22, 25, 27, 30) score
294. Their emitted lengths give minimum strictly winning scores of
517, 513, 509, 498, 494, 490, 479, 475, 471, 460, 456, 452, 441,
437, 433, 422, 418, 414 and 403 at the successive arities. At
25,839 the threshold is 528, above every score through premium ten.

At premiums through 11 to 16 the successive maximum scores are
534, 547, 562, 567, 569 and 587. In the pair comparison, subtract
the exact overlap charge for common two- and four-bit slices before
examining larger slices. The earlier pair in table order loses its
slice charge, less eleven if it first reached the slice on a one
edge. Omitting all larger overlap charges still bounds the score.
At 25,830 through 25,839 the winning thresholds from the same
anchor are 585, 574, 570, 566, 555, 551, 547, 536, 532 and 528.

At charges 17, 18 and 19 the maximum scores are 592, 597 and 603. For a
fixed total charge, group the cheaper pairs by their mask of nonconstant
two- and four-bit slices. Before joining a more expensive pair, bound
each partner group by its maximum score minus the shared slice prices,
discounting every shared price by eleven. This covers either order.
The exact overlap comparison above then prices the surviving pairs.
At 25,825 through 25,829 the winning thresholds are 612, 608,
604, 593 and 589. The charge-19 maximum ties the tree at 25,827;
the charge-20 witness scores 616.

**At 25,813 through 25,824 the four-word minima are as follows.**
The table lists the premium over $F_4$, the winning score threshold,
and the score ceiling at one bit below the minimum. Each native run
selects the smallest literal at offset fifteen. The largest premium
is 44, below the eight-word floor. One and two words lose the length
race, and the constant and tree workspace floors exceed these peaks.

| Inputs | Extra bits | Threshold | Cheaper score ceiling | Winning literals |
| ---: | ---: | ---: | ---: | --- |
| 25,813 | 44 | 688 | 686 | 27341, 15229, 9914, 5710 |
| 25,814 | 33 | 684 | 680 | 10829, 422, 32720, 28305 |
| 25,815 | 31 | 680 | 672 | 1773, 374, 32632, 61406 |
| 25,816 | 30 | 669 | 667 | 1949, 422, 32720, 32208 |
| 25,817 | 28 | 665 | 662 | 1245, 406, 3860, 61134 |
| 25,818 | 27 | 661 | 654 | 1245, 406, 1837, 58798 |
| 25,819 | 26 | 650 | 649 | 398, 1365, 6852, 8012 |
| 25,820 | 25 | 646 | 644 | 1245, 406, 7732, 3996 |
| 25,821 | 24 | 642 | 636 | 1245, 406, 3941, 4044 |
| 25,822 | 23 | 631 | 626 | 121, 390, 1829, 58906 |
| 25,823 | 23 | 627 | 626 | 121, 390, 1829, 58906 |
| 25,824 | 22 | 623 | 621 | 121, 390, 7732, 7004 |

For four literals of total bit charge $p$ and smallest literal $z$,
the fetch and output terms give a workspace premium of at least
$p+\max(0,b(z-16)+b(z-17)-18)$, as for two words above.
To bound the score at premium at most $B$, enumerate $p\le B$.
One word must have output surcharge at most $B-p$.

Start with the decision ceiling 707 before literal digits. The 64-,
32-, 16- and eight-bit levels contribute at most $30+49+98+196$.
The two-bit level contributes at most 40. A distinct nonconstant
nibble contributes $19-5H$ plus eleven if first seen on a zero edge,
where $H$ counts constant halves. All fourteen base prices sum to
206; at most eight zero edges can earn the bonus. These allowances
total 707.

For each 16-bit word record its charge, mask of nonconstant nibbles
and the following deduction. Charge its decimal digits and five for
each constant byte. At the byte level remove the full slot price
(30 on a zero edge, 19 on a one edge) for a constant byte or a byte
already seen to its right in the word. Otherwise deduct five per
constant nibble. At the nibble level deduct eleven for every zero-edge
slot that is constant or already seen in the word to its right.
Ignoring repetitions across word boundaries gives an upper bound.

For each charge and mask keep the smallest deduction. Combine words
by adding charges and deductions and taking the union of their masks.
Restrict one of the four word choices to the allowed output surcharge;
the bound is symmetric in the four words. Finally deduct $19-5H$
for each absent nonconstant nibble. Maximizing the resulting score
over the allowed charges gives the cheaper ceilings in the table
except at 25,822–25,824. There the exact pair comparison above gives
maximum scores 616, 621 and 626 through charges 20, 21 and 22.
It suffices to retain pairs whose deductions and the least possible
partner deduction, including missing nibble prices, can reach the
score under test. The known charge-19 control scores 603.

Four-word lookups cannot win anywhere from 12,370 through 25,812.
At six retained inputs the nonconstant slice counts from root to
bottom are at most 1, 2, 4, 8, 14 and 2. With $P$ parents and $C$
nonconstant children, charge $19P+11\min(P,2P-C)$ before saving
five per constant half. At full counts this totals 787. The fourteen
four-bit patterns have twelve constant halves in total; the two
two-bit patterns have four. Using full counts bounds smaller sets:
adding a parent gains at least 30 before its at most ten in
constant-half savings and costs at most eleven in the preceding
level's jump allowance. Subtracting the eighty saved characters
and at least eight literal digits bounds the score by 699. Equality
requires four two-digit literals, hence premium at most eight and
score at most 491. At 25,812 the winning threshold is 699. Moving
to smaller arities only worsens the length comparison by the read
increments above.

In the open workspace interval, the length race excludes the following
packed layouts. The last column gives the tree upper bound minus the
packed lower bound at the listed endpoint.

| Retained inputs | Excluded from 12,370 through | Character margin |
| ---: | ---: | ---: |
| 7 | 25,745 | −1 |
| 8 | 25,633 | −2 |
| 9 | 25,411 | −2 |
| 10 | 24,960 | −4 |
| 11 | 24,046 | −2 |
| 12 | 22,873 | −1 |
| 13 | 21,030 | −6 |
| 14 | 17,430 | −5 |

Use the prefix and nonconstant suffix count caps at each level.
Bound the END address by the exact preamble plus
$3\sum(P+\min(P,2P-C))$ cells, and let $t$ be its decimal width.
Price the preamble with the retained reads last. At each level charge
$(13+t)P+(5+t)\min(P,2P-C)$ characters. At slice widths two, four
and eight subtract $t-1$ per constant half, taking the cheapest
patterns up to the count cap. At width sixteen also charge each
distinct literal's extra digits above two to the packed length:
take the cheapest combined half and digit penalties from the actual
dictionary. Increasing a count gains at least $18+2t$ before
penalties, loses at most $5+t$ at its parent, and costs at most
$2(t-1)+3$ in penalties, so using the full caps bounds the score.
Compare with the emitted layout priced at literal 22 in every
position. Through each endpoint the tree ceiling grows at least
fifteen characters per added read, against twelve in the packed
floor; the aligned header and END width cannot shrink.

For eight words the decision-node ceiling before literal digits is
1165, including the constant-half savings at the two bottom levels.
Every dictionary word with literal below 1000 has a constant
four-bit quarter (the first literal without one is 4378).
Charge four literal digits per word. For each cheaper position,
select a byte containing such a quarter. A distinct nonconstant
selected byte saves five characters on its constant half. A
constant or repeated selected byte uses one of the missing slots
from the sixteen-byte cap, saving at least $30-11=19$ before
constant-half discounts at that level. Even after paying the one
or two missing literal digits, any cheap position saves at least
three against the four-digit charge. If all words cost at least
four digits, a missing byte or constant nibble saves at least five.
With neither, all sixteen bytes occur with nonconstant halves, and the
first byte's one edge discovers a new nibble, saving eleven from
the sixteen allowed jumps. Hence the score is at most
$1165-32-3=1130$. At 25,748 the anchor (22 through 29 in order)
scores 567 and needs 1132 to win; eight words therefore lose
through that arity.

From **25,750 through 25,812 inputs the minimum uses exactly eight
words**. Let $F_8$ price the all-22 eight-word initial memory, the
36-bit entry and retained-read gain, the 34-bit fetch gain and the
final cursors. Each row below gives an attained upper bound from
its first winning arity onward in this interval.

| First inputs | Upper bound | Literals in table order |
| ---: | --- | --- |
| 25,750 | $F_8+82$ | 6430, 6974, 4986, 53836, 15882, 37008, 11262, 30816 |
| 25,756 | $F_8+53$ | 713, 906, 3012, 3933, 1904, 3435, 3860, 3094 |
| 25,767 | $F_8+32$ | 458, 392, 494, 281, 280, 457, 304, 407 |
| 25,792 | $F_8+16$ | 85, 84, 115, 112, 83, 68, 98, 113 |

Their scores are 1123, 1084, 1016 and 857; their first winning
length margins are 7, 6, 3 and 7 characters. Select the smallest
literal at offset fifteen. The respective native peaks at those
endpoints are 669,650, 669,759, 669,991 and 670,550 bits. Shorter
layouts lose the length race throughout. Sixteen words already
cost at least $F_8+122$ by direct layout pricing, and the constant
and tree floors exceed $F_8+82$ throughout.

For a lower bound at smaller arities, pool both nonconstant two-bit
patterns. Optionally include the four-bit patterns with exactly one
one, or all fourteen nonconstant four-bit patterns. Charge each
pooled pattern once at its full price $30-5H$, where $H$ is
its number of constant halves. For each literal, sum the unpooled
pattern prices within that word, deducting eleven when the first
occurrence is on a one edge, then subtract its decimal digit count.
Ignoring overlap between words only increases this score.

Let $A_b$ be the largest such word score at bit charge
$b=\operatorname{bitlength}(v)-5$. Starting with $D_0(p)=0$, take
$D_{i+1}(p)=\max_{0\le b\le p}(D_i(p-b)+A_b)$ over represented
charges. Add the pooled prices and 373 to $D_8(p)$: the root and
the two, four and eight aligned slices down to width sixteen cost
at most $30+49+98+196$. The ceiling excludes all tables with total
charge at most $p$ when it falls below the winning threshold.

| Inputs | Four-bit patterns pooled | Excluded charge $p$ | Score ceiling | Winning threshold |
| ---: | ---: | ---: | ---: | ---: |
| 25,750 | All | 47 | 1113 | 1117 |
| 25,751 | All | 43 | 1109 | 1113 |
| 25,754 | All | 29 | 1093 | 1094 |
| 25,760 | Single one | 19 | 1048 | 1056 |
| 25,765 | Single one | 17 | 1021 | 1022 |
| 25,770 | None | 15 | 993 | 995 |
| 25,776 | None | 13 | 954 | 957 |
| 25,782 | None | 11 | 915 | 919 |
| 25,786 | None | 9 | 876 | 889 |
| 25,790 | None | 8 | 865 | 866 |

Each exclusion extends back to 25,750 by the read-length increments.

The following tables lower the upper bound further. Each wins from
the listed arity through 25,812. The peak is measured at its first win.

| First inputs | Extra bits over $F_8$ | Peak bits | Literals in table order |
| ---: | ---: | ---: | --- |
| 25,751 | 74 | 669,665 | 5054, 12837, 8889, 4101, 9370, 27076, 6194, 3630 |
| 25,754 | 58 | 669,718 | 114, 46588, 6218, 43079, 881, 454, 1541, 61854 |
| 25,760 | 42 | 669,840 | 241, 4048, 985, 1390, 674, 1949, 494, 1381 |
| 25,765 | 36 | 669,949 | 161, 7996, 432, 226, 10462, 209, 645, 35 |
| 25,770 | 28 | 670,056 | 638, 27, 416, 35, 353, 1941, 241, 805 |
| 25,774 | 23 | 670,143 | 496, 27, 677, 217, 28, 98, 480, 710 |
| 25,776 | 21 | 670,187 | 249, 1510, 112, 27, 29, 218, 966, 113 |
| 25,780 | 18 | 670,276 | 224, 28, 345, 98, 35, 422, 400, 27 |
| 25,782 | 16 | 670,320 | 209, 121, 27, 472, 98, 454, 28, 35 |
| 25,786 | 13 | 670,409 | 29, 98, 121, 416, 241, 27, 28, 112 |
| 25,790 | 12 | 670,500 | 29, 27, 241, 98, 121, 28, 470, 35 |
| 25,792 | 11 | 670,545 | 249, 28, 27, 29, 98, 454, 113, 26 |
| 25,794 | 10 | 670,590 | 28, 26, 98, 29, 27, 472, 121, 81 |
| 25,798 | 9 | 670,681 | 27, 249, 29, 28, 113, 98, 51, 35 |
| 25,800 | 8 | 670,726 | 241, 29, 98, 89, 26, 28, 52, 27 |
| 25,803 | 7 | 670,794 | 28, 98, 29, 27, 54, 26, 113, 89 |
| 25,806 | 6 | 670,862 | 26, 89, 24, 29, 28, 27, 98, 113 |
| 25,810 | 5 | 670,953 | 52, 28, 23, 106, 26, 29, 27, 89 |

**The minimum is $F_8+5$ from 25,810 through 25,812.** To exclude
cheaper tables throughout the eight-word interval, split each into
ordered four-word halves. Enumerate every half with at most four
extra literal bits, charging each literal its bit length minus five.
Compute its standalone score by the aligned-slice rule above. Group
halves by total charge and a mask of the aligned slices they contain:
the two nonconstant bit pairs and the four- and eight-bit patterns
with exactly one zero. Keep the highest score in each group.

Combine groups whose charges sum to at most four. For every shared
mask bit deduct at least nine characters for a pair and fourteen for a
longer slice: the one half owns the shared body. Adding the root
allowance of 25 gives ceilings 617, 648, 681, 712 and 745 by total
charge. For two nonconstant halves the root adds only 19 after the
one-edge discount. A constant half needs four copies of 34 or 50, exhausting the
four-bit charge. Its partner scores at most 345 at zero charge, so
even the full root allowance cannot reach 729.
For group pairs still reaching 729, revisit each zero half and deduct
eleven more for every shared mask bit whose first occurrence there
was on a zero edge. The largest surviving ceiling is 717. All tables
with charge at most four therefore miss the threshold of 729 at
25,812 and the higher thresholds at smaller arities. The final witness
scores 742 and uses exactly five extra bits.

**The minimum is $F_8+6$ from 25,806 through 25,809.** At five
extra literal bits the maximum score is 743. Use the same half
groups at total charge five. A constant half leaves at most one bit
for its partner, whose standalone score is at most 356. For two
nonconstant halves, add 19 to the zero-half score and the maximum
one-half score in the partner group. Deduct the shared mask charges
and zero-edge discounts above. Retain sums of at least 743, replace
the partner maximum by each actual one-half score, and apply the
same cutoff. Pricing the full tables for the 3,016,008 surviving
ordered pairs gives maximum 743, attained by
81, 90, 28, 29, 53, 26, 23, 27. The threshold is already 748
at 25,809. The six-bit witness scores 770 against a threshold of
767 at 25,806 and wins through 25,809.

**The minimum is $F_8+7$ from 25,803 through 25,805.** At six
extra literal bits the same group bound gives 809. A constant half
leaves at most two extra bits for its partner, which scores at most
389. With cutoff 770, exact pricing of the 11,787,264 surviving
ordered pairs gives maximum 770, attained by the six-bit witness
above. It ties the tree at 25,805, where a packed win requires 771.
The seven-bit witness scores 787 and wins against thresholds 786,
775 and 771, respectively.

**The minimum is $F_8+8$ from 25,800 through 25,802.** At seven
extra literal bits the group bound is 840. A constant half leaves at
most three extra bits for its partner, whose score is at most 400.
With cutoff 787, exact pricing of the 157,773,040 surviving ordered
pairs gives maximum 787, attained by the seven-bit witness above.
The eight-bit witness scores 806 against thresholds 805, 794 and 790
and attains peaks of 670,726, 670,749 and 670,772 bits respectively.

The constant workspace formula also wins from 10,921 through 11,792
inputs. First exclude packed winners with at most fourteen retained
inputs. At tree depth $d$ there are at most $2^d$ prefixes and only
$2^{2^{14-d}}-2$ distinct nonconstant suffixes. Summing the smaller
counts for $0\le d<14$ gives 2,317 decision nodes. Fewer essential
inputs only reduce the bound. Each node costs at most 19 characters
including separators, plus at most 11 for its fall-through jump.
Read cells have five digits or fewer; even six cells per node leave
all branch addresses below one million.

For a reproducible length comparison, take the tree header with both
END fields replaced by 999999 and count the actual read triples.
Allow 14 characters per selector decrement, 30 for the two loop
controls and 13 for the terminal triple, counting separators and
subtracting the last one. Add $30\cdot2317$ for the nodes.
Compare at each arity with the single-word length floor of 251,521
at 10,921 inputs, adding $6+\mathrm{digits}(65556+3n)$ for each new
read. Other packed fields have nondecreasing widths. The tree upper
bound stays below the packed floor throughout; at 11,792 the lengths
are 259,223 and 261,413 respectively.

A packed winner therefore retains at least fifteen inputs. At 10,921
inputs the fifteen-input layout with all 2,048 payload literals priced
at 22 has 359,967 initial memory bits, first payload address 104,580
and 106,631 cells. Adding inputs or retained selectors cannot shrink
the old fields by the layout comparison above. Each new read adds at
least $5+b(65556+3n)$ initial bits. Every row gains at least 76 bits
from entry and the fifteen retained reads, and 32 more from the two
live fetch addresses. Add the 17-bit PC and $b(n)$ cursor. Subtracting
the constant formula gives a packed workspace surplus of 10,454 bits
at 10,921, falling to two bits at 11,792. The constant witnesses use
349,652 and 379,266 bits at those endpoints.

Accounting for distinct dictionary words extends the constant minimum
through 12,311 inputs. Let $D$ be the number of distinct literals for
$r$ retained inputs. Above the all-22 layout, their combined excess
is at least the sum for literals $22,\ldots,21+D$, both in bits and
in decimal characters. All remaining words cost at least as much as 22.

At depth $d$ let $h=r-d$. Bound the number $N_d$ of distinct nonconstant
nodes by the smaller of the prefix and suffix counts above. For $h\ge4$
also cap it at $D^{2^{h-4}}$: each suffix concatenates that many words.
For $h<4$ cap it at $2^{4-h}D$, the number of aligned slices.
Set $N_r=0$. Of $P$ parent nodes with $C$ distinct nonconstant children,
at least $C-P$ children must first be emitted on a fall-through edge.
Thus at most $\min(P,2P-C)$ parents need a fall-through jump.
With $t$ decimal digits in the largest address, charge
$(13+t)P+(5+t)\min(P,2P-C)$ characters per level.
At the last level subtract $(2t-2)P$ since both edges target one-digit
print gadgets. Substituting the node caps gives an upper bound: increasing
one count gains at least its branch cost and loses at most one jump at
the preceding level, including at the last level. Bound $t$ by pricing
six cells per node after the preamble, including the final triple.

For each arity 11,793 through 12,311 and each $r=5,\ldots,15$, start
the packed length and workspace floors with its all-22 layout at 10,921.
Use the read increments and fetch gains above with $r$ retained reads
and the corresponding payload address and PC width. Cap $D$ at the
largest count whose bit excess still fits the constant's workspace and
at the number of payload cells. Find the first count whose tree upper
bound exceeds the all-22 length floor. If such a count exists, charge
its decimal excess to every possible packed winner. Even at the largest
affordable count the tree then fits. At 12,311 and $r=15$ the first
count is 1,269 and the largest is 1,351: the tree costs at most 287,738
characters against a packed floor of 287,743. Single words already lose
the length race. The sixteen-input workspace floor exceeds the constant
throughout (by 14,294 bits at 12,311) and covers all larger layouts.
The endpoint constants use 379,300 and 396,912 bits.

Literal-specific node costs extend the constant minimum through 12,364
inputs. Use the same headers and packed floors. For five through
fifteen retained inputs, all tree addresses fit five digits. Above
the 16-bit word level, bound fall-through jumps by $2P-C$; at and
below it use $P$. Each distinct nonconstant word therefore adds at
most 18 characters: 18 for its branch and ten for its jump, less ten
at its parent level. Each constant byte half saves four characters
because the edge targets a one-digit print gadget. At the eight- and
four-bit levels apply the same saving per constant half, taking the
smallest savings among the possible nonconstant patterns up to the
level's node cap. At the two-bit level both edges target gadgets.
These per-node prices stay positive, so using the full caps at the
lower levels gives an upper bound.

For each nonconstant dictionary literal $v$, take cost $b(v)-5$ and
value $18-4H(v)-(\mathrm{digits}(v)-2)$, where $H(v)$ counts its
constant byte halves. The final subtraction charges its extra digits
in the packed source. Count each distinct literal once. Bound their
total value by admitting the zero-cost literals, then filling the
remaining workspace allowance in decreasing value per bit, allowing a
fraction of the last literal. Also cap the value at 18 per word position.
Adding this to the tree length bound with the word count set to zero
still fits the all-22 packed length at each arity 12,312 through 12,364.
At 12,364 the fifteen-input comparison has 16 characters to spare;
larger layouts exceed the constant workspace. The endpoint constants
use 396,946 and 398,714 bits.

The constant minimum extends through 12,369 inputs. At fifteen
retained inputs the byte level allows all 254 nonconstant bytes.
For each such byte $s$ absent from the zero halves of the selected
words, deduct ten characters. If $s$ occurs as a one half, its first
visit there falls straight into its body, saving a ten-character
jump previously charged to that word. Distinct bytes save distinct
jumps. If $s$ never occurs, omit its byte node, previously charged
at least $28-2\cdot4=20$ characters.

For the fractional word bound let $A$ be the available bits, $c_v$
and $V_v$ the preceding cost and value, and $\lambda=8/3$ characters
per bit. The upper bound $\lambda A+\sum_v\max(0,V_v-\lambda c_v)$
pays a deficit of $\max(0,\lambda c_v-V_v)$ for each selected word
with negative net value. Thus for byte $s$ deduct the lesser of ten
and the smallest deficit among words with zero half $s$. These word
sets are disjoint. The zero half is the low byte of the integer
word before dictionary lookup. The deductions total 168 characters.

For $n=12365,\ldots,12369$, price the all-22 layout directly at
each arity, with its actual decoder and directory fields. Use the
five-digit tree header with END bounded by 99999 and the actual
read and normalization triples on the last retained inputs.
At fifteen retained inputs the corrected tree ceilings beat the
packed length floors by at least 155, 120, 79, 44 and 9 characters,
respectively (round the ceiling down to an integer). For five through
fourteen retained inputs the preceding word bound already suffices;
at sixteen the workspace floor exceeds the constant by at least
13,598 bits and covers all larger layouts. The endpoint constant-zero
runs attain 398,748 and 398,884 bits.

**Packed workspace first beats the constant at 12,370 inputs.** From
12,370 through 13,680 it uses fifteen retained inputs. Put
$d=n-12370$, $F=391984+22d$ and
$K=-55407+45\lfloor d/3\rfloor+9(d\bmod3)$. The minimum is $F+A$,
where $A$ is the least integer with
$K+8A-((-A)\bmod6)\ge3$ (residues are 0 through 5).
The endpoint minima are 398,911 and 425,276 bits.

Here $F$ prices the all-22 layout, entry, retained reads, live fetch
and final cursors as above. Another read costs 22 initial bits.
Sixteen or more retained inputs add at least 2,048 five-bit payload
cells, exceeding $A\le6927$. Up through fourteen, the length
exclusions above apply. Every tree meets the constant floor; the
packed witness beats it by seven bits at 12,370 and by more thereafter.

To bound tree length minus packed length at workspace at most $F+A$,
use the preceding word costs $c_v$ and values $V_v$ and put
$g_v=3V_v-8c_v$. The sum of positive $g_v$ over nonconstant words
is 13,643. At 12,370 the five-digit tree ceiling with the word count
zero is 22,838 characters below the all-22 packed length. Each further
read adds 15 tree characters and twelve packed characters. Every third
read adds three zero cells to the aligned tree preamble, another six
characters. All other field widths stay fixed.

For a nonconstant byte $s$, a first visit on a zero edge requires
a selected word with low byte $s$ and high byte different from $s$:
the builder visits the high byte first. Without such a word, deduct
ten characters for the first visit on a one edge or at least twenty
for an absent byte. In units of one third of a character, omitting
word $v$ costs $\max(0,g_v)$ and selecting it costs $\max(0,-g_v)$
against the sum of positive gains.

Group words by low byte. Within each group minimize loss by total
charge modulo six and a flag for selecting a word with unequal
bytes. Start at zero residue with the flag clear. Omitting a word
adds its omission loss; selecting it adds its selection loss, advances
the residue by $c_v$, and sets the flag for unequal bytes. Charge
30 for a clear final flag in groups 1 through 254. Add group minima
with residues modulo six. In residue order the losses are
536, 541, 540, 539, 538 and 537. Unused bits or bits spent on
repeated or constant words cost eight units each and cannot lower
these minima. Thus three times the length margin is at most
$K+8A-((-A)\bmod6)$. A packed win requires at least three.

For an attaining table take, for each low byte 1 through 254, the
unequal-byte word minimizing $(\max(0,-g_v),v)$ in lexicographic
order. Together with all positive-gain words these give 1,000 distinct
literals of total charge 4,326. Set $e=(-A)\bmod6$ and
$j=(A-4326-5e)/6$. Add the smallest $j$ remaining literals with
$(c_v,V_v)=(6,16)$ and the smallest $e$ with $(c_v,V_v)=(5,13)$.

Order the 254 byte representatives by increasing literal, inserting
26 immediately after the first (35), then append the other selected
literals in increasing order. In right-to-left visitation order, take
a fresh literal from this list in all 1,024 zero positions and the
first $D-1024$ one positions, where $D=1000+j+e$. Fill the remaining
one positions with 26. All six residues occur; $1025\le D\le1434$.
The distinct zero words give distinct pairs and hence distinct larger
blocks. In representative order every new nonconstant byte, nibble
and two-bit slice is first visited on a zero edge. The emitted tree
therefore attains the margin bound. Place the fifteen selectors last
and select literal 26 at offset fifteen: its output addresses fit
under the fetch peak. The emitted length comparisons and row executions
attain the formula at every arity in the interval.

**From 13,681 through 13,784 inputs the exact minimum is $F+A$.**
Keep $d$ and $F$ as above and let
$B=-22838+15\lfloor d/3\rfloor+3(d\bmod3)$ be tree length minus
packed length before word gains. Take the least integer $A$ satisfying
both $B+3A+2877\ge1$ and $B+4A-1511\ge1$. The endpoint minima are
425,295 and 427,413 bits. The length exclusions through fourteen
retained inputs and the workspace floor from sixteen still apply.

To see why the distinct word count matters, let $D$ count nonconstant
words and $P\le1024$ count nonconstant 32-bit parents. Their preceding
length allowance is $38P-10D$, with $P$ set to 1024. The actual
parent price is at most $28P-h$: the first one's child either falls
through to a new word ($h=10$) or jumps to a constant ($h=4$).
Omitting a parent can restore at most ten characters at the level
above. Thus the previous ceiling exceeds the actual price by at least
$10(1024-D)+18(1024-P)+h$ whenever this is positive.

Use $(L,M)=(3,2)$ or $(4,7)$ and credit each distinct word with
$g_v=V_v+M-Lc_v$. Subtract $1025M$ from the total allowance. For
$D\ge1025$ the count adjustment only increases the ceiling. For
$D<1025$ the parent saving pays $M(1025-D)$. In the constant-child
case a constant literal also consumes at least one bit outside the
nonconstant word charges, contributing $L$ to the allowance; here
$4+L\ge M$.

For each nonconstant low byte deduct the least loss $\max(0,-g_v)$
among words with unequal bytes and that low byte, capped at ten as
above. The sums of positive gains and byte deductions are respectively
5,128 and 201 for the first pair, and 6,002 and 338 for the second.
Including $LA-1025M$ gives the two margin ceilings in the formula.

For attainment use the first pair when $A\ge4388$, the second
otherwise. Include every positive-gain word. For each nonconstant
low byte choose an unequal-byte representative minimizing loss,
preferring an already included positive word. Break remaining ties
by smaller bit charge, then smaller literal. This gives 1,000 words
of total charge 4,263 or 4,196 respectively. Fill 25 slots with
zero-gain words. With the cheapest fillers the starting charges are
4,388 and 4,321.

Raise the charge one bit at a time to $A$. In increasing low-byte
order switch a representative to the cheapest literal of the next
charge with the same loss and inclusion preference. There are 63
such switches for the first pair and 67 for the second. Choose the
fillers after these switches, in increasing charge and literal order.
For the first pair a further 25 increments are available by replacing
charge-five fillers with charge-six fillers of zero gain.

Visit the representatives in literal order, inserting 26 after 35,
then visit the remaining selected words in literal order. Use fresh
words for the first one position and all 1,024 zero positions; use
26 for every subsequent one position. At all 104 arities the emitted
margin attains the applicable ceiling, and selecting 26 at offset
fifteen attains the stated workspace.

**From 13,785 through 13,899 inputs the minimum is $F+A$**, where
$F$ and $B$ are as above and $A$ is the least integer satisfying
$$5B+23A-20518-3((A-4196)\bmod5)\ge5.$$
The endpoint minima are 427,435 and 429,818 bits. The same layout
floors exclude sixteen or more retained inputs, the length comparison
excludes fourteen or fewer, and the witnesses beat the constant.

Use the preceding distinct-count bound with $M=10$, pricing one bit
at $23/5$ characters. When the first one child of a 32-bit parent is
nonconstant, it saves ten characters. In fifths of a character, put
$g_v=5(V_v+10)-23c_v$; the positive gains sum to 32,632. Repeat
the low-byte group minimization modulo five: a missing unequal-byte
representative costs 50 and an unused bit costs 23. The losses in
residue order are 1,912, 1,900, 1,903, 1,906 and 1,909. Subtract
these and $5\cdot1025\cdot10$ from $5B+23A+32632$ to get the
displayed margin ceiling.

If the first one child is constant, its jump saves four characters.
A missing 32-bit parent already saves eighteen more, so suppose all
1,024 occur. The constant literal costs at least one bit outside
the nonconstant word charges. If the first zero child is constant
too, two bits are spent. If its literal costs more than five bits,
the next distinct parent's one child is new (saving ten), constant
(costing another bit), or repeats that more expensive literal
(also costing another bit). Two bits cost 46 units against the
30-unit jump allowance; even the largest residue loss exceeds the
smallest by only twelve.

Otherwise the first zero literal is between 22 and 31. Each has a
nonconstant high byte, first visited on a one edge. Charge 50 for
that byte regardless of its group's flag. Minimizing over those high
bytes gives residue losses 1,922, 1,925, 1,928, 1,931 and 1,919.
At residue $A-1$ these losses, less seven for the 30-unit allowance
and 23-unit bit cost, are at least the original losses at residue
$A$. Additional unused bits are already covered by the recurrence.

For attainment write $A-4196=5t+s$, $0\le s<5$. Start with the
1,000-word minimum-charge representative set for $(4,7)$ above.
Make its first $s$ one-bit switches and add the smallest $t$ remaining
zero-gain literals of charge five. Start the visitation order as
before with 35 and 26. Pair each subsequent fresh zero word with
one word 26. Complete the 1,024 distinct pairs with previously used
five-bit literals: take one words 27 through 31 in order, and for
each take zero words 22 through 31 in order. Stop when full. The
emitted tree attains the ceiling at all 115 arities; the packed run
selecting 26 at offset fifteen attains $F+A$.
