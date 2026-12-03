# Forbin's block-width race

Through three inputs exhaustive generation gives 88, 131 and 190
characters. For four through twenty-two inputs the block width D giving
the tight ceiling is respectively 3 (n=4), 4 (5..7), 5 (8..9),
6 (10..11) and 7 (12..22). With B=2^D and L=2^(n−D), the full
unshared tree of literal leaves costs 16n+2+G+L(24+2B) characters.
G counts the register, including longer names for its cells. The rest
counts the reads, L block calls and L−1 branch headers and braces.
All input and table names have one letter in this range.

For D≥4 replacing a literal by a constant call saves at least 2B−3
characters, enough to pay the printer definition (at most 25 with its
newline). Collapsing an internal constant span saves still more.
Sharing a repeated subtree also cannot increase this ceiling.
Charge sharing bottom-up, with nested definitions counted separately.
At most 2^17 tree nodes are visited at these widths, hence at most
three letters per name. A definition's wrapper costs at most seven
and each call at most fourteen including its newline. Two uses thus
break even with a body of 35 characters; further uses save at least
as much. Every nonconstant literal has at least 16 entries, and an
internal branch has a header and closing brace plus two children,
each at least a one-letter call: both bodies exceed 35 characters.

At n=4 the two eight-entry leaves cannot coincide at full support,
and at most one can be constant. The constant call and its printer
increase the literal-tree cost by ten; the one-hot table attains 256.
If a projection retains m<n inputs, each discarded input adds 16
read characters to the m-input build. Each successive full-support
ceiling through n=22 increases by more than 16. Constants use a
single read helper and are shorter throughout.

For n=5 use the four bytes 0,255,1,2 in order. For 6≤n≤19 concatenate
consecutive sixteen-bit words starting at one, and at n=20 use all
sixteen-bit words starting at zero. Measuring all candidate widths and
the selected default attains the stated ceilings. For 21 and 22 inputs pair each sixteen-bit word i with
i+j modulo 65536 in increasing i order, taking j=1 and then j=2
when a second pass is needed. The seven-input build again wins.

## Shared blocks at larger arities

Consider each raced width D separately. Put B=2^D and L=2^(n−D).
For a maximum allocated name width w, a call costs at most c=w+11
and a definition wrapper costs at most a=w+4, including newlines.
A guard and closing brace cost at most b=14 below n=52 or 15 thereafter.
Write g=max(b,a).

Give a subtree with l leaf positions a budget of lc+(l−1)g. A constant
call fits even at a leaf. For an internal node reached once, splitting
the budget pays its guard and both child budgets. When reached k≥2
times, only one copy is expanded. The other k−1 budgets pay all k
calls and the wrapper because each internal budget is at least 2c+a.
In fact every repeated internal node leaves at least g−a unused:
its second expansion budget is at least 2c+g.

Cut the tree at height h, from D through seven. Above the cut use the
subtree budgets with 2^(n−h) positions. Below and including the cut,
height j has at most min(2^(n−j),2^(2^j)−2) distinct nonconstant
bodies. Each body is emitted once. Charge it a wrapper, and either
2B+11 for a literal at j=D or b+2c for its guard and child calls.
An inline child is paid from its own body allowance. A projected tree
with fewer levels fits these same counts; below D it has at most
one shorter literal.

The two constant children call fixed printers. With M possible children
there are M²−2 nonconstant ordered pairs, containing 4M−4 constant
child occurrences in total. Each missing pair removes at most two.
Charge those surviving printer calls at the fixed printer width. If
fewer bodies occur than the distinct-body allowance, each unused body
budget covers the lost discount on both its children.

Let S be the number of identifiers shorter than w (the sum of 52^i for
1≤i<w). At most n+B+9 are reserved or belong to the fixed program.
Every remaining shorter identifier has named a repeated subtree. If
this number of repeats exceeds the total distinct-body allowance below
and including the cut, each excess repeat saves at least g−a above it.
There is also a spelling saving. A shared name of length j occurs in
one wrapper and at least two calls. Charging all names at width w
therefore overcounts it by at least 3(w−j) characters. At each
threshold i=1..w−1, at least max(0,52+…+52^i−(n+B+9)) shared names
have length at most i. Subtract three times the sum of these counts.
The expansion saving above already pays for the wrapper and calls
at width w, so both deductions apply.

When the cut allows all nonconstant ordered pairs, allocation order
forces a further saving. Let M be the child alphabet size and x the
number of nonconstant child types that are unnamed or have names shorter
than w. Each has 2M incoming edges among all pairs. An inline child
needs no call. For a short shared name reserve two calls already counted
in its spelling saving; the other calls each save at least one more.
An absent pair's unused body pays for both missing edges. Thus at least
(2M−2)x further characters can be deducted, independently of the fixed
printers.

Put K=max(0,S−n−B−9). Before a width-w name is allocated, at least K
shared names have been issued. The generator assigns a parent's name
after emitting its children. At that point any byte or block it could
have referenced belongs to those x types or the two constants. Thus
at least P=max(0,K−x−((x+2)²−2)) short shared nodes lie above the pair
cut, and at least Q=max(0,P−((x+2)⁴−2)) lie above the next level.
Let p and q be the actual counts above the pair and quadruple cuts.
Their expansion saving is at least (g−a)p+2(c+g)q: a four-position
budget exceeds a two-position budget by 2(c+g). The p−q quadruple
bodies each emit two children at the pair cut. A short call saves at
least one character; an inline child saves its call allowance. These
children range over at most (x+2)² types. Reserve two calls per type
already charged to name spelling. At least 2max(0,p−q−(x+2)²)
additional characters are saved. Decreasing the expansion coefficient
of q by two lets us drop q inside this maximum; substituting P and Q
then gives a lower bound on the total saving. This replaces the
earlier repeat deduction at this cut. Minimize the sum with (2M−2)x
over x=0..M−2. Between the square, doubled-square and fourth-power
crossings the expression is concave, so integer endpoints suffice.

Outside the tree, count main, the reads, the register, both printers
and their separators. Their full-support length is
16n+64+max(0,n−51)+G plus one for each two-letter printer. Projection
only shortens these lines, and constants also fit. For the short-name
count only reserved words shorter than w consume slots below w.
Taking the least of the five resulting ceilings and the literal-tree
ceiling bounds the race.
The new ceiling is strictly below the literal-tree ceiling throughout
n=23..134.

At n=23 the ceiling is 17,864,385 characters. An executed table reaches
17,864,187. Order the bytes as 0,255,1,…,254. For each byte y in turn
list the sixteen-bit words (x,y) for preceding bytes x, then (y,x) for
x up to and including y. Pair each listed word with its cyclic
successor. Finally use the last 512 listed words as a cyclic list,
emitting every pair at forward offsets 2 through 385, in increasing
starting-index order for each offset. Reusing the earlier bytes delays
allocation of the later byte names, whose many calls then cost more.
Before this word-pair sequence, emit the fourteen nonconstant four-bit
patterns in increasing order, expanding each bit to eight identical
bits. Repeat those patterns with a cyclic shift of one, then repeat
the first two. In the original sequence repeat the 57 consecutive
pairs beginning at zero-based position 48², immediately after that
run. Truncate the end to keep 2²³ entries. The two repetitions spend
one- and two-letter names before the next new byte appears. The exact
maximum remains open.
