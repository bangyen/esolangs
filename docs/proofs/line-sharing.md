# Line lookup and ordered residual sharing

Let a truth table have length $T=2^n$, with inputs indexed most significant
first. This proof concerns the canonical sharing requirement for default
generation. The emitted size is the raster rectangle in pixels; all figures
below use a 20-pixel instruction unit and scale one unless stated otherwise.
It does not assert that a layered drawing minimizes area among all possible
encodings.

## The lookup

Let $m\ge2$ inputs be essential. The drawing is one path.

1. Cell 0 becomes 1 and the pointer moves to cell $-1$. Each address input
   is read into the current cell; a loop on it clears it and moves $w$ cells
   left, $w$ the input's weight. The pointer reaches cell $-1-a$ with every
   other cell but 0 blank, $a$ the number those inputs spell.
2. A mark is added there. A loop moves right while the cell is zero, so it
   stops at cell 0.
3. Trailing ignored inputs land in cell 0. The table runs left: entry $v_j$
   is added to cell $-1-j$.
4. From the left end, each cell takes tests with a decrement between. A zero
   moves right and starts again, so an unmarked cell is cleared and passed.

Through seven inputs every one is an address, the entry is the row's bit and
the mark is 2. A cell of 0 or 1 runs out within two tests; the marked one is
left with its bit after two decrements, and prints it.

From eight, $M=2^{m-1}$, the last input $x$ stays in the cell reached and the
mark is 4. Entries are 0 to 3, so four tests clear any other cell and the
marked one is left with $x+v_a+1$ after three. One more decrement leaves
$x+v_a$, and three tests print entry $x+v_a$ of $0,1,1,0,0$. Its four
neighbouring pairs are distinct, so $v_j$ names the two answers of address
$j$. The cell behind, blank or scanned to zero, supplies the last 0.

From nine the first four address inputs are read one cell further left, each
loop adding its weight of 8 to 1 to cell $-1$. With $W=M/16$, a loop on the
count $c$ subtracts 1, an inner loop carries what is left $W$ cells on, and
the pointer follows. It ends $c$ strides left on a zero, as the fifteen
strides of four plain loops would.

An ignored input read before an essential one is overwritten by it. So every
row reads each input once, in order, and prints its entry. Every loop jumps
back to a straight leg already walked, at least the extractor's probe from
both its corners, which the interpreter reads as a jump into that leg.

Strokes keep three columns apart and facing corners four. The extractor's
band is three pixels wide: a line three from a corner can carry the corner's
own ink on, and reads as one more branch. Units under 20 keep four
throughout; 23,604 drawings at units 8, 10 and 20 were then all read back.

A table symmetric in its essential inputs also draws a tally: every weight
is 1, so the pointer reaches cell $-1-c$, $c$ the number of set essential
inputs, and the strand holds the $m+1$ outputs by that count, a cell each with
the mark 2, whatever $m$ is. Steps 1 to 4 are otherwise unchanged.

## Complete folds and selection

The streaming construction reads in original input order. At depth $d$, a
state is the residual table after its first $d$ input bits, together with
that depth. Canonical child-pair identities intern equal residuals at each
depth. The traversal visits each state once, records every distinct incoming
edge, and assigns its first edge the destination stem. Every later incoming
edge joins that same stem. Equal halves have one outgoing edge and no test.
Terminal values have one shared output stem per value; the independent
`_walk_states` oracle checks those terminal identities as well as readers.

Induction on depth proves completeness. The root represents the whole table.
Splitting any visited residual reaches exactly its two halves, or their
common half once. Interning identifies every equal half at the next depth;
no other residual is identified with it. Thus every reachable residual has
one state, irrespective of how many prefixes reach it. A state at another
depth has a different remaining-read obligation. Mandatory reads on a
constant or test-free descent do not duplicate its eventual selector or
output stem: those are still interned at their own depth.

In the streaming construction, let $E$ be the
number of distinct edges and $S$ the number of reachable states. Every
non-root state has an incoming edge, so $E-(S-1)$ is precisely the sum of
incoming multiplicities beyond the first. The no-joins exit therefore means
there is no remaining merge to draw, not that a residual-count cap was hit.

Default generation first compares the streaming fold with a projected-inline
fallback at every arity; through five the loaded tree and projection
fallback race it too. It has no node-count or sharing cutoff. No
input-order search is performed. A joint ablation of the earlier
seven-geometry race (forward, destination, streaming, centered, median,
packed, projected) kept the streaming fold: on symmetric tables it alone
loses at most 2.5 percent against the race (n=5 to 10), and on random
tables at most 9.3 percent (n=6, 7; none at n=8). The projected variant
was removed in 2026-10: priced as a separate mechanism it reached only
8.00/8.96 percent on tiled tables at n=14, under the 10 percent bar.

Each geometry computes its exact bounding rectangle from stroke endpoints
before allocating pixels. Cardinal and 45-degree segments attain their
coordinate extrema at endpoints. The one-unit margins contain the entry
arrowhead, so the measured dimensions equal the rendered canvas dimensions.
A complete fold wins a fallback area tie; the first complete fold retains
subsequent ties. Before a complete fold is selected, the caller passes the
current area plus one to the strict private admission test. After selection,
later candidates receive the current area without that allowance. A fallback
winner is therefore strictly smaller than every eligible complete drawing.
This is a per-table instance of the average-larger canonical exemption in
[Contributing](../CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping),
not a lower bound on other physical embeddings. The lookup then replaces the
smaller tree or fold only where strictly smaller, by the same exemption.

## Routing and extraction

All routes move forward in the vertical coordinate. Stem columns are
multiples of eight, and outgoing rails are congruent to two or six modulo
eight. Consequently foreign descending rails cannot coincide with stems or with the
opcode envelopes. Summing the signed sideways legs of `i` and `o` gives
excursions between minus one and plus one unit, despite their two-unit
internal connector or diagonal.

Horizontal spans are padded by one unit at both ends before interval
coloring. Spans sharing a row are separated by at least three units.
Ordinary horizontal/vertical intersections are crossings; a join ends with a
one-unit diagonal onto its destination's vertical stem. Arrival and join
rails occupy even-offset rows at two-unit pitch. A join lands on the
following odd-offset row, which contains no horizontal rail. Its own arrival
is at least four units above it, so it reaches the interior of the already
drawn destination stem rather than its entry corner.

The last join landing is at least three units above the next reader's ink;
previous-layer rails end before the next layer's outgoing rails begin.
Opcode excursions and the residue-separated rails retain at least one unit
of clearance. The extractor probes three quarters of the explicit
instruction unit, so this clearance exceeds the probe even at the supported
eight-pixel minimum. Scaling changes pixels, not this integer geometry.
Custom instruction units must also be supplied to native extraction.

The rejected one-unit rail-pitch prototype illustrates why the landing row
is part of the construction. At table `0xFAC748EF`, input `01010`, its graph
returns zero but its native PNG returns one. A typed-grid diagnostic finds
four landings touching foreign horizontal rails, versus none in the shipped
layout. The regression executes all 32 rows of the shipped streaming layout
at the eight-pixel unit, and at scale two with the explicit decoder unit.

## Modeling and emitted area

For residual width $k$, there are at most $2^{n-k}$ occurrences and at most
$2^{2^k}$ distinct tables. Hence the number $M$ of layered states satisfies

$$
M\le\sum_{k=0}^{n}\min(2^{n-k},2^{2^k})=O(T/n).
$$

For $n\ge16$, split at $a=\lfloor\log_2n\rfloor-1$. The low-width part is at
most $n2^{n/2}\le T/n$; the high-width part is at most $T/2^a\le4T/n$. The
finite smaller arities change only the constant. There are at most two edges
per state and a fixed number of stroke segments per edge. Column ranges in a
layer are bounded by its state count and its predecessor's. Thus left-edge
interval coloring, including its column sweep, takes $O(M)$ work summed over
the layers. Validation,
dependency detection, projection and the fixed reversal also take $O(T)$ RAM
work.

Rejected candidates retain only $O(M+n)$ nodes and segments. They never
expand a rectangle or a long segment into grid cells. A selected drawing is
no larger than the tree fallback. For the projected-inline tree, let $m$
inputs be essential and $k=n-m$
ignored. Each reader stem contains at most $k+1$ reads;
leaf drains add at most $k$ reads and two moves. Alternating perpendicular
forks bound both sides by $O((k+1)2^{m/2})$. Thus the rectangle has area
$O((k+1)^2 2^m)=O(T)$, since $(k+1)^2/2^k\le9/4$.
The same inequality bounds construction work: at most $O(k+1)$ operations
per node over $O(2^m)$ nodes. Canonical projection and residual identities
cost $O(T)$; no new order or routing search is introduced.
Selected segments overlap only at bounded-degree crossings and joins, so
painting, row conversion and PNG output cost their $O(T)$ emitted area. No
linear-area claim is made for an unselected complete bus.

## Execution and written workspace

Through seven inputs a cell holding $v$ is written in $v+1$ commands and
passed in $v+1$ tests, $v$ decrements, a move and a jump: $2v+3$. All ones
make $7$ a cell, and the address moves, at most one a cell, the eighth: the
worst is $8T+2n+5$, at row 1 of the table 0 only at row 0.

From eight an entry is written in at most two commands. Scanning past one
takes $v+1$ tests, $v$ decrements, a move and $v+1$ jumps: $3v+3$. With
$v=3$ everywhere that is 14 commands a cell, $7T$ in all: $7T+2n+9$ at
eight, at row 0 of the table 1 only there. From nine a count of $c$
hops carries $c(c-1)/2$ units, each $2W+5$ commands, and moves $cW$, but
clears $cW$ cells from the scan. At $c=15$ that nets $45T/16$, and rows
480 and 481 attain $157T/16+2n+515$ at nine inputs, for the same table.

At its peak the lookup holds the whole table. Through seven inputs cell $-c$
for $1\le c\le T$ takes $\operatorname{bl}(c)$ address bits, a sign and a
value bit: $T(n+1)+3n+17$ with the marked cell, the registers and the input
cursor. From eight, cell $-c$ for $1\le c\le M$ takes two value bits, and
the marked cell two more. Cell 0 and the pointer's sign take four. The
instruction and pointer add
$\operatorname{bl}(3n-2)$, $n+1$ and $n$ bits, and the input cursor
$\operatorname{bl}(2n-1)$. The sum is
$T(n+1)/2+3n+8+\operatorname{bl}(2n-1)+\operatorname{bl}(3n-2)$.

A projected-inline tree reads all inputs since the preceding kept one into
one cell, and its fork consumes it. With trailing ignored inputs it drains
them through cell one before the answer. It takes at most $2n+4$ commands.
A streaming state overwrites cell zero with its next input, and its terminal
writes cell one: at most $3n+4$ commands. Loaded trees take at most $5n$.
All three store a bit in at most $n$ cells, so from five inputs neither their
commands nor their bits reach the lookup's.

## Worst rectangle

The race includes the lookup at its least height, 122 rows with the margins
through seven inputs and 300 from eight, so its width there bounds every
table. Each drawn part starts at most one straight, 16 pixels, right of all
earlier ink, so the width is at most the sum of the parts' own widths and
gaps.

- Through seven inputs a full strand holds one cell of 1, 56 pixels wide, or
  a 1 and at least one 0: at most $56T$. The address moves take a strand of
  at most 45 pixels for each three cells: $15T$.
- From eight a full table strand holds $c$ cells of entry sum $V$ with
  $9\le c+V\le12$ units, since one more entry might need four. It is $20V+20$
  wide. At three cells and $V=9$ this is the dearest, 72 pixels a cell:
  $36T$. The strides and low moves draw $T/8$ cells, eleven to a strand of 36
  pixels: below $T$. At eight inputs they draw $T/2$, below $2T$, and the
  counter's loops are absent.
- Each input adds a reading strand, a stem and at most two part-filled
  strands, below 90. An ignored input adds less, and halves the table.
- The mark, the scan, the two margins, the last part-filled strand and the
  counter's loops are fixed, below 300 and 800.

This gives $122(71T+90n+300)$ and $300(37T+90n+800)$ pixels. Random tables
take 45% of it at six inputs, 23% at eight and 14% at twelve, about 1,500
pixels a row, because strands lean alike and nest. The trees took 16,300.

## Executed evidence

The following measurements predate projected-inline fallback admission; their
old fallback pixel counts are historical. The inline ablation records the
new fixed cohort and its deliberate raster-area cost.

The fixed cohort contains 200 eight-input tables from `Random(19)`, using
successive `choice("01")` calls. For each table, both complete geometries
are compared and the smaller is taken; the 200 public PNGs are executed
natively on all 256 rows (51,200 rows, no mismatch). The complete
drawings total 7,929,032,800 pixels; the public fallbacks total
3,809,364,000. Every complete drawing is larger than its corresponding
fallback, and the aggregate excess is 108.145843 percent.

This is not a zero-result probe. Parity at eight inputs shares in 1,534,400
pixels versus the 15,404,800-pixel tree and executes all 256 rows. Majority
at eight inputs shares in 3,952,000 pixels, also with all 256 rows checked.
The independent substring oracle checks all sixteen two-input and all 256
three-input tables, plus eight seeded tables at each arity four through
eight, against the streaming fold. It verifies shared terminal identities
as well as nonterminal states and no-joins refusals. Existing native suites
separately execute every admitted three-input stream and seeded four- through
six-input controls.

Before and after the tie-policy change, all 256 public three-input PNGs
execute all eight rows: 4,096 native rows. Outputs, maximum commands and
aggregate area are unchanged at 55,985,652 pixels, with no table growing.

The deep growth diagnostic retains its 4.4 threshold and uses the registry's
default twelve-input ceiling. Its dense difference ratio is 4.015292 in
37.8 seconds. The former six-input ceiling mixed the small-tree layout
through five with the later tree layout and reported 11.393166 both before
and after the tie-policy change. The restored cohort has three final rungs
per arity parity above that transition; this finite statistic supports, but
does not replace, the construction bounds. The growth witnesses are also
executed from PNG with zero/one and spaced-row controls. The twelve-input
dense PNG occupies 311,827,200 pixels and passes 34 native rows in at most
60 commands; its native extraction and compilation take 21.3 seconds after
rendering. Pillow's default pixel guard rejects that locally generated
fixture, so the verification decoder uses an explicit allowance bounded by
its measured dimensions. The Line coverage and opcode checks are unchanged.

The historical 40.3 percent estimate counted duplicate nonconstant subtables
on 200 five-input tables and priced each with a raw parity-tree area slope.
It charged no routing cost. Reproduction checks 12,800 native rows across
raw and current public PNGs and yields 40.301185 percent from that formula.
It is an upper-bound cost model, not a measured attainable area reduction.
It does not invalidate the exact-area comparison of complete drawings.
