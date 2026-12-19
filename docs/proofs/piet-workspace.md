# Piet worst-case written workspace

The meter sums each written component's peak bit count. Exhausting every
row of every one-, two- and three-input table gives 9, 25 and 32 bits.
The tables 11, 1001 and 11111001 attain them.

## Stored entries

For m≥4 essential bits put T=2^m and C=ceil(T/3).
Let b(v)=max(1,bl(v)) and let d(v) be the entry width in the selected
strip minus its width in the opposite polarity, excluding the final
negation. Zero costs two columns; other values cost v. The area race
implies sum(d)≤1 because at most one negation separates the prices.
Checking v=0..7 gives 4b(v)−d(v)≤11, with equality at 2 and 4. The
last chunk has one bit for even m and two for odd m, so its opposite
is 1−v or 3−v. Its corresponding ceiling is 5 or 7. The total entry
payload is therefore at most S=floor((11C−5+2(m mod 2))/4).

Use k=(C−2)/4 complete twos for even m, or (C+1)/4 for odd m, following
C−1−k fours. Finish with one or two respectively. The direct width
difference is zero or minus one, and direct storage attains S bits.
The prefix of fours repeats 001 for at least T/2+3 bits. For each input,
shifting the first three rows by its power-of-two weight changes this
pattern, proving full support. Rows 1 and 2 exclude either majority,
and both outputs occur more than once. After adding sharing, the
dispersed witnesses retain the same chunk counts and full support
through nineteen inputs. Their direct strip widths beat the shared
strips, as checked from the operation sizes.

## Stack and coordinates

Beyond the entries, the strip needs at most
3m+1 stack bits. Before the first roll the largest operands are two
m-bit rows, C+2 (at most m bits), and one. Through division by three
there are at most two rows and the two-bit divisor. In the selector,
apart from the saved row, the quotient, its increment and the depth C
each fit in m−1 bits; at most two of those coexist with the literal
pushes two and one. The negative roll count adds a sign bit after the
literal operands have been consumed. Restoring the row requires only
C+1, one and two alongside it. The final remainder is at most two and
its triangular-number calculation uses at most six transient bits.
An ignored read adds only one temporary bit while building the row.
On the last input row the selector holds the row, C−1, C, two and one,
giving exactly 3m+1 extra bits.

The strip's direction and chooser stay fixed. Position costs
bl(width−1)+1; the halted flag, input cursor and read counter add
1+bl(2n−1)+bl(n). Reaching S entry bits leaves 4b(v)−d(v) short of 11
by at most three in total, so at most one complete chunk is not two or
four (zero, one, three and five fall short by two, six and seven by
four). Such a strip is within a few columns of the witness, whose
width−1 is 76, 96, 136, 208, 352, 632 and 1192 at m=4..10. These take
7, 7, 8 and then m+1 bits, clear of the next power of two. From m=11
the [depth pushes](piet-area.md) are factored and the width is about
3T/4, so m bits. A table short of S by one entry bit gains at most one
coordinate bit, since the widest strip is less than twice as wide.
Substituting full support gives the
ledger formula. A projection can only decrease the entry and operand
ceilings, and the full-arity area still bounds its coordinates.

## Other layouts

A folded turn adds at most four stack bits (two
copies of three). With at most three essential inputs the ordinary
lookup stores at most eight one-bit entries. The three-bit row,
four-bit depth (built by doubling), two and one give at most ten
additional bits, including the intermediate arithmetic of the roll.
The stack thus fits in 22 bits. Position costs at most twice the bit
length of the area, at most 3(2n+51) codels. Allow another four bits
for direction, chooser and halt, plus the two input counters. At n=5
this gives 49 bits against 61, and the triple bound grows faster
thereafter (each coordinate bit length increases by at most one per
input). At n=4 embedding all 256 three-input tables on each of the
four choices of positions and running every row gives only 33 bits.
For a product, constant or majority the stack fits in bl(n+1)+8 bits:
a signed running count or a Boolean accumulator, Boolean operands,
and the turn. Its strip area bounds its folded area by 3(3n+7).
The same position and counter calculation gives at most 33 bits at
n=4 and stays below the triple bound for every larger n.


## Group signatures

From twenty inputs use the groups and paired signatures of the
[area proof](piet-area.md), with complete chunks 4 and 2 in place of
zero and seven. Keep crossing chunks at 4 and leave two complete
marker chunks at 4 before each signature. The first three group bits
then identify the alignment as a rotation of 001. Each signature uses
exactly $d$ twos, with their positions encoding the group index.

Reserve a group with end offset 2 modulo three. Its last crossing
chunk puts its one outside the group at value 4 and inside at value 2.
Choose its value so the group contains an odd number of ones. Omit
the signatures of this group and its successor, whose marker may
change. The reserved group forces all low inputs to matter, and
each high bit changes the signature in some pair of ordinary groups.

Fill enclosed unassigned chunks to reach the same $k$ as the small
witness and keep the final partial chunk. The signature twos occupy
at most $Qd+1$ slots, below $T/12$ when $B\ge12(d+2)$. The unused
enclosed slots provide capacity above $T/12$. Filling them cannot
change the one count in any group, since both values put one bit
in each complete chunk. The total number of ones is $C$, ruling out
products and majority. The direct strip keeps the same area, entry
payload and selector peak as the dispersed witnesses. The $Q-2$
distinct normal subtables force enough child-index pushes to make
the shared strip larger, so the workspace ceiling remains attained.
