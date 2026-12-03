# StackFlow's eventual maximum

Let S be the supply of names of widths 1 through 63 over 88 symbols,
and E the sum of their widths minus one per name. Put b=10^40−3 and
k=(S+b+1)/2. From arity k onward the worst size is the price of the
following diagram, evaluated by `_tail_maximum`. A leading ignored
input adds four characters. For any competing table, adding leading
ignored inputs adds at least four characters each (it can also require
a halt rule). It therefore suffices to compare sizes after subtracting
four times the arity, with the full name supply available.

**Construction.** From the root down use one node, (S−b−1)/2 levels
of two nodes, then b singleton levels. Begin the tail with the
one-input table 01. Working upwards, alternate pairing the current
node with a zero on the right and a one on the left. For the first
two-node level pair the tail root with zero on the right and with one
on the left. At each remaining paired level use the two swapped orders
of the preceding pair. Use one order at the root. Each level is
essential and all four leaf rules appear. The source has
R=3S−2k−1 rule copies. By height from the bottom, there is one rule
below b, two at b, four in the interior, two below the root and one
at the root. Relative to six mentions of every name the histogram
loses 4b+11 mentions: b+1 names have frequency two, one has three,
two have four and the rest have six. The deficient names all have
width 63. These counts give the witness price, including the exact
decimal lengths of the read stacks and headings.

**Exclude smaller diagrams.** Write M for the actual name count, t
for the essential arity, L for the number of singleton levels, U=2M−R
for the singly defined names and K=S/2+1. Use the finite ceiling
in proof_formulas.py. Its low-copy branch, evaluated at its four
endpoints, is below the witness; its dense branch is at most 764
characters above it. The dense price is convex before rounding on
each side of K. At t=0 and t=10^122 it falls below the witness.
Hence we may take t≥10^122 and all stack numbers at the top two
levels have 123 digits.

At the root and the following level there are at most one and two
rules respectively. Five of the missing slots charged 82.5 apiece
by the ceiling thus lose no decimal discount at all. Moreover U≥L+1:
a competitive diagram must fork, each singleton parent except the
terminal level forces one single child or two at a fork, and the root
is single. Retaining L in the joint bound saves a further
(2·82.5−2·62)(U−L)≥41. The remaining gap is at most 311.
At t=K−1 the dense price is already 331 below its peak; convexity
excludes t<K. Using U in place of 2S−R saves 371 per unused name.
At fixed t each rule below the dense ceiling saves 165.5 before
rounding. Thus M=S and R is at most one below 3S−2t−1.

**Surviving shapes.** For each multi-node level of width p count the
d doubly defined children it supplies. Put V=sum(p−2) and W=sum(p−d)
over these levels. A singleton parent supplies no double, so
R=3S−2t−V−W. W≥1 at the last multi-node level. If any width exceeds
two, V≥1 and W≥2: either the last such level drops to at most one
child, or it drops to width two and the last multi-node level incurs
a separate loss. This contradicts V+W≤2. Hence widths are one or
two and there are at most two runs of paired levels, each run ending
with a loss in W. At least one run has length two or more: the dense
rule threshold requires more than 15S/8 rules, whereas four paired
levels or fewer allow at most S+8.

Compare with the construction at this same t, with tail b'=2t−S−1
and L=b'+1. It maximizes the cumulative rules counted from the top:
the first two levels allow one and two, the rest at most four; also
each remaining level needs at least one. The construction reaches
the smaller of these prefix bounds using its maximal total rule
count. Consequently its base rule size and its sum of read-stack
digit widths dominate every competitor at t. Its four leaf rules
also dominate, including any shorter replacement halt rules.

For the name price count deficits below six mentions, ignoring
surpluses temporarily. If J runs of paired levels end in a singleton,
the singleton nodes alone lose at least 4L−5J mentions. Except for
the J immediate children of pairs, each singleton normally has two
mentions (including the initial root use). At most J have three
because a preceding singleton had two definitions. The two nodes at
the first fork lose eight mentions together; any second fork loses
at least six. The second paired level of a run of length at least
two loses at least four: its parents are singly defined and supply
at most four incoming mentions in total. These losses concern
disjoint nodes. Thus with one run the deficit is at least 4L+7,
and with two it is at least 4L+8. A name can exceed six mentions
only at a transition with a multi-node parent and p−d>0: otherwise
both children occur once on each side. There are at most four such
names. Give them one-character names and assign enough deficit names
to width 63 to charge 4L+7 missing mentions. There are enough long
names because L≤U<S/8 in the dense regime. Frequency sorting only
lowers this price. Accordingly the spelling cost above one character
per mention is at most 6E−62(4L+7), attained by the construction
for b'≥3. For b'=1 its actual deficit is 16 instead of 15; even the
62 extra characters allowed there fall below the optimum.

**Optimize the tail.** All competitive t and t+4 have 123 digits.
Relative to b'=1, the gain for odd b'≥3 with j=(b'−1)/2 is
243j+62−3(D(b'+1)−2)−2(d(b'+2)−1), where d is decimal width and
D its sum from one. This follows by subtracting the two rule,
heading and name prices above. Increasing b' by two gains at most
243−3(d(b'+2)+d(b'+3)), with a further loss of two when d(b'+4)
increases over d(b'+2). The gain stays positive up to 10^40−3,
then is negative. This gives the stated maximum.

**Arity cap.** At arity k−j for 0≤j≤6 truncate the tail to b−2j.
The witness loses 3j characters after subtracting four times the arity.
The sparse endpoint ceiling is more than 10^120 below the unrestricted
witness. The dense exclusions above still apply: the remaining gap is
at most 311+18=329, below the 331 lost at K−1 or by two missing rules,
and below the 371 lost by one unused name. The surviving one- and
two-run shapes are dominated at their own essential arity by the same
tail construction. Its price increases up to k, so k−j reads attain the
constrained maximum. For smaller arities, padding to k−6 bounds the
normalized price by its value there.

**Width before saturation.** For a diagram with M names, R rule copies
and peak level width w, each increase from p parents to c children
requires at least 2(c−p) singly defined names. There are at most 2p
distinct child/stack pairs, and a doubly defined child uses two.
Summing down to a widest level and including the single root gives
R≤2M−2w+1.

To price this bound without knowing M, reserve the bottom levels whose
nonconstant mask counts fall below the remaining average, then the top
levels whose binary branching caps fall below it. If these levels can
hold A names and m levels remain, M≤A+mw. Shorter diagrams fit by
padding with empty levels above the root. Thus w+(S−M)≥⌈(S−A)/m⌉,
which bounds the rule count even if some of the S names go unused.

**Attaining the rule count.** For 415≤n≤S/2, let w be the least width
for which the level capacities clipped to w sum to at least S. Such a
width exists because the capacities already sum to more than S at 415
and grow with n. The root has one name, so w≥3. Starting at the bottom
of the plateau of width w, lower successive levels by one until the
sum is S. Minimality of w leaves at least one level at width w.
The profile remains unimodal. Adjacent levels of c children and p
parents still satisfy c≤2p and p≤(c+2)²−2: across the modified part
both widths are w or w−1, and lowering the bottom edge of the plateau
preserves the two inequalities with its smaller neighbor.

Begin with 01 and 10. At each level use the first p ordered pairs in
the cyclic witness. If p≥c, a complete cyclic shift places every
child on both stacks. If p<c, the partial shift places c distinct
children on 2p distinct child/stack pairs. Each level has an unequal
pair, so every input is essential. This gives 2min(c,p) rule copies
below each parent level and one at the root. Summing along the
unimodal profile gives exactly 2S−2w+1 copies. This settles the rule
count throughout this interval. Name frequencies and read-stack
widths also contribute to the character maximum.

**Spelling at an equal-width level.** Suppose w cyclic parents use
pairs (i,i+1 mod w) and d of those parents are defined twice. Each
child has two definitions and two incoming mentions before counting
the extra parent copies. Give those copies to the first d indices in
even-then-odd order. If d≤⌊w/2⌋, the chosen edges have disjoint ends.
Otherwise the unchosen edges have disjoint ends. Thus the extra
mentions per child differ by at most one, including on odd cycles.
This attains the balanced spelling bound for this level: moving a
mention from a more frequent name to a less frequent one cannot
reduce the cost under shortest-name assignment. Ordering the parents
this way preserves all other levels' frequency histograms.

For p in {16,32,64} and p<w<2p, the profiles
(2,14,w,w,w,p,p/2,…,1) attain the full character ceiling for their
level counts. The 2p−w doubly defined nodes at the last width-w
level form the chosen prefix. The size certificate generates all 109
profiles and compares each source length with the rule and spelling
ceiling plus the stack headings, input slots and leaf rules.

The same construction attains the fixed-profile character maximum with
any number of width-w levels above three, up to the name supply.
Each added level contributes w names with six mentions each: two
definitions and four incoming mentions. Stack numbers are priced at
their new heights. At the top of the plateau there are only 2p
subtable occurrences. Each supports at most one definition and one
incoming mention. Balancing the integer occurrences over w names
before doubling therefore bounds the spelling price by 2p−w names
at frequency four and the rest at two. The partial cyclic shift
attains these frequencies. The level immediately below it attains
the balanced counts by the even-then-odd ordering. All levels above
the plateau have frequency two.

At the bottom, all sixteen names on the two smallest levels have at
least six mentions. The fourteen masks use all ordered pairs except
the two constant masks. The width-w parents use only internal pairs
among the fourteen children (14≤w<14²), including a full shift.
Thus both levels attain their total mention allowances. Their sixteen
names fit among the 88 shortest, even after balancing within each
level, since every other name has at most six mentions. This proves
attainment across every name-width threshold.

**First arity above the name supply.** At 415 inputs the nine-input
level has L positions and the eight-input level has c distinct
nonconstant masks. Write D for the excess of the sum of the level
capacities over S, and Q for the supply of names shorter than 63.
Clip the nine-input level to w=L−D, leaving every other level full.

For the upper bound first allow up to L−Q names at this level and
full capacity elsewhere. Its L occurrences supply at most two
mentions each. For any cap between w and L−Q, balancing occurrences
gives at least Q names with four mentions and all others two.
Increasing the cap splits a four into two twos. The Q most frequent
names can still have the same frequencies, and all remaining mentions
cost width 63 in the ceiling, including any padding beyond S names.
Rule counts and every other level's mention allowances are unchanged.
The ceiling at L−Q therefore equals the clipped price.

If the nine-input level is wider than L−Q, its excess over w is at
least D−Q. The peak-width inequality forces at least 2(D−Q) missing
rule copies relative to the clipped diagram. The full capacities also
have this same maximum copy count because only the two adjacent
narrower levels determine the copies at the peak and immediately
below it. Each missing rule costs at least 43 characters. Subtracting
86(D−Q) from the full-capacity ceiling puts this case below the
clipped price, as checked by the integer certificate.

To attain that price, write L=qc+r. Take q distinct complete cyclic
shifts on the c children and r pairs (i,i+r mod c), 0≤i<r. The
partial shift balances the endpoint counts. Include ⌈D/c⌉ opposite
shift pairs among the complete shifts, avoiding zero, the half-turn,
and the partial shift and its reverse. The certificate checks there
is room for these shifts and a spare complete one. Choose D pairs
of reversed edges. Replace each pair by one orientation defined on
both stacks. This preserves its two mentions of each endpoint and
leaves exactly w distinct parents. Put the D retained orientations
first: the partial cyclic shift at the next level places exactly
those names on both stacks. The spare complete shift keeps all c
children defined on both stacks. The eight-input names now have
balanced mention counts, the nine-input names have frequencies two
and four, and all other levels attain the full cyclic counts.

**Pricing competing levels.** Assign names from the bottom level upward.
Give each bottom level a consecutive group of names up to its mask
capacity, and pool the remaining levels when these capacities would
exhaust S. Permuting each group's names uniformly makes the expected
price of every mention its group's mean width. Both ends of the actual
rank interval are at most the reserved endpoints, even when a level
uses fewer names or the diagram stops early. Its mean therefore fits
the reserved mean. Frequency sorting costs at most this expectation.
The sum of extra widths between ranks a+1 and b is
Σ max(0,b−max(a,Q)), over all cumulative name-width thresholds Q. Let g(h) price two rules at height h
using these widths for the parent and both children and the decimal
width of its read stack.

For each integer j≥1, keep the levels with at least j names. Two
adjacent retained levels h and h+1 contribute g(h) to the ceiling:
summing over j prices 2min(c,p) rules for adjacent counts c,p.
Charge λ per retained level. Over all j these charges total at most
λS. For one threshold the eligible heights are an interval, bounded
by mask count below and binary branching above. The residual price
of a nonempty selection is at most the sum of positive g(h)−λ on
its eligible edges, minus one more λ: every run has one more vertex
than edges. Zero also covers an empty selection. Add the root,
initial name, headings, input stacks and leaf rules separately.

Any nonnegative λ gives an upper bound. At the least feasible peak
width, choose λ so that the eligible positive edge surpluses sum to λ.
Start with one vertex and add constant-price edge bands in descending
price order while their price exceeds the current average. Each added
edge supplies one more vertex. The
threshold sum likewise changes only at mask capacities and powers of
two. Both sums use integer arithmetic even at unmaterializable arities.

**Rounding the plateau.** When the clipped capacities exceed S by one
or two names, the bottom of a full mask family offers another place to
remove them. Its last two pairs are (0,1) and (1,0); neither mentions an
internal child. Omit the required pairs there and leave the entire
plateau at its peak width. At 416 inputs both the old and new profiles
attain the maximum rule count. The new profile attains a source length
220 characters above the ceiling for the old profile.

To price the lower edge of the plateau, pad each name to two definitions
and each distinct parent to two rule copies. With c names and p parents
the padded frequencies are even; their sum is at most twice c plus
twice the internal mentions among p ordered pairs. Balance the counts
in pairs before assigning widths. For the cyclic witness the w parents
at the bottom of the plateau are all doubly defined. Their shifts give
each child either ⌊2w/c⌋ or ⌈2w/c⌉ incoming mentions per copy, attaining
this bound when c≤w≤c². The even-then-odd ordering balances the upper
edge. The complete mask layers below keep all their internal references.

The symbolic histogram certifies a larger fixed-profile maximum this
way at arities 416, 418, 422, 428, 432, 440, 452, 478 and 496. Comparison
with the unrestricted ceiling still has to account for other profiles.

**Reserving names at the peak.** Let W be the least width required
to use the supply. After the bottom mask levels, reserve W names for
the next level if that group exhausts the shorter widths. Within the
bottom mask levels, reserve names from the largest mask family down:
at 416 inputs, a height-eight name has over 10^45 mentions, whereas a
height-one name has 18. Any fixed reservation order bounds frequency
sorting by the same mean-width argument. Price the peak group
at its mean, and all later levels at the longest width. The usual
threshold sum then bounds diagrams of peak at most W.

For a larger peak P, at most P−W additional names enter the reserved
group. If the longest name exceeds the group's mean by d characters,
its actual mean can exceed the reserved mean by at most d(P−W)/W:
extra names have at most the longest width, and unused bottom slots
only move the group toward shorter names. At most 6S+1 mentions use
names in the entire program. Thus the nominal price can underestimate
spelling by at most d(6S+1)(P−W)/W.

In the second threshold sum require a loss of at least d(6S+1)/W at
width W. Start the edge-band average with this loss on the extra
vertex, rounded upward in the common integer scale. At the final
average λ, subtracting the positive edge surpluses from λ leaves
exactly the starting loss. All thresholds through P must contain a
vertex. Their eligible intervals are nested, so each threshold above
W loses at least as much as at W. This pays for the possible increase
in spelling. The sum forced only through W therefore covers larger
peaks. Take the greater of the two cases.

For the first reserved group of c names, let A(t) sum the excess widths
of the shortest t names. With M integer mentions, balanced frequencies
maximize the sorted spelling cost: transferring one mention from a more
frequent name to a less frequent one can only increase the minimum over
name assignments. Thus the cost is at most qA(c)+A(r) for M=qc+r.
At peak P the group has at most 2c+4P mentions from definitions and
parent rules (a root's initial mention uses its spare definition slot).
Divide 2c+4W by c to obtain q and r. For r>0 use slope v=A(r)/r and
intercept q(A(c)−cv). Before qc this line dominates the mean-width
bound. From qc to qc+r it dominates the convex partial sum by its chord.
Beyond that point each mention costs at most the group's largest excess
width L, so add 4(L−v) to the loss required per unit of peak above W.

With c possible internal children and two literals, at most c² distinct
ordered pairs have two internal children and at most 4c have one.
Each pair supplies at most two rules. Price two internal mentions per
rule through threshold c², one through c²+4c, and zero thereafter.
Only the lowest eligible edge can cross these thresholds. Taking its
positive surplus after the discount preserves the option to omit it.
