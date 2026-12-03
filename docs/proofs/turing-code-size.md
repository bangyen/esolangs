# Turing Code packed source size

Write T=2ⁿ and C=T/64. First consider 43 through 75 inputs.
The generator tries depth five throughout this range. Completing its dictionaries gives the upper price
`_packed_cost(n, 5)` before the common header. Taking the maximum over
input projections gives this same price plus 36+2n at every stated arity.

**Witness.** Give byte blocks ranks 0 through 255 in lexicographic order.
At depth four list all ordered byte pairs, starting with all diagonals in
rank order. Put remaining pairs with both ranks at least 8 last. There
are 248·247 such pairs, so every rank from 8974 onward has two children
whose depth-three tape codes each cost at least two digits.

At depth five list every ordered pair of depth-four ranks. Start with
all diagonals to fix first-appearance order. Among the remaining pairs
put last those with both ranks at least 8974 and at least one at least
9998. There are G=55538 five-digit ranks and 1024 eligible four-digit
ranks. This last group has L=G(G−1)+M members, where M=2·1024·G counts
the mixed pairs. All L names have ten digits at depth five.

After this complete prefix, pair the last L ranks by cycling through
every starting position at offsets 2,3,…,L−1. Use at most
A=2⌊L(L−2)/2⌋ pairs. From 70 inputs also cap A at C/16. If more entries are needed, use
the upper half of these pairs, dropping any codes below the widest
decimal width, and apply the same offset rule to this suffix. Truncate to T/32 tape entries. The suffix
uses the widest depth-six codes. The construction realizes the
depth-five price because each name occurs once before the repeats
and all repeats have maximum width. Every high input matters within
the full dictionary; a singly occurring prefix word distinguishes
each remaining input.

**Shallower depths.** Through depth two the tape alone costs at least
T/2. At depth three the complete prefix exposes all byte ranks equally,
and every repeated byte uses at least two digits. The tape costs at least
3T/8. At depth four a five-digit entry plus comma costs six. The initial
prefix loses D=2·65536·11102 digits relative to that price: each old
rank occurs 2·65536 times and its alphabet's total digit deficit is
9998+998+98+8. Each mixed pair in the suffix loses one more digit.
Write P=C−2³¹ and Q=min(P,A). Each group of L first-pass pairs is a
permutation of the L names on each side, costing at most 2M missing
digits even for a partial group. Later pairs lose at most two each.
Hence depth four costs at least 6T/16−D−2M⌈Q/L⌉−2(P−Q).

**Deeper depths.** When P≤A, the C depth-six names are distinct.
The prefix paired consecutive ranks, and later offsets start at two.
The names average at least ten digits, so their two rules cost at
least 32C characters. This is beyond the last compulsory depth and
exceeds the preceding price, ending the race.

**Stopping after a second offset cycle.** For 70 through 75 inputs the
depth-six dictionary has exactly k=2³¹+A names. At 37 through 42 inputs
the depth-four construction in the ledger uses the same rule with
C=T/32, a prefix of 65536 cells, L=53325 and A additionally capped
at C/8. Its depth-five dictionary has k=32768+A names.

In either case write w for the digits of k+1, S for the sum of the
widths of codes 2 through k+1, and D=wk−S. Each child of a top rule
has code at least k+2 since lower dictionaries follow the top names.
The rules and tape cost at least (12+4w)k+(w+1)C−3D. The test checks
this exceeds the witness. The next packing has b=C/2 distinct names:
the prefix pairs successive codes, and the subsequent offsets start
at two and never exhaust the suffix. Its top rules alone cost at least
(12+2·digits(b+2))b plus twice the sum of the widths of codes 2
through b+1. This exceeds the preceding depth's **upper** price
`_partial_cost`, so the generator stops. This comparison also covers
changes in the child dictionaries when the decoder splits on another bit.

The integer comparisons with the depth-five price are checked at
every arity in the language tests. The witness is indexed by tape
position so either offset regime can be checked without building T rows.

**The transition at 76.** Let B=2³², t=10⁹−2, g=B−t and let k
count distinct depth-six entries. At most g² ordered pairs have only
ten-digit children. The first t/2 pairs have two shorter children,
so beyond g²+t/2 distinct pairs the depth-five price loses another
digit per pair. Reaching that threshold requires all t short names.
At k=13169696378208920301 the depth-five and depth-six prices are
25970702769120239275565 and 25970702769120239275587. At k−1 the
depth-six price is 25970702769120239275495. The shallow price
decreases and the deep price increases, so the first price is an
upper bound before the header.

Use 2048 eligible four-digit depth-four ranks in the depth-five
alphabet instead of 1024. Now all g ten-digit names have children
of at least four digits with at least one five-digit child, and
H=G(G−1) of them have two five-digit children. At depth six list
the t short names in consecutive pairs, then all g wide diagonals.
Add r=k−g²−t/2 mixed pairs, cycling the wide child before advancing
the nine-digit child. Finish with all other wide-wide pairs. This
uses exactly r additional nine-digit occurrences and attains the
depth-five price. The lower dictionaries are complete under the decoder's actual split.
Among the G five-digit depth-four words every possible first eight
bits occurs at least 163 times (enumerating 55538 words in the test).
Their off-diagonal pairs therefore interleave to give every possible
sixteen-bit first half of a ten-digit depth-five word. All wide-wide
pairs in turn give every possible 32-bit first half at depth six.
Together with twenty-digit child names this attains the depth-six price: after the prefix,
repeat only its final k−10¹⁹ entries, all wide-wide.

For W=T/32, depth four costs at least 11W+2gH−7(t+r). Each wide
depth-five word contributes at least eleven including commas, each
of the H dearer words occurs at least 2g times, and a short word
costs at least four. Depth three costs at least 12W−4(t+r), since
a wide word has four byte children of at least two digits.
At depth seven all W/4 entries are distinct. Align the odd prefix
by repeating the first suffix entry, then pair the suffix at
successive offsets starting at two. The initial wrap has offset one.
Each depth-seven definition spells its name twice; the average
width exceeds twenty digits. These rules alone exceed the actual depth-six price, ending the race.

## The depth-six dictionary

At 77 through 138 inputs list every depth-six word once. Its children
are depth-five ranks, with the ten-digit ranks last. Split their final
2³¹ ranks into a separate band for the decoder coverage argument below.
At depth five likewise split the final 32768 five-digit child ranks into
a separate band of the 76-input alphabet. At both levels list diagonals
first, then rectangles by increasing lower band, exactly as before.
The L=2⁶⁴−(10¹⁹−2) twenty-digit depth-six ranks are all off-diagonal
pairs of ten-digit names. Repeat them with the two offset cycles above,
using C=T/128 and capping A at C/16 when depth seven is compulsory.

Depth six attains its full dictionary price. At depth five each repeated
entry costs eleven characters including its comma. The full prefix
uses every old name 2·2³² times, losing that multiple of the sum of
10ʲ−2 for j=1,…,9. At depth four every repeated depth-five word costs
at least eleven, and the prefix exposes depth-four names uniformly with
mean width above 4.5. Depth three costs at least 3T/8 and shallower
depths at least T/2. All inputs are essential by the complete prefix
and its singly occurring short entries.

Through 132 inputs all C depth-seven entries are distinct. Their top
rules alone exceed the witness, ending the race. At 133 and 134 the
two-cycle lower price exceeds the witness and ends the race at the
same depth. At 135 through 138 depth seven is compulsory. The cap on
A makes the depth-eight top rules dearer than the depth-seven upper
price. The tests check these inequalities and the projection maximum
at every arity.

## The depth-seven crossings

Write t=10¹⁹−2, g=2⁶⁴−t, M=9·10¹⁸, and let k count distinct ordered
pairs of depth-six entries. Relative to the full depth-six price the
extra tape deficit is at least the maximum of zero and the following
two quantities.

- k−g²−t/2. The first t occurrences use only short names, giving t/2
  short-short pairs. Beyond the allowance each new pair needs another
  short occurrence. When this deduction is positive, more than 10¹⁸
  distinct names occur, paying the full initial deficits below width 19.
- 2(k−g²−gM)−t. At most g² pairs lose zero digits and at most 2gM
  lose one. Assign every further pair a loss of two. When this improves
  the first bound, k>t², so all short names occur. Each name shorter
  than 19 digits first appears in a pair with another short name,
  before any wide name occurs. Its deficit beyond one exceeds the
  two digits already charged to that pair. These extra digits account
  for the full dictionary's initial deficit beyond t.

Maximize the minimum of the resulting shallow price and the increasing
partial dictionary price at depth seven. At each of 139, 140, 141 the
first crossing attains its shallow price. The indexed witness uses this
crossing count directly. Introduce the t short ranks in consecutive
pairs, then the wide ranks in diagonals. Reserve all other wide-wide
pairs for the end. Fill the remaining slots with distinct mixed pairs
of widths 19 and 20 in both orders as needed. At 141 use pairs of two
19-digit names for the excess. Cycle their offsets starting at two to
avoid the initial consecutive pairs. Every extra medium occurrence
loses exactly one digit. After the k distinct entries, repeat only
widest codes for wide-wide pairs, aligning an odd prefix as at 76.

For W=T/64 let u count short occurrences, including the initial t.
A wide depth-six word has two ten-digit children. The depth-five tape
costs at least 22W−18u. Each of its two children costs at least eleven
at depth four, yielding 22W−14u there. Depth three costs at least
24W−8u. All three exceed the witness.

Under the decoder split, each possible eight-bit prefix occurs at
least 112 times in the last 32768 depth-four words. Their off-diagonal
pairs fit in the final 2³¹ depth-five ranks and realize each sixteen-bit
prefix more than once. The off-diagonals of those ranks fit in the
twenty-digit depth-six ranks and realize every 32-bit prefix. All
ordered wide-wide pairs occur at depth seven, so every 64-bit prefix
occurs and the lower dictionaries are full. The children all use
the same decimal width; the partial price is attained. At depth eight
all W/4 entries are distinct. The tests check the offset capacity and
that spelling those top definitions alone exceeds the depth-seven
price, forcing the generator to stop.

## Adjacent-depth bound at arbitrary depth

For a full alphabet of B masks, assign each rank its digit deficit
relative to the widest code in 2,…,B+1. An ordered pair costs the sum
of its two deficits. At threshold c let V be the number of possible
pairs costing at most c, and let N be the number of ranks of deficit
strictly greater than ⌊c/2⌋. Among k distinct pairs, at least k−V cost
more than c. Also at least min(k,N/2) cost more than c. The N ranks
form an even-length prefix in first-appearance order. If all appear,
introducing the first N−1 takes at least N/2 distinct pairs with both
children in the prefix. If fewer appear, every pair is in the prefix.

Sum the larger count over all thresholds from zero to one below the
largest pair cost. This bounds the tape deficit from below, ignoring
repeats. The complete dictionary price already deducts one occurrence
of every rank, so subtract only the additional deficit. This decreasing
price and the increasing next-depth price share a single crossing.
The bound applies at every depth from two through the last compulsory
packing, including arities beyond the proved range.

For k≥B/2 the pair-deficit sum itself is sharp. Introduce all ranks in
consecutive pairs, then fill up to k distinct pairs in increasing order
of cost. At every threshold the prefix contains exactly N/2 pairs above
it, and filling the cheapest remaining slots increases that count only
once the V cheaper pairs are exhausted. An exact generator maximum also
requires that all competing depths cost at least the witness.


## Uniform packing intervals

Let L=2ᵈ≥128, B=2ᴸ, and f be the fractional part of log₁₀B.
Whenever f≥1/2, every arity from 5L/4 through 3L/2 has exact
size 36+2n+`_packed_cost(n, d)`. The first intervals guaranteed by this logarithmic criterion are
160–192 and 2560–3072. There are infinitely many qualifying depths.
Doubling shifts the binary expansion of log₁₀2 by one place, and
this irrational number has infinitely many one bits. Rationality
would imply an equality between positive powers of two and ten.
The integer interval below also covers this range.

**Construction.** Put H=√B. Emit the entire alphabet first, starting
with diagonals to fix child-rank order. Select a power-of-two band of
h final child ranks. In the intervals just stated take h=H. The last
h(h−1) words have child ranks (i,i+s mod h) within this band,
visiting every i before advancing s. Among them take the longest
suffix of maximum-width tape codes with length X divisible by h.
When h=H and f≥1/2, X≥B/2.

After the prefix write pairs of suffix ranks. Split each starting
rank into a group number and an index within its group of h. Pair it
with a second rank obtained by adding offsets in the two coordinates
modulo X/h and h. Visit every starting rank before advancing the
offset. Use every offset except those advancing the within-group
index by one, which reserves the consecutive prefix pairs. The
resulting capacity is X(X/h)(h−1), at least B³ᐟ²/(2L) in the stated
intervals. All C=T/(2L) depth-(d+1) pairs are distinct.

The repeated pair count, X and B are divisible by h. On each side,
even a partial offset sweep ends on a group boundary. Every group
visits every band child once as each component of a word. With h=H
every child occurs equally often over the entire tape, as does every
smaller word. Depth d attains its full price. The complete dictionary
distinguishes all internal bits and a singly occurring short prefix
rank distinguishes every remaining input.

**Prices.** Write a=log₁₀2. For a smaller word of h rows put
x=ah and v=x−⌊x⌋. Its uniform mean tape cost including comma is
at least x+2−v−(10/9)10⁻ᵛ. This follows by summing the decimal
width deficits of codes 2,…,2ʰ+1. The last three terms form a concave
function of v with value 8/9 at both endpoints of [0,1]. Thus for
h≤L/2 the tape alone costs at least (a+16/(9L))T. The unpacked tape
also satisfies this inequality.

The depth-d tape costs at most (a+3/(2L))T. All dictionaries together
have fewer than 2B internal names, each of width at most L. Each
level costs at most 18+6L characters per name including its child
references; the fixed rules cost at most 265+6L. Together these are
below 14LB. Since 2ᴸᐟ⁴>51L² from L=128 onward, 14LB is smaller
than the tape margin 5T/(18L). At the next depth all C=T/(2L)≥B
names are distinct. Their mean width is at least w−2 by the same
decimal deficit sum. Their top rules alone cost at least (w+4)T/L,
exceeding the full depth-d price. Depth d+1 is beyond the last
compulsory packing, so the generator stops.

Finally consider a projection to m<n used inputs. If m≥L+d, depth d
is available and its price falls by at least (w+1)T/(2L), more than
the added 51+2(n−m) characters. Otherwise even the unpacked price
is at most 265+LB before the header. With the projection charge
this is below T/L. Thus the unprojected witness attains the upper
envelope as well.

**Exact integer certificate outside the sufficient intervals.** The same
construction also permits h to be the largest power of two fitting
entirely in the widest child codes, provided h≥√H. Number child words
by cyclic shifts of their own child pairs, starting with the diagonals.
Each aligned group of √H child ranks then exposes every grandchild
equally often. Hence even with a restricted child band, all shallower
tapes below depth d−1 remain uniform.

For an alphabet of a ranks, let D(a,h) be the sum of the digit deficits
in its last h ranks. For a uniform tape of R entries the loss beyond
the full-dictionary price is (R/a−1)D(a,a). At depth d−1 the prefix uses
every child 2H times, and the remaining 4C−2B entries use the final h
children equally. Its extra loss is therefore
(2H−1)D(H,H)+(4C−2B)D(H,h)/h.

At the last compulsory depth, `uniform_packing` also certifies arities
by directly comparing these shallower prices, checking distinct-pair
capacity and alignment, checking the projection charges, and pricing
the next depth's top rules. With C distinct names those rules spell
codes 2 through C+1 twice and every child has code at least C+2. If
this already exceeds the depth-d price the race stops. The integer
certificate also allows a second offset cycle, covering every arity
from 142 to 270 and from 273 to 522.

**Repeated pairs.** Let A count the distinct pairs produced after the
complete prefix. Truncate the first offset cycle at a multiple of 2h.
The next packing now has k=B/2+A names. Round the start of its widest
suffix upward to an h-rank boundary among those A entries. Cycle pairs
of these suffix ranks using independent group and within-group offsets
as before. The added tape entries occur in complete groups of h on
both sides. Each group expands to complete permutations of the child
band, so the shallower tape prices still apply. The certificate checks
that the suffix has room for every required offset without repetition.

Write w for the width of k+1 and D for the total deficit of the k names.
The next packing costs at least (12+4w)k+(w+1)C−3D in top rules and
tape. If the witness depth is the last compulsory depth, exceeding its
price ends the race. The certificate also tries the preceding depth.
In that case it caps A by binary search so that the partial dictionary
upper price at the compulsory depth is less than the top rule price at
the following depth. Those C/2 entries are distinct because the prefix
pairs consecutive ranks and the second cycle excludes that offset.
The stopping comparison uses only the new top rules and remains valid
when the decoder splits its children on a different bit.

## How many input counts remain outside the packing intervals?

For every sufficiently large $L=2^d$, the full depth-$d$ price is exact
from $L+2d+6$ through at least $2L-O(d)$. Summing over dyadic intervals
leaves $O((\log N)^2)$ input counts through $N$ outside the proof.
For a specific depth, `packing_interval(d)` gives integer endpoints
without an asymptotic cutoff. At depths 12 and 13 they are 4,126–8,192
and 8,224–16,377.

Put $B=2^L$, $H=2^{L/2}$ and let $w(A)$ be the decimal width of $A+1$.
Write $W(A)=A+2-10^{w(A)-1}$ for the number of widest codes in
$2,\ldots,A+1$. Let $u$ be the mean width of the $H$ child codes,
including their comma. Use the full band $h=H$ if
$2u\ge w(B)+1+1/4$. Otherwise take the largest power of two
$h\le W(H)$. Require $h^2\ge H$ so that each aligned band balances
every grandchild. Round $\min(W(B),h(h-1))$ down to a multiple $X$ of
$h$. The offset construction supplies $F=X(X/h)(h-1)$ distinct pairs
after the $B/2$ prefix pairs. The interval consists of the $n$ satisfying

$$L+2d+6\le n\le2L,\qquad 2^{n-d-1}\le B/2+F.$$

Here $T=2^n\ge64L^2B$. The depth-$d$ tape costs at most
$(w(B)+1)T/L$, and its dictionary costs less than $14LB$ as above.
With the full band, the preceding tape's surplus over that tape ceiling
is at least $T/(4L)$. With the restricted band all child codes after
the prefix have maximum width. The first $2B$ child entries lose
at most $LB$ digits. Since $w(B)\le2w(H)$, that tape's surplus is at
least $T/L-LB$. Either pays the dictionary. At depth $j\le d-2$ the
uniform tape price above is at least $(\log_{10}2+32/(9L))T$, while
$w(B)+1\le L\log_{10}2+2$. The unpacked tape also fits this comparison.
At the next depth all $C=T/(2L)$ names are distinct, with mean width
at least $w(B)-2$ because $C\ge B$. Their two top rules alone cost at
least $(2w(B)+8)C$, enough to stop the race. Depth $d$ is compulsory
and $d+1$ optional throughout the interval. Projection saves at least
$(w(B)+1)T/(2L)$ when depth $d$ still fits. Otherwise the unpacked
cost is at most $265+LB$. In either case the $2n+51$ skip allowance fits.

To bound the omitted endpoints, put $q=\lfloor v\log_{10}2\rfloor$
for $v=L$ or $L/2$. The positive linear form
$v\log 2-q\log 10$ exceeds $v^{-c}$ for some fixed $c$ and sufficiently
large $v$. The two logarithms are fixed, their coefficients are at most
$v$, and powers of two and ten cannot coincide. This is the direct
specialization of [Matveev's logarithm bound, Corollary 2.3](https://www.mathnet.ru/eng/im314).
Consequently $W(2^v)/2^v\ge1-\exp(-(v\log 2-q\log 10))$
is bounded below by an inverse polynomial in $v$. Thus $h$ is at
least $H/L^{O(1)}$, eventually exceeding $\sqrt H$, and
$X\ge B/L^{O(1)}$ even after rounding down by less than $h$.
It follows that $F\ge B^2/L^{O(1)}$, giving the claimed upper endpoint.
The estimate concerns coverage. The exact source length at each
certified arity still comes from the integer dictionary price.

## Balanced witnesses at adjacent-depth crossings

Let k be the maximizing pair count from the adjacent-depth bound, C the
number of pairs on tape, and B=2ᴸ the alphabet of L-row words at depth d.
Write t for the number of short ranks and g=B−t for the wide ranks.
As at 139–141, introduce the t short ranks in consecutive pairs, then the
g wide diagonals. Fill the k distinct pairs with wide-wide off-diagonals,
mixed pairs and next-widest pairs, using the cheapest available first.
Place the wide-wide off-diagonals last. The certificate checks the two
prices at this count against the adjacent-depth bound.

Let H=√B. Recursively number words so that rank sH+i interleaves
child word i and the same word XOR s, taking bits least significant
first. The initial H diagonals establish the child rank order, and
each aligned group of H ranks visits every child once on each side.
The wide ranks contain at least √H complete groups. Their consecutive
shifts s cover every low half of a shift, so the first L/2 bits of these
words attain every value: choose the left child's low half, then the
shift's low half to give the desired right child's low half. All g²
wide-wide pairs occur, so their decoder halves cover the complete
L-row dictionary. The certificate checks its non-bit child codes have
one common decimal width.

Choose a power of two h between H and g. Place the h(h−1) off-diagonals
of the final h ranks at the end of the wide-wide rectangle. When these
all fit in the widest codes for the k pairs, repeating only them attains
the full partial dictionary price. All input bits are essential because the
prefix contains every L-row word and its first short word occurs once.

Repeat only the final h(h−1) pair names. For odd k, first repeat the
start of this suffix to align the prefix. Then apply the independent
group and index offsets with group size h, omitting index offset one.
The consecutive prefix pairs and the odd wrap use that omitted offset.
When the offset capacity suffices, all C/2 names at depth d+2 are distinct.

**One widest pair name.** The suffix may instead use one fewer digit.
After the alignment, emit F fresh pairs of suffix names, omitting both
the zero offset and offsets advancing the index by one. Then repeat the
final suffix name for the rest of the tape. Its diagonal first appears
in this terminal run, so depth d+2 has r=⌈k/2⌉+F+1 names. Set F so
the possible loss of 2F+(k mod 2) digits leaves the middle-depth price
at least the crossing price. The final suffix name pairs the two largest
L-row ranks. These are complementary words at every depth: their group
shift is all ones and their left children are the preceding depth's two
largest ranks. Descending either word therefore uses only the two largest
ranks at each earlier depth, both of maximum width.

In both cases let r count depth-(d+2) names, Z the sum of the widths
of codes 2 through r+1, and w the width of r+1. Each top rule references
a child of code at least r+2, and all tape repeats use the last name.
The top rules and tape alone cost at least
(12+2·digits(r+2))r+3Z+C/2+(C/2−r)w. When this reaches the preceding
depth's upper price, the generator stops.

At each shallower depth j the tape alphabet has A entries. Let D be
their total digit deficit and w their maximum width including the comma.
One depth-(d+1) cell expands to e=2^(d+1−j) entries. Completing the
distinct prefix to all B² pairs gives a deficit at most eB²D/A,
since the full alphabet is uniform. Each complete group of h repeat
positions on either side visits all final h ranks in both child slots.
These ranks are a union of aligned H-groups, so every shallower tape
alphabet is uniform. The repeats therefore lose at most
e(C−k)D/A plus ew(2h+1) for the alignment cell and final incomplete
group. Subtract these losses from eCw. The certificate checks this tape
price alone meets the crossing price at every earlier depth.
A smaller input projection fits the larger of the depth-d price for
n−1 and the unpacked price for L+d−1, plus its input-skip charges.

This certifies 271, 523–529, 1039–1043, 2067–2069 and 4119 inputs.
Only 1042 and 2067 need the terminal diagonal in these ranges. Together
with the uniform certificates, every arity through 4119 is covered except 272.

## Three competing depths at 272 inputs

Let B=2¹²⁸, H=√B and C=2²⁶⁴. Depths seven, eight and nine put
2C, C and C/2 cells on the tape. Write k and r for the numbers of
distinct depth-eight and depth-nine names. Let Q(k) and R(r) be their
partial dictionary prices, completing all lower dictionaries under
each decoder's split. Both depths are visited because eight is compulsory.

**Upper bound.** Put t=10⁷⁷−2. For t<k≤B² write z=k−t. Among r distinct
pairs of depth-eight names at most z² have two widest children. At least
t/2 pairs have two short children: the first t−1 short names appear
before any wide name and take at least t/2 distinct pairs to introduce.
After deducting the first use of each short name, the tape therefore
loses at least max(0,r−z²−t/2) additional digits from Q(k). To reach price
P at both depths requires Q(k)≥P and
R(min(C/2,k²,z²+t/2+Q(k)−P))≥P. These tests are monotone in k.

Starting at k₀=t+1, the depth-seven witness loses one digit per extra
mixed pair. Bisect to the first k passing the two tests for this decreasing
price. The offset k−k₀ is 967037718459200513969145526796641180747.
Write P for the resulting price. Below k₀ the middle-depth price is at
most Q(k₀−1)≤P. From k₀ through k−1 the two tests exclude P+1. From k
onward the decreasing adjacent-depth ceiling is at most P, including
tables with an incomplete shallow dictionary.

**Attainment.** Use the preceding crossing construction for the k
names, including all wide-wide pairs at depth seven. At depth nine take
the first r≥z²+t/2 with R(r)≥Q(k)−(r−z²−t/2). Emit consecutive pairs of
the t short names, all z wide diagonals, E=r−z²−t/2 mixed pairs, and
the remaining wide-wide pairs. Repeat only the last pair. In the mixed
pairs cycle the wide child before advancing the short child backwards
from rank t−1. The ⌈E/z⌉ short partners all cost one fewer digit.
The middle price is Q(k)−E≥P and the deepest price ends the race.

For decoder coverage, reserve the last four bands of H depth-seven names.
Put their off-diagonal pairs last at depth eight. Within that suffix
enumerate each ordered pair of bands by cyclic offsets, omitting the
diagonal when the bands coincide. End with the second-by-third rectangle,
then the fourth band's off-diagonals. Both fit among the z widest names.
All mixed partners fit in the four-band suffix as well, so repeats cost
no extra depth-seven digits.

For rank sH+i let x be child word i from the preceding crossing rule.
Rotate the bits of s two places right to get a shift. When its high half
is neither zero nor all ones, XOR its low half with the high half of x.
Interleave x and x XOR this shift. For fixed x the shifts are a
permutation. For fixed s the right children are also a permutation,
since their high halves recover the high halves of x. Group zero
introduces the children in rank order. The second and third reserved
bands have interior high shifts. Their interleaved low halves cover
every decoder prefix as x varies: the left low half fixes half the
prefix and the left high half varies the other half freely. Their
rectangle thus gives all B prefixes among the z widest depth-eight
names. Taking every ordered pair of those names covers all B² decoder
halves at depth nine. At both depths the completed non-bit child codes
have a common width, giving the stated dictionary prices.

For a shallower tape charge one appearance of each of the k distinct
pairs by completing to B² pairs. Among the extra occurrences, all
widest ranks make at most 2z full sweeps for the wide-wide pairs.
The fast side of the mixed pairs makes at most ⌈E/z⌉ sweeps. The slow
side traverses consecutive ranks z times each, except its last partner.
Each interval in the four bands loses fewer than 2H entries to incomplete
groups; every aligned group of H visits a complete child band on each
side. Thus 2H(3z+⌈E/z⌉+10)+3z bounds all unbalanced occurrences before
the terminal repeats. The terminal pair uses only the last four shallow
ranks. Their group uses complementary children, and consecutive even-odd
child ranks encode complementary words at every level, keeping all
terminal tape codes at maximum width. The certificate charges the
unbalanced occurrences their full width and checks every shallower
price and every input projection as in the preceding crossing proof.
The singly occurring first shallow word distinguishes all block-position
bits, and the complete shallow alphabet distinguishes the internal bits.
