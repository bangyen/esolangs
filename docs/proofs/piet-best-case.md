# Piet best-case bounds

At scale one, default minimum area is $2n+\Theta(\sqrt n)$ codels, minimum
execution is $2n+O(1)$ steps, and minimum written workspace is
$\Theta(\log(n+1))$ bits. Through 37 inputs the exact step minimum is
$2n+1$, attained by the last-input projection.

Every construction needs at least $2n$ operations. A literal product
or majority with $m$ essential inputs reads $n$ numbers, pops $n-m$
ignored ones, combines $m-1$ retained values and prints. Constants
pop the first $n-1$ inputs, then prepare and print their result.
Both table lookups spend at least two operations per input building
the row number before printing. Each operation occupies its own
colour block and takes a transition; a separate final step detects
the blocked exit. This gives floors of $2n+1$ codels and $2n+1$ steps.

The last-input projection has $n-1$ read/pop pairs, one read and one
print. All $2n$ operations use unit blocks. Its flat strip occupies
$3(2n+2)$ codels and executes exactly $2n+1$ steps. The area race can
only reduce that area. The competing packed layouts add a push/pop
pair and a bounded number of turn and bridge steps per lane. Their
column budgets are $\sqrt{2n}+O(1)$; each full lane fits that many
unit operations up to a bounded end allowance. There are therefore
$O(\sqrt n)$ lanes, giving the execution upper bound in either layout.

A four-input projection gives the uniform execution bound
$2n+1\le E(n)\le2n+54$ for $n\ge4$. Use the final four inputs,
with output one precisely at row indices divisible by three:
`1001001001001001`. All four inputs are essential (flip any bit
from row zero). Six rows give one, excluding a literal product and
its complement. Rows 3 and 6 give one while row 10 gives zero at
the same Hamming weight, excluding a majority count. Thus the default
generator emits a triple strip at every arity. Its six little-endian
chunks all store one, the least positive push size. The complemented
sequence requires larger pushes and a final negation.

More generally, with $m\ge4$ selectors the triple strip has at least
$\lceil2^m/3\rceil$ entry pushes. The row builder uses $2+2n+2m$
operations. After it come six chunk-index operations, eleven for
selection, seven to form the within-chunk index, eleven for extraction,
and one output. Entry from the initial codel adds an ignored pop and
the blocked exit adds one step. The resulting floor is
$2n+40+2m+\lceil2^m/3\rceil$ steps. The four-input witness attains
it exactly, proving $2n+54$ is also the minimum within triple strips.
Native runs at 4, 38 and 100 inputs take 62, 130 and 254 steps.

**From 611 inputs the global execution minimum is $2n+54$.** It
suffices to exclude flat strips from the other generator families
and price the turns on their winning packed layouts.

Let $A$ be the original flat operation sequence's sum of block sizes
and $S$ the packed sum including its trailer. The flat area exceeds
$3A$. For linear families every block has size one. For a plain lookup
at most three inputs are essential, so only its depth push can exceed
two. Rebuilding a push of four or eight by doubling adds at most three
codels. The packed builder minimizes over the candidates after expansion
and adds three trailer codels. Hence $2n+3\le S\le A+6$.

Take the candidate with column budget $C=\lfloor\sqrt S\rfloor+13$.
Its width is at most $C$. A nonfinal eastward run ends at or beyond
$C-6$ and a nonfinal westward run ends at or before column nine:
the fit check can leave at most two codels unused. Thus westward runs
start at or beyond $C-5$ and eastward runs start at or before seven.
Each nonfinal lane holds at least $C-14$ codels, giving at most
$L=1+\lfloor(S-1)/(C-14)\rfloor$ lanes.

An intermediate lane fits at vertical gap two regardless of its colors.
Only the landing at the previous corner occupies the intervening row.
Its top touches the preceding pointer block, which changes color on
entry to the landing. At the new row, the landing and the run are
separated by white, including the extra landing tip after a westward
turn. All run and turn boundaries change color by construction.
At the final gap of three the upward halt tip also clears the previous
lane. The first lane is at row one and the halt extends one row below
the last, giving height at most $2L+2$.

For $1225\le S<4096$, direct integer substitution gives
$C(2L+2)<3(S-6)$ throughout. For $S\ge4096$, $C\ge77$,
$C/(C-14)\le77/63$ and $4C\le S/10$. Thus
$C(2L+2)\le2SC/(C-14)+4C<3(S-6)$ there too.
At $n\ge611$ this candidate beats the flat area, so the default
selects a packed layout. Every candidate's budget is at most $C$,
so every packed winner needs at least $S/C\ge15$ lanes
($S/(\sqrt S+13)$ increases from $1225/48$).
Four turn operations per lane change already add at least 56 steps
to the $2n$ original-operation floor. The four-input triple strip
therefore wins globally. At 611 inputs the native last-input packed
raster takes 1,381 steps and the triple strip takes 1,276.

**The same minimum holds from 286 through 610 inputs.** Count unused
lane capacity across the entire packed sequence. With a perfect fill,
the first lane holds $C-6$ codels, later westward lanes $C-10$, and
later eastward lanes $C-9$. A shortfall of $v$ at a lane end also
shortens the next lane's room by $v$, since its start follows that end.
A rejected two-codel block can waste one codel, and the trailer fit check
can waste two. Each rejected block fits on its fresh lane. With $q$
two-codel blocks, including the trailer push, total loss relative to
perfect fill is at most $H=2q+2$. This counts each loss twice.

For each of the three default budgets let $k$ be the first lane count
whose perfect capacities sum to at least $S+H$. If all $k$ lanes were
nonfinal they would already hold $S$ codels. Hence $U(S,H)$, the least
of the three values $C(2k+2)$, bounds the packed area. For linear
families $H=4$ and the flat area is at least $3(S-1)$. Direct integer
comparison gives $U(S,4)<3(S-1)$ for $575\le S<1225$; the preceding
bound handles larger $S$.

For plain lookups the triples $(S-2n,A-2n,H)$ are
$(37,31,16)$, $(47,42,20)$, $(48,43,20)$ and $(49,44,20)$.
To reproduce them, enumerate the two- and three-input tables with
full support, discard linear families, and price both polarities with
the flat and bounded builders. Each ignored read/pop adds two to both
prices and leaves $q$ fixed. For each triple and $286\le n\le610$,
$U(S,H)<3(A+3)$, the plain lookup's flat area. Thus both families
pack. Every budget is at most $\sqrt S+13$, so $S\ge575$ forces
at least 16 lanes and 60 turn operations. The triple strip wins.
At 286 inputs native execution takes 626 steps for the triple witness,
681 for the final-bit projection and 729 for XOR of the last two bits.

For $n=1$ through 37, render those operations as a strip and compare
with the three default short-bridge layouts, retaining the strip on
an area tie. The strip wins throughout. At 38 the projection packs
into 231 codels against the strip's 234 and executes 110 steps.
Constant zero attains the smaller minimum of 79 steps there, as shown below.

A lane with at most seventeen movable codels (its horizontal run and
outgoing turn) always fits at gap one on an intermediate row. Each
movable codel faces at most one previously painted codel above it;
that neighbor rules out only one of eighteen color translations. The
landing touches its preceding pointer in a different color and white
separates it from the movable run. Thus at least one phase fits.
This gives the following exact execution minima:

| Inputs | Minimum steps |
| --- | --- |
| 38 | 79 |
| 45–54 | $2n+39$ |
| 55–65 | $2n+44$ |
| 66–77 | $2n+49$ |
| 78–119, 265–266, 274–277, 280–283 | $2n+54$ |

For unit-size families try each operation count $k=2n,\ldots,2n+53$.
Longer programs already meet the triple-strip price. Use the three
greedy layouts with the trailer. For each width $W$ and lane count $L$
the area lies between $W(L+4)$ and $W(L+4+e)$, where $e$ counts
intermediate runs whose length plus turn size (four east, six west)
reaches eighteen. Only those lanes can require the second gap row.
Keep a flat strip as a possibility if $3(k+2)$ is at most the least
packed upper area. Keep a packed layout if its lower area is at most
that upper bound and strictly below the flat area. The respective
execution prices are $k+1$ and $k+4+5(L-1)$: packing adds the entry
pop, trailer, halt and five transitions per short bridge.

For plain lookups use the four $(S-2n,A-2n,H)$ triples above. At each
budget $C$ the packed run executes at least
$S-(H-2)/2+2+5(l(S,C)-1)$ steps, subtracting the extra codel for
each size-two block. Its area is at most $C(2l(S+H,C)+2)$, or
$C(l(S+H,C)+4)$ for $C\le21$: even a full intermediate run and
turn then occupy at most seventeen codels. Keep the flat possibility
only if $3(A+3)$ fits all three upper bounds. Its execution floor is
$A-12+2$ since at most twelve codels are excess over the flat
operation count (seven for the depth push, three for selector weights
and two in the roll setup). Taking the least surviving floor across
families and the triple strip gives the table. Constant zero at 38,
the last-input projection at 45–77, and the four-selector triple strip
in the remaining rows attain these floors.

All runs write the successful-read count and input cursor, reaching
$n$ and $2n-1$ respectively. On the projection's zero row the stack
holds at most one input bit between operations. A packed turn adds at
most two small operands and consumes them before the next lane.
Direction, chooser and halt flag have bounded width. Both raster
coordinates are bounded by the linear area, giving the matching
logarithmic workspace upper bound.

Through 37 inputs the exact minimum area is $6n+6$ codels. A strip
has three rows and at least $2n+2$ columns, including the entry and
halt blocks. A packed raster adds two operations to the original
sequence, so its horizontal runs occupy at least $2n+2$ codels. With
one or two lanes it has at least three rows per lane (the last lane
after a turn is separated by three rows). Hence its area is at least
three times the total run length.

With three or more lanes the height is at least seven. For a column
budget $C\ge18$, the first lane starts at column two and has room
$C-6$. Its first rejected block has size at most two: the special
penultimate block and final pop would both fit on the second lane.
Thus it uses at least $C-7$ codels, and the right turn extends three
columns past the end of that run. The width is at least $C-1\ge17$.
The resulting 119-codel floor exceeds $6n+6$ through 18 inputs.
The last-input strip attains the minimum throughout.

For 19 through 44 inputs the following finite lower-bound calculation
accounts for all default layouts. Let $A$ be the last-input
projection's emitted area. A packed raster with $L\ge2$ lanes has
height at least $L+4$ (the first lane is at row one, the final gap
is three, and the halt extends one row below). One lane needs three
rows. Compare the strip floor $6n+6$ with these two packed floors:

* Constant, literal-product and majority operations all have unit
  size. For each operation count $k$ from $2n$ through $A-3$, append
  the two trailer blocks of sizes two and one. Run the packer's
  greedy lane placement (`_lanes`, duplicate and short both true) on
  those sizes for budgets $\max(18,\lfloor\sqrt{k+3}\rfloor+j)$,
  $j=5,9,13$. Multiply each actual width by the height floor.
  Larger $k$ costs more than $A$ in run codels alone.
* A packed table lookup has at least $2n+17$ run codels: the
  row-number builder spends at least $2n+2$, selection uses eleven
  operations, printing uses one, and the trailer uses three codels.
  Bounded push expansion preserves this operation-count floor.
  For $L\ge3$ and budget $C$ its runs hold at most
  $L(C-9)+3-\lfloor L/2\rfloor$ codels. The first eastward run
  fits $C-6$. Westward runs start at or before $C-3$ and stop at or
  after column seven. Later eastward runs start at or after five
  and stop at or before $C-4$. For each $3\le L\le A/17$ and
  $18\le C\le 1+\lfloor A/(L+4)\rfloor$ satisfying the capacity
  floor, charge $(L+4)(C-1)$ codels. Larger dimensions cannot beat
  $A$; one and two lanes already meet the strip floor.

The least of the floors equals the rendered witness area at each
arity. It is $6n+6$ through 37, then 231 at 38, 240 at 39 and 242
from 40 through 44. At 39 the strip wins again, so the execution
floor of 79 steps is attained there as well.

For $45\le n\le286$ the following integer formula gives the exact
minimum area. Set $A=6n+6$. For each $2n\le k\le A-3$ price the
$k$ unit blocks and trailer as above: for each of the three budgets
multiply the actual greedy width by three for one lane or $L+4$
otherwise. Minimize over budgets and $k$, taking the smallest minimizing
$k$ for the witness. The resulting areas include 264 codels at 45
inputs, 405 at 92 and 925 at 286.

To check the other families, strips cost at least $A$. For a packed
plain lookup use each of the four $S-2n$ values above and its three
budgets $C$. Add perfect lane capacities ($C-6$ first, then alternating
$C-10,C-9$) until their sum reaches $S$; call the count $L_0$.
Every such lookup fills multiple lanes. Its first rejection precedes
the trailer, so the first eastward run misses at most one codel and
its turn gives width at least $C-1$. The area is therefore at least
$(C-1)(L_0+4)$. Direct substitution across the 242 arities gives
both this floor and the strip floor at least the unit-block minimum.

For attainment put $d=k-2n$ (at most 15 here). If $d=0$, project one
bit. Otherwise take the conjunction of $2d$ consecutive inputs,
negating the first $d$. Its direct product costs $k$ operations;
summing the opposite polarity needs one additional NOT. Ignored
positions cost one read/pop pair each. Try placing the retained block
last, then after $g$ ignored inputs for $0\le g\le19$ that fit.
Render the default area race and take the first layout reaching the
formula. These placements attain it throughout the interval, including
color collisions in the packed renderer. Executing the attaining
rasters on row zero prints zero at every arity.

For arbitrarily large $n$, write $M(n)$ for the default minimum area.
The unused space has square-root order, with the following bounds:
$$
2n+\tfrac{27}{2}\sqrt{2n}-O(1)\le M(n)
\le 2n+\tfrac{29}{2}\sqrt{2n}+O(1).
$$
For the upper bound take the last-input projection. Its packed layouts
fit every intermediate lane at gap one. To see this, each ordinary
read or pop preserves hue parity, as do the turn push and duplicate.
Of the two pointer blocks only the last has opposite parity, occupying
one codel. The landing from the preceding row may add one exceptional
codel; white cannot cause a color collision. The initial entry block
has the same hue as the first run after its ignored pop.

Induct on the intermediate rows. The preceding row has at most two
exceptional codels: the output can only lie on the last or penultimate
row, since the trailer pair always fits together. On the new row the
output can precede a turn, in which case at most five turn codels
have exceptional parity (the westward push occupies three). Choose
the translating phase so the two ordinary parities differ. Of its nine
possible colors, at most two are forbidden over previous exceptions
and at most five over new exceptions: each vertical contact excludes
only one translation. The fixed landing touches its preceding pointer
block in a different color and is separated horizontally from the run
by white. Thus a phase fits. The final gap of three isolates the halt
as above. In particular each projection layout with $L\ge2$ has
exact height $L+4$. At 287 and 2,048 inputs the emitted projection
measures $37\times25$ and $77\times65$ codels, respectively.

The sum of perfect capacities of $L$ lanes is
$L(C-19/2)+O(1)$ by the alternating capacities above. The constant
error is uniform in both $C$ and $L$. For the projection $S=2n+3$
and the total loss across nonfinal lanes is at most four. Consequently
$L\le S/(C-19/2)+1+O(1/C)$. Multiplying $L+4$ by $C$ and substituting
$C=\sqrt S+O(1)$ gives the upper bound.

Conversely every packed candidate has $L\ge(S-O(1))/(C-19/2)$.
For sufficiently large $S$, at least one nonfinal eastward lane fills
to column $C-4$, making the actual width $C$. Indeed $L\ge S/C$
grows unboundedly, while at most nine two-codel blocks (including the
trailer) can cause a shortfall. Selectors beyond three use a flat
triple strip or a unit-size linear family. Multiplying this width by
the height floor $L+4$ gives $S+(19/2+4)\sqrt S-O(1)$; $S\ge2n+3$.
Every flat strip costs at least $6n+6$ and also meets the lower bound
for sufficiently large $n$.

**Exact area from 287 inputs onward.** Put $s=2n+3$, $q=\lfloor\sqrt{s}\rfloor$.
For each $t\in\{s,(q+1)^2\}$ and $j\in\{5,9,13\}$ set
$C=\lfloor\sqrt t\rfloor+j$. Let $l(t,C)$ be the least positive $l$
with $P(l,C)=l(C-9)+3-\lfloor l/2\rfloor\ge t$. The minimum area is
$$M(n)=\min_{t,j} C\bigl(l(t,C)+4\bigr).$$
Use the smaller $t$ on a tie. For example the two budgets in payload
size give 5,082 codels at 2,090 inputs and 5,148 at 2,100 inputs;
the latter witness adds 22 NOT operations.

Here $P$ sums the perfect lane capacities. For $q\ge64$ every packed
candidate has full width $C$: at least $q^2/(q+13)$ lanes are required
at the smallest possible square root, and this bound increases thereafter.
There are more nonfinal eastward lanes than the nine potentially wasted
two-codel blocks. The height bound gives $C(l+4)$ as a floor. For a
fixed integer square root $u$ and offset $j$ this floor increases
weakly with payload size. At $u^2$, substituting $C=u+j$ into $P$
gives $l=u-j+10$ for all three offsets when $u\ge64$.
The least floor there is $(u+13)(u+1)$, increasing with $u$.
Thus the first two square-root ranges supply the global floor.
The strip floor $6n+6$ is larger: already the $q+13$ budget fits
$s<(q+1)^2$ in at most $q-1$ lanes.

To attain the floor use a conjunction with one positive seed input
and $d=t-s$ successive pairs of retained inputs, each negative then
positive. All other inputs are ignored. Its multiplication form has
$2n+d$ unit operations; the summed form negates the $d+1$ positive
inputs and adds a final NOT. For $d=0$ this is the first-input
projection. Appending the trailer gives exactly $t$ codels. Unit
operations fill the ideal lanes; if the last three codels would
straddle a boundary they move together to the final lane, leaving
the same lane count as $l(t,C)$.

Read the seed first. For pair $i=1,\ldots,d$, append ignored read/pop
pairs until the operation count first reaches or exceeds $P(i,C)$.
Then emit read, NOT, multiply, read, multiply. Finish with the remaining
ignored reads and output. Each five-operation group begins within one
codel of the start of its own lane. There is room: if the next square
wins strictly then $s>P(q-2,q+13)$, since otherwise the current
candidate costs at most $(q+13)(q+2)$. Hence $d<q/2+5$, while the
next square's winning budget has $q-2$ lanes. The groups end several
lanes before the output.

Each group has only two codels of exceptional hue parity, between its
two multiplications. On an ordinary intermediate row, including its
turn, there are at most three moving exceptions. The preceding row
has at most four including its fixed landing. At most seven of the
nine opposite-parity phases can therefore collide. Near the output
there are no groups, and the preceding projection argument applies.
This realizes height $l+4$ for the winning budget. The generator's
area race can only reduce this witness to the already proved floor.

For the finite transition $287\le n\le2046$, the same six-price
formula and group placement work. To reproduce the lower comparison,
call its value $D$. For unit layouts check $C(l(t,C)+4)\ge D$ for
$s\le t\le D$ at all three offsets; a larger payload alone exceeds $D$.
The first eastward lane fills to width $C$. For each of the four
plain-lookup payloads above use the same check, subtracting one from
$C$ in the area product when $\lfloor l/2\rfloor\le9$. Otherwise at
least one nonfinal eastward lane fills. The strip floor also exceeds
$D$ throughout. Rendering the indicated conjunction and executing it
with only the seed input set verifies all 1,760 areas and outputs.

Through 37 inputs and at 39 inputs minimum workspace is
$b(2n+1)+3+b(2n-1)+b(n)$ bits, where $b$ is bit length. In addition
to the two input counters, every run writes the halt flag. A flat
strip reaches column $2n+1$ or higher; its two-coordinate position
costs at least $b(2n+1)+1$ bits and the first read charges at least
one stack bit. The same floors apply to a single packed lane, whose
horizontal run alone spans at least $2n+2$ codels.

For multiple lanes, even the special three-codel fit check leaves at
most two unused codels on the first lane. Its run therefore reaches
at least column twelve, charging at least five position bits. Turning
west charges two direction bits, and duplicating the first turn operand
puts two integers on the stack. These components total at least nine
bits, covering $b(2n+1)+2$ throughout the claimed range. On row zero
the last-input strip attains the position and stack floors with a
fixed direction and chooser.

At 38 inputs the exact workspace minimum is 24 bits. The input cursor,
read count and halt flag cost 14 bits together. A strip reaches column
77, charging at least eight position bits. Both constants use two
stack entries, as do all tables with multiple essential inputs (the
next retained read or the lookup entries). A projection with a later
ignored read retains the answer below that read. Only the two signed
last-input projections could use one stack bit on a strip; rendering
both at 38 inputs selects packed rasters. Constant zero does select
the strip, attaining 24 bits on row zero with a two-bit stack.

A single packed lane also reaches column 77 and pushes two in its
trailer. With two lanes at least one run spans 39 codels, charging at
least seven position bits; the turn costs two direction and two stack
bits. With three or more lanes the first westward lane turns back
east by pushing and duplicating three. Its four stack bits, two
direction bits and the five-bit position floor suffice.

More generally the workspace minimum is $3\log_2 n+O(1)$ bits. The
two input counters contribute $2\log_2 n+O(1)$. A strip reaches column
$2n+1$. A packed raster with budget $C$ and $L$ lanes has $LC\ge2n$
since each horizontal run occupies at most $C$ codels. For $L\le5$
some run spans at least $2n/5$ codels. Otherwise consider the last
eastward lane that turns west. It is among the final three lanes,
at row at least $L-2$. Its fit check leaves at most two codels unused,
so it reaches column at least $C-6$. The two coordinates at this one
position thus cost at least $\log_2 n-O(1)$ bits. Conversely the
last-input projection has linear area, so its position costs at most
$\log_2 n+O(1)$ bits in either layout. Its stack and all other components
apart from the input counters have bounded width.

Workspace is exact on an unbounded set of arities. Put
$q=\lfloor\sqrt{2n+3}\rfloor$ and $p=\lfloor\log_2 q\rfloor$.
For $p\ge5$ and $2^p+5\le q\le2^{p+1}-13$ the minimum is
$$2b(q)+8+b(2n-1)+b(n)\quad\text{bits}.$$

For any packed payload $S\ge2n+3$ write $u=\lfloor\sqrt S\rfloor$.
The budget is at most $u+13$. Even at this widest budget the
perfect capacity $P(u-4,u+13)=u^2-13-\lfloor(u-4)/2\rfloor$
is smaller than $S$, so $L\ge u-3$. On the last eastward turn the position bound
above gives a row at least $L-2$ and a column at least $C-6\ge u-1$.
Both coordinates there need at least $b(q)$ bits. Direction costs two
bits and halt one.

A packed linear program also needs five stack bits. At its fourth
lane end, a west-to-east turn, the number of completed unit operations
is $4C-35$, odd by the perfect-capacity formula. This end is well
before the output: even $4C$ is smaller than $S-4$ for $u\ge37$.
Until the first retained input the operations alternate reads and
pops, so an odd boundary holds a value. Once an input is retained,
the linear builders keep at least one stack entry until output.
The constants likewise alternate reads and pops until their final read.
Pushing and duplicating three at this turn therefore costs four bits
above a nonempty stack. A plain lookup already holds at least four
entries when the row builder pushes its initial operand. A triple
strip holds at least six entries then pushes a seventh. Its horizontal
position costs at least $b(2n+1)+1\ge2b(q)$, covering the packed
position charge, and the seven stack bits cover the direction and stack
charges together. Other flat strips lose the area race in this range.

The last-input projection attains the formula on row zero. Each of its
budgets is between $q+5$ and $q+13$. Perfect capacities give
$P(q+8,q+5)>(q+1)^2$ for $q\ge37$, so even the narrowest budget
needs at most $q+8$ lanes. Its width is at most $q+13$ and height at
most $q+12$ by the gap-one proof. Coordinates start at zero, so both fit in
$b(q)$ bits throughout. At most one input bit is live under the turn
operands, the trailer pair stays together and the chooser is fixed.
The first band covers 683 through 1,350 inputs. Native row-zero runs
give 41 bits at 683 inputs, 42 at 1,024 and 43 at 1,350. They give 47 bits at 2,379 inputs, 49 at 6,726 and
53 at 8,850 ($q=69,115,133$).
The intervals omit only a bounded number of square-root values around
each power of two: through $n=N$ the omitted arities number
$O(\sqrt N)$ by summing their widths geometrically.

The three budgets also certify individual arities near a coordinate
width transition. For $n\ge286$ set $s=2n+3$. For each offset
$j\in\{5,9,13\}$ take $C=q+j$ and $L=l(s,C)$ as in the area formula.
Let $D$ be the least of $b(s-2)+1$ and the following two quantities
over all three offsets:
$$b(C-3)+b(L-1),\qquad b(C-2)+b(q+10-j).$$
Let $U$ be the largest $b(C-1)+b(L+3)$ among the offsets minimizing
$C(L+4)$. Whenever $D=U$ the exact workspace is
$$D+8+b(2n-1)+b(n).$$

The strip supplies the first position floor. For a packed payload
with square root $q$ the last eastward turn supplies the second.
Its run ends at or beyond column $C-6$. The four unit turn blocks
place its corner three columns farther east. The machine steps down
into the landing at that column and at least one row below the turn,
which itself lies at row $L-2$ or later.
For square root $u\ge q+1$, substituting $u+9-j$ lanes into $P$
gives $u^2-(j-9)^2+3-\lfloor(u+9-j)/2\rfloor<u^2$.
Thus at least $u+10-j$ lanes are needed. The resulting row and column
floors both increase with $u$, giving the third term at $q+1$.
From 286 inputs non-triple strips lose the area race as proved above,
and $4C<S-4$ already holds for $u\ge23$. Thus the same stack and
direction floors apply. For the projection
each budget has full width (its first unit lane fills) and height
$L+4$. Taking the largest position bound on an area tie covers every
winning layout.

Through 10,000 inputs this test adds 1,234 arities outside the bands
above, including 154 below 683 inputs. Native row-zero projections
attain 38 bits at 363 inputs and 41 at 682. They attain 43, 44, 47, 50 and 53 bits
at 1,361, 1,859, 2,325, 7,811 and 8,741 inputs, respectively.

A tighter projection bound uses the final lane. For each minimizing
budget put $r=s-P(L-1,C)$, $d=\max(0,3-r)$ and $h=\max(3,r)$.
If $L$ is odd let $x=5+d$ and $e=x+h$. Otherwise let $x=C-3-d$
and $e=x-h$. Replace the enclosing-raster price in $U$ by
$$\max\{b(C-1)+b(L),\ b(\max(x,e))+b(L+2)\}.$$

Every lane before the last fills to its perfect capacity except when
the three-codel trailer moves intact, leaving $d$ unused codels on
the penultimate lane. A full westward run ends at column seven and
the next starts two columns left. A full eastward run ends at $C-4$
and the next starts one column right. Accounting for the shortfall
gives the stated start $x$, payload $h$ and halt column $e$.
Through entry into the last landing the machine reaches at most row
$L$. It leaves that block across white and enters the final run at
row $L+2$. The horizontal run enters the halt at its middle codel,
so every remaining position is on that row between $x$ and $e$.

This certifies 404 further arities through 10,000 inputs. Native
row-zero runs attain 38 bits at 382 and 440 inputs, 50 at 8,060
and 52 at 8,471.

Other witnesses can change the winning budget. Keep the lower price
$D$ at $s$, and recompute the final-lane upper price at $s+1$ for
the negated last input. Its one extra NOT preserves hue parity and
uses one stack entry, so the projection proof applies unchanged.
This proves 22 more minima through 10,000 inputs.

For $k\ge2$ use the final $2k+1$ inputs as a positive seed followed
by $k$ negative-positive pairs in a conjunction. The direct product
has payload $s+k$, as in the area construction. Recompute all three
budgets at this payload. If every final lane has $h\ge5k+5$, it holds
the seed read, all five operations per pair, the output and the
three-codel trailer. Earlier lanes contain only ignored read/pop pairs,
so their gap-one and five-stack-bit bounds hold. The final gap of
three isolates the conjunction; it holds at most two one-bit values
on row zero. The same final-lane price thus bounds this witness too.

Taking the least qualifying upper price certifies 13 further arities
through 10,000 inputs. It suffices to try $5k\le q+14$ there since
$2k+1\le n$ and $5k+5\le\lfloor\sqrt{s+k}\rfloor+13$ are necessary.
Native runs attain 38 bits at 442 inputs with negation, and 44, 46
and 52 bits at 2,045, 2,174 and 8,443 inputs with $k=3,5,11$.

**Only linear families can minimize workspace from 286 inputs onward.**
Write $w=b(q)$. The last-input projection uses at most $2w+2$
position bits: $P(q+9,q+5)>(q+1)^2$ for $q\ge23$, so its width
and height are at most $q+13$. Each coordinate is below $2q$.
Its stack, direction and halt flag add eight bits.

In a plain lookup, immediately before the first selection roll, the
stack holds at least four entries, the row, the depth (at least four),
two and one. These require at least eleven bits even on row zero.
The bounded builder reconstructs large depths before this roll.
Its packed position needs at least $2w-2$ bits: at the last eastward
landing the column is at least $u+2$ and the row at least $u-4$,
both at least $q/2$. Direction and halt add three more bits.
This exceeds the projection ceiling before the common input counters.

In a triple strip, immediately before the first roll, at least six
entries lie below two copies of the row, a depth of at least eight
and one. This costs at least thirteen stack bits. The strip position
costs at least $b(s-2)+1\ge2w-1$ bits and the halt flag adds one.
Other flat strips lose the area race. On row zero at 286 inputs the
last-input projection, two-input XOR and four-input triple witness use
38, 44 and 45 bits respectively; at 2,048 they use 45, 52 and 53.

For $n\ge286$ the linear layouts give a finite workspace test. For
each integer payload $s\le t\le4n+10$ and each of its three budgets
$C$, use $L,r,d,x,e$ from the final-lane formula with $t$ in place
of $s$. All linear builders use unit operations before the trailer:
there are at most $n$ reads, $n$ pops, $n$ literal or threshold
operations and $n$ combines, plus the bounded output and trailer.
Thus this range contains every candidate.

Start the position price $B(t,C)$ at $b(\max(x,e))+b(L+2)$.
For odd $L$ take its maximum with $b(C-1)+b(L-1)$. For even $L$
take its maximum with both $b(C-1)+b(L-2)$ and $b(C-1-d)+b(L)$.
These are the last eastward landings. For odd $L$ the last such turn
fills completely. For even $L$ the penultimate lane can fall short
by $d$, and the preceding eastward turn fills completely. The machine
visits each stated corner one row below its turn. Extra vertical gaps
only increase the row coordinates. On the final row the machine visits
both the run start and the halt. This proves the floor. For a gap-one
projection the same price is exact: earlier right corners are no
farther east or south, and each left landing is covered by its adjacent
run. In particular the last left landing lies left of $x$.

Minimize $B$ over all payloads and budgets for a lower bound. At $t=s$
maximize $B$ among the area-winning budgets for a projection upper
bound. When the two coincide, adding $8+b(2n-1)+b(n)$ gives the exact
workspace. The test agrees at 8,448 of the 9,715 arities from 286
through 10,000. Native row-zero runs attain 38 bits at 313 and 325
inputs and 53 bits at 9,999.

The same lower bound is within one bit at every arity from 286 to
10,000. To reproduce the upper comparison use the last input and its
negation, then try $2\le k\le\lfloor(q+20)/5\rfloor$. Complement a
conjunction on the final $m=\max(2,2k-3)$ inputs, with $k-1$ negative
literals first and the rest positive. The direct form adds $k$ NOTs.
The summed form uses at least as many operations and the direct form
wins a tie. Thus the packed payload is $t=s+k$.

At this payload consider only budgets minimizing $C(L+4)$. Use the
witness if every such budget has $h\ge2m+k+1$. The retained suffix,
including output and trailer, occupies $2m+k+3$ codels. Only its first
read and NOT can precede the final lane. Both preserve hue parity and
leave at most one input bit under a turn. All intermediate gaps are
therefore one and the final gap of three isolates the rest of the
conjunction, whose Boolean operations need at most two stack bits.
These budgets attain the ideal area. Every other budget has a strictly
larger area floor, so the largest $B(t,C)$ over the minimizing budgets
bounds the winner.

Against the all-payload lower bound, the least of these witness prices
matches at 8,633 arities and exceeds it by one bit at the remaining
1,082. Native row-zero runs attain 38 bits at 412, 487 and 508 inputs
and 43 bits at 1,356, with $k=2,3,5,9$ respectively.

The one-bit workspace bound extends down to 256 inputs. For
$256\le n\le285$ every linear payload satisfies $515\le t\le1150$.
At each budget use the perfect lane sizes, subtracting $d$ from the
penultimate lane. Count intermediate lanes (excluding the first and
last) whose payload plus turn occupies at least eighteen codels; call
this count $z$. The seventeen-codel phase argument gives an area
ceiling $C(L+4+z)$. Over all 636 integer payloads the least of the
three ceilings is strictly below the flat area $3(t-1)$. This check
uses only $P(i,C)-P(i-1,C)$ for each intermediate lane and turn
sizes four east and six west.

Here $q\ge22$, so $P(q+9,q+5)>(q+1)^2$ and the projection ceiling
and packed lookup exclusion still apply. Even a flat plain lookup
requires eleven stack bits, one halt bit and $b(2n+1)+1$ position
bits, exceeding the projection ceiling. The triple-strip argument is
unchanged. The fourth unit lane ends before output since
$4(q+13)<q^2-4$, also for every larger payload root.

The all-payload floor and final-lane witnesses now match at 256–258,
264–270 and 277–281 inputs; they differ by one bit at the other
fifteen arities through 285. Native runs use 36 bits at 256 and
37 bits at 265, 270 and 278 inputs.

**At 45 through 105 inputs the exact workspace minimum is**
$$17+b(2n-1)+b(n).$$
In this range every linear payload satisfies $93\le t\le3n+7\le322$.
The retained reads replace ignored pops with at most one combine each.
A literal product adds at most one NOT per input; a majority adds at
most $n$ threshold operations, three final comparison operations and
an optional NOT before output. The trailer costs three codels.

Apply the intermediate-lane area ceiling above with
$C=\max(18,\lfloor\sqrt t\rfloor+j)$. Its minimum over the three
budgets is strictly below $3(t-1)$ at every integer payload from 92
through 323. Thus all linear winners pack. The fourth turn precedes
output throughout, giving the five-bit stack floor. A packed plain
lookup already needs eleven stack bits, two direction bits and a halt
bit; its first eastward corner alone charges at least four position
bits. Flat lookups likewise exceed the claimed price by the strip and
stack floors.

For each $n$ minimize $B(t,C)$ for $2n+3\le t\le3n+7$ over all three
budgets with the same minimum width of eighteen. This minimum is nine
at every arity in the range. Running the emitted last-input
projection on row zero attains the floor at all 61 arities. The runs use 30, 31, 32 and 32 bits at
45, 64, 85 and 105 inputs.

For the preceding five arities, the same area comparison leaves flat
linear candidates only at payloads 83–85 and 89–91, subject to
$t\ge2n+3$. The packed last-input witness uses 29 bits at 40–42
inputs and 30 bits at 43–44.

**The exact workspace minimum is 29 bits at 40–42 inputs and 30 at
43–44.** Each remaining flat candidate above has a 22-column budget
and seven lanes. Gap one on every intermediate lane gives area 242,
strictly below the flat strip. An eastward intermediate lane has at
most seventeen movable codels. A full westward lane has eighteen,
at columns 2 through 19. After the first bend, the preceding eastward
lane has white at columns three and four between its landing and its
run. Thus at most seventeen contacts can forbid a phase there.

For the second lane the first row is fixed. The following finite
color comparison covers every possible prefix. Generate input tokens
until at least 28 operations have been emitted. An ignored token is
read/pop. A retained token is read, optionally NOT, then a combine
unless it is the first retained token. Use multiply throughout or
add throughout. This includes the initial reads of constants and
majorities, since all 40 or more inputs must be read before the
trailer or threshold. There are 1,664,079 token sequences per combine
when stopping at the first token reaching 28 operations.

Compare the eighteen colors at columns 2 through 19. Paint the first
sixteen operations east starting at column two, then the push and
duplicate blocks. Starting at column nineteen, paint the next twelve
operations west, then the three-codel push, duplicate and two pointer
blocks. Each codel uses the color before its operation. Start each
run at color zero and count distinct componentwise differences between
the rows modulo six hues and three lightnesses. The maximum is 17 for
both combines. These differences are exactly the forbidden relative
phases, so a gap-one placement exists. The fixed landing touches the
preceding pointer in a different color and is separated from the run
by white.

The linear position floor $B$ over the same payload range is eight
bits through 42 inputs and nine for 43–44. The fourth turn precedes
output even at the widest budget, since $P(4,C)=4C-35$. The lookup
stack floors still exclude both lookup families. The emitted last-input
rasters measure 22 by 11 codels and attain the minima on row zero at
all five arities.

**The same minimum $17+b(2n-1)+b(n)$ holds from 106 through 137
inputs.** Refine the flat-area comparison in two ways. At width 23,
only lane two can require an extra row. A later eastward lane has at
most eighteen movable codels; at full length it faces white at column
$C-2$ on the preceding westward row. Thus it fits at gap one. A later
westward lane has at most nineteen movable codels, with columns three
and four facing white after that gap-one eastward landing. Shortening
a run only removes contacts.

For a majority, two adjacent intermediate runs consisting entirely
of the repeated threshold pair push-one/subtract also fit at gap one.
On their overlapping payloads each two-column advance changes the
color difference by twice the pair's change, up to sign. This has
order three modulo the six hues and three lightnesses, hence at most
six different forbidden phases occur there. The outgoing turn adds
at most six contacts. At the other end at most three codels overlap
the preceding turn (columns 5–7 on the left or $C-4,C-3$ on the
right). The fixed landing on the preceding row adds at most two.
Together these forbid at most seventeen phases.

Recompute $C(L+4+z)$ as above. At width 23 cap $z$ at one. For
majorities also omit from $z$ each lane $i\ge3$ for which
$P(i-2,C)\ge2n-1$ and $P(i,C)\le2n-1+2\lfloor m/2\rfloor$,
where $m$ is the number of essential inputs. Both runs then lie in
the threshold pairs. Use the stronger of the two ceilings where
both apply. For constants and literal products check all payloads
from $s$ to $2n+\lfloor(n+1)/2\rfloor+4$: the shorter polarity needs
at most $\lfloor(m+1)/2\rfloor$ literal or final NOTs before the
optional complement. For majorities check
$t=2n+6+2\lfloor m/2\rfloor+f$ for $3\le m\le n$ and $f=0,1$.
The least area ceiling is below $3(t-1)$ throughout. The lookup
exclusions still apply and the minimum $B$ over the full linear
payload range is nine at every arity.

Row-zero executions attain the floor throughout. Use the last input
at 106–120 and 127, and its negation at 126. Else use the complemented
conjunction above with $m=2k-3$ consecutive retained inputs and $g$
trailing ignored inputs. At 121–125 the successive $(k,g)$ pairs are
$(11,0),(9,0),(7,2),(5,1),(3,0)$. At 128–137 use $k=24-2(n-128)$
and successive $g$ values $6,2,1,3,2,1,0,2,0,0$. At 128 and 129
shift the negative-literal positions one place cyclically to the left.
These large conjunctions can be rendered directly from their read,
NOT, multiply and pop sequence without expanding the truth table.

**At 138 through 142 inputs the exact minimum is 34 bits.** The
preceding area comparisons still exclude flat constants and literal
products. For majorities, keep every $(t,h)$ whose flat strip survives
the area comparison, where $h=\lfloor m/2\rfloor$. At each arity
the least surviving $t$ is 364, and the least $h$ is respectively
41, 40, 39, 38 and 37.

If the input sum is $v$, the threshold loop starts with $v$ and ends
with $v-h$. Each occurs beneath a pushed one: the first threshold
subtraction and the final comparison both start with that push.
At least one magnitude is at least $\lceil h/2\rceil$, so the stack
costs at least six bits on every row. The flat halt at column $t-2$
and row one costs ten position bits, and the halt flag costs one.
This meets the packed floor of seventeen bits before the input
counters. The lookup exclusions still apply.

The emitted witnesses attain 34 bits on row zero with no trailing
ignored inputs: use the complemented conjunction with $k=4,2,4$ at
138, 139 and 142 inputs, and the last-input projection at 140 and 141.

**Minimum execution is $2n+34$ at 40–44 inputs and $2n+54$ at
120–152.** In the first range all linear winners pack by the bend
proof. The perfect-capacity test requires at least seven lanes for
every payload from $2n+3$ up to the witness price. For plain lookups
the earlier three area ceilings exclude the flat strip except for the
two-selector case at 40 inputs. There the two XOR polarities and all
780 selector pairs have a packed area ceiling of at most 323 against
the flat 342: take the least actual width times $L+4$ over budgets
at most 21. The earlier packed lookup step floor exceeds $2n+34$.
The last-input witness runs in 114, 116, 118, 120 and 122 steps.

At 120–152 inputs, any linear strip faster than $2n+54$ has payload
at most $2n+55\le359$. The area exclusions through payload 360 rule
it out. A packed linear contender needs at least eleven lanes by
the perfect-capacity test, so its ten turns suffice.

To exclude a flat plain lookup in this range, bound its extra gap
rows before selection. The entry pushes, NOTs, reads and pops preserve
hue parity. In each essential row-number update only the two codels
between multiplication and addition have exceptional parity. Mark a
turn that splits this three-operation group. An intermediate gap needs
no extra row unless its preceding or outgoing turn is marked, or its
two payloads together touch all three groups for a three-selector
lookup. Otherwise these payloads have at most four exceptional codels.
The preceding landing adds at most two, and each turn at most one.
At least one of the nine opposite-parity translations fits.

There are at most $2m$ exceptional gaps for $m=2,3$ selectors. Each
split affects at most two gaps. If a pair of rows touches all three
groups, all three groups lie within four consecutive rows, since no
three-operation group spans more than two. Every exceptional gap then
touches that four-row interval, giving at most five. For two selectors
the four-exception payload bound always applies to unmarked turns.

The suffix from selection through the trailer occupies at most $T=24$
codels for two selectors and 27 for three, including negation.
At most $1+\lfloor(T-4)/(C-14)\rfloor$ nonfinal lanes can contain
suffix operations: the first contains at least one, the final lane
at least three and each complete intervening lane at least $C-14$.
In the area ceiling $C(2l+2)$ with $l=l(S+H,C)$, replace $2l+2$ by
the smaller of itself and $l+4+2m+1+\lfloor(T-4)/(C-14)\rfloor$;
retain $l+4$ for $C\le21$. For all four lookup prices at every arity
120–152 the least ceiling is strictly below $3(A+3)$. The packed
step floor exceeds the triple-strip price throughout. The four-input
triple witness attains $2n+54$ in native runs at all 33 arities.

**Minimum execution is also $2n+54$ at 256–285 inputs.** Apply the
preceding lookup ceiling to the same four prices for $153\le n\le285$.
Subtract the least ceiling over the three budgets from $3(A+3)$:
the smallest difference is 135 codels. Thus every plain lookup packs.
The packed step floor above is at least $2n+107$ throughout.

For packed linear programs only payloads $2n+3\le t\le2n+55$ can
beat the triple witness. Minimizing $t+1+5(l(t,C)-1)$ over that range
and the three budgets gives at least $2n+74$ throughout. At 256–285
the workspace proof already excludes every flat linear program by
area. The four-input triple witness takes $2n+54$ steps on row zero
at each arity. At 153–255 only a flat linear winner can be faster.

For the remaining $153\le n\le255$, the flat-area test gives a
stronger execution floor at 57 arities. A flat linear winner with
payload $t$ takes $t-2$ steps. For each $309\le t\le565$, retain it
only if $3(t-1)$ fits the intermediate-lane ceiling $C(L+4+z)$ at
all three budgets, with $z$ capped at one for width 23 as above.
The surviving payloads are
361–385, 387–399, 404–419, 427–440, 445–454, 470–477, 489–491
and 514. The lower bound is the smaller of $2n+54$ and the least
$t-2$ on this list with $t\ge2n+3$, omitting the latter if absent.
In particular, the minimum at 153 inputs is either 359 or 360 steps;
only a flat strip with payload 361 can attain 359. At 245 inputs the
interval is 512–544 steps, with payload 514 the only faster possibility.

**The minimum is $2n+54$ at 252–255 inputs.** Only payload 514 can
beat it. At budget 27 this payload uses 30 lanes. Pair lanes 3–4,
5–6, through 27–28. Each pair whose 35 operations alternate reads
with pops or combines saves at least one row against the height
ceiling of 62. A combine is uniformly add or uniformly multiply;
the alternation can start on either operation.

If the eastward lane of a pair fits at gap one, the saving is already
realized. Otherwise it starts at gap two with the first translation
$(1,0)$: white separates the run from the landing and the preceding
run is two rows away. Relative to the eastward run's initial color,
the landing at columns two and three therefore has hue five and
lightness zero. To check the next gap, paint 18 operations east from
column five and 17 west from column 24, followed by their usual
four- and six-codel turns. Start both runs at color zero. Collect
componentwise color differences modulo $(6,3)$ at columns painted
on both rows, including the eastward landing. For each combine the
two alignments have $2^{17}$ and $2^{18}$ possible pop/combine
sequences. None covers all eighteen differences, so a translation
fits the westward lane at gap one.

A literal product has $514-(2n+3)\le7$ NOTs. Each spoils at most
one pair. If the unpaired first retained read spoils another pair,
the first two lanes contain only ignored reads and pops, so their
gap saves a row independently. Output lies beyond lane 28, which
ends after operation 493. Constant endings and majority threshold
operations also follow that lane (the majority reads alone use
$2n-1$ operations). Thus at least six gaps save a row in every case.
The packed area is at most $27(62-6)=1512$ against the flat strip's
1539 codels. The triple witness runs in 558, 560, 562 and 564 steps.

The same row comparison raises the execution floor at 61 of the
remaining arities. At 153 inputs a 359-step winner must be a summed
literal product. At 241–244 inputs only payload 514 can beat the
triple witness, giving the two possibilities 512 and $2n+54$.

For payload $t$ use $C=\lfloor\sqrt t\rfloor+5$ and full intermediate
lane pairs. Repeat the color-difference test above with $C-9$ operations
east and $C-10$ west. If the first lane points west and needed gap
two, its normalized landing occupies column $C-1$ with hue five and
lightness zero. Enumerate fragments of read/pop, read/combine and
read/NOT/combine tokens, allowing either initial partial token.
At width 24 a multiply pair starting east always saves a row,
even with unrestricted NOTs (3,328,161 fragments including repeated
prefixes). An add pair starting west saves a row through one NOT
(372,736 fragments). At widths 25–27 a pair starting east saves a
row for either combine when it has no NOTs. These tests compare all
eighteen translations.

For each surviving payload put $k=t-2n-3$. Count disjoint full pairs
starting at lane two for westward pairs and lane three for eastward
pairs. Stop before the final lane and after at most $t-7$ operations
for products, or $2n-1$ for constants and majorities. Allow one lost
pair for the unpaired read. At width 24 allow a further
$\lfloor(k-1)/2\rfloor$ lost pairs for summed products, whose final
NOT is outside the pairs. At larger widths allow $k$ for direct and
$k-1$ for summed products. Constants and majority read prefixes have
no NOTs. Subtract the guaranteed savings from $2L+2$ before comparing
packed and flat areas. For example, at $(n,t)=(153,361)$ the direct
and majority ceilings are 1,008 and 1,056 codels against a flat 1,080.

**At 153 through 174 inputs the exact minimum is $2n+54$.**
Only payloads 361–385 and 387–399 survive the earlier flat-strip
comparison in this range. Use width 24. For summed products, keep the
actual sequence of gap choices across full intermediate lanes.

Normalize each row's starting color to zero and paint its payload and
turn. Enumerate the same fragments of read/pop, read/add and read/NOT/add
tokens as above. Record a directed edge between two row strings if a
gap of two is possible for some incoming phase. Include the extra
eastward landing codel only for the first phase, which is the only
phase used after a gap of two. Allowing that extra codel also on a
first-phase gap of one enlarges the edge set. There are 104 distinct
east-to-west edges and 91 west-to-east edges.

For each transition index $i$ and target row, keep the largest number
of two-row gaps with the last one at $i$. On each recorded edge allow
one plus the overall maximum through $i-3$ (zero before the first
transition). For a preceding two-row gap at $i-1$, require its target
to equal the new source and require the new gap to fail at spacing one
given the known first phase. For one at $i-2$, join its target to the
new source by a legal token continuation. Require that intervening
gap to succeed at spacing one, take the first admissible translation
in packer order, then check that the new gap fails at spacing one.
These three cases cover every possible preceding failure.

For $j=1,2,3$ successive full-row transitions the maxima are 1, 2, 2
starting east and 1, 2, 3 starting west. For $4\le j\le27$ the
respective maxima are $\lfloor(j+2)/2\rfloor$ and
$\lfloor(j+3)/2\rfloor$. To bound the strip, try every lane containing
the first retained read. Earlier read/pop gaps fit at spacing one.
Skip the seed lane and its successor, then apply the transition bound
to consecutive full intermediate lanes ending by operation $t-7$.
For majority reads use $2n-1$ instead. Allow spacing two for every
unpriced intermediate gap. Take the smaller of this height ceiling
and the preceding disjoint-pair ceiling for each family; the direct
product already has the unrestricted multiply-pair bound. Comparing
all surviving payloads gives packed area strictly below $3(t-1)$ at
every arity in the range. At $(153,361)$ the summed-product ceiling
is 1,032 codels against a flat 1,080. The triple witness attains the
step bound on row zero at all 22 arities.

**Minimum workspace is 34 bits at 143–148 inputs and 35 bits at
149–159.** For two consecutive full intermediate lanes of a majority
read prefix, repeat the color-difference test at widths 24 through 27.
Enumerate alternating reads and either pops or adds, in both alignments
and travel directions. Try every incoming phase, including the second
landing codel for an eastward lane at the first phase as above. No pair
forbids all eighteen translations at any of the four widths. Hence every
such transition fits at spacing one, including after a successful turn.

For each majority payload $t=2n+6+2\lfloor m/2\rfloor+f$ use
$C=\lfloor\sqrt t\rfloor+5$. Payloads below 361 already pack.
Count adjacent full intermediate lanes whose second lane ends by
operation $2n-1$. Subtract all but two of these transitions from the
height ceiling $2L+2$: only the two comparisons touching the unpaired
first retained read can be lost. The resulting packed area is strictly
below $3(t-1)$ throughout. For literal products check
$2n+3\le t\le2n+\lfloor(n+1)/2\rfloor+4$ with the preceding
width-24 direct-pair and summed consecutive-turn bounds at 361–399
and the three intermediate-lane ceilings elsewhere. Every flat strip
loses. Constants have an ordinary read/pop prefix and the lookup
workspace floors above still apply.

Minimizing the packed position bound $B(t,C)$ through $4n+10$ gives
nine at 143–148 and ten at 149–159. Adding $8+b(2n-1)+b(n)$ gives
the stated minima. At 143 the table `0111` on the final two inputs
attains 34 bits; the last-input projection attains the minimum at
every remaining arity here, all on row zero.

The majority read-prefix test also excludes every faster flat majority
at 175–251 inputs. Over the surviving payload list with
$2n+8\le t\le2n+55$, the least flat-minus-packed area margin is 249
codels, at $(175,396)$. Thus only literal products can beat the
$2n+54$ triple witness there; the read/pop constant layouts also pack
by the same prefix count at their eligible payloads.
