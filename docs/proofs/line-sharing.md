# Complete ordered residual sharing in Line

Let a truth table have length $T=2^n$, with inputs indexed most significant
first. This proof concerns the canonical sharing requirement for default
generation. The emitted size is the raster rectangle in pixels; all figures
below use a 20-pixel instruction unit and scale one unless stated otherwise.
It does not assert that a layered drawing minimizes area among all possible
encodings.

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

Default generation compares the streaming fold with a projected-inline
fallback from six inputs; through five it retains the loaded tree and
projection fallback. It has no node-count or sharing cutoff. No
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
not a lower bound on other physical embeddings.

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

$$M\le\sum_{k=0}^{n}\min(2^{n-k},2^{2^k})=O(T/n).$$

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
ignored. Each reader stem contains at most $k+1$ reads and one move;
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

A projected-inline fork consumes the physical inputs since the preceding
kept input, overwriting its next kept cell until that essential bit arrives.
The next fork advances one cell. At the leaf, trailing ignored inputs are
read into one spare cell, then the pointer returns to the saved kept bit.
Correction and output follow all reads. Induction on kept inputs proves
input order, full consumption and the table's answer. With $m>0$ kept bits,
there are $n$ reads, $m-1$ moves, $m$ tests, at most one correction, output
and halt: $n+2m+2$ commands, plus two moves if a tail is drained. A nonempty
tail implies $m\le n-1$, so either case costs at most $3n+2$. Constants keep
the existing read-first $n+4$ chain. The small construction is unchanged.
These command improvements concern
default generation. The legacy balanced feasibility layouts retain their
$5n$ bound; balance may additionally retain a better default raster. At
eight inputs, OR still balances to $900\times1880$ rather than accepting
the narrower but taller $260\times5200$ streaming default.

The spare is cell $m$ only when a tail exists, hence below $n$; all values
remain bits. A binary tree uses at most $2^{m+1}-1\le2T$ extracted frames.
Its longest reader/drain frame has at most $n+3\le3n-2$ operations for
$n\ge6$. Thus the previous frame-index, opcode-index, tape and input-cursor
workspace bounds below still apply. The stated numerical workspace envelope
is retained as an upper bound; its old n=5 exact witness is unchanged.

A streaming state overwrites original cell zero with its next input. Its
fork tests that bit; an equal-half state continues without testing.
Constants drain all remaining inputs. The terminal moves once to initially
zero cell one, optionally adds one, and outputs. Induction on the residual
table therefore gives the intended answer after exactly $n$ reads. Both
cells lie within the original tape for $n\ge2$, and every stored value
remains a bit. There are at most $n$ tests and $n-1$ join transitions; three
terminal operations and the halt give at most $3n+4\le5n$ commands.

Let $K$ count actual conditional forks in a complete fold. At the last
selector level, only identity and complement are nonconstant, and the
earlier levels contain at most $2^d$ forks at depth $d$. Therefore
$K\le\sum_{d=0}^{n-2}2^d+2=2^{n-1}+1=T/2+1$. A drawn binary fork tree has at
most $2K+1$ real frames, and the complete DAG has at most $K-1$ additional
join resumes: including the two terminal values, $E-(S-1)=K-1$. Inline
constants can only remove joins. Thus the frame count is at most $3K\le2T$
for $n\ge3$. The frame index uses at most $n+1$ bits. The opcode position,
including the end-of-frame position, is at most $3n-2$. A streaming suffix
below its first fork has at most $n-1$ reads and three output operations,
within $3n-2$. The pointer and input
cursor need at most $\operatorname{bl}(n-1)$ and $\operatorname{bl}(2n-1)$
bits. At most the original $n$ bit-valued tape cells are written. Their
indexed representation gives the unchanged bound

$$n+1+\operatorname{bl}(3n-2)+\operatorname{bl}(n-1)
+\operatorname{bl}(2n-1)
+\sum_{c<n}(\max(1,\operatorname{bl}(c))+1).$$

The two-input initial band is checked exhaustively. These are bounds on
native extracted frames and written snapshots, not retained generator
metadata.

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

## Worst-case default area

At six through nine inputs the maxima are 5,896,000, 12,756,800,
23,976,000 and 50,190,400 pixels. The projection and fold bounds are in
`tests/formulas.py`. The nine-input joint routing check is in
`tests/test_nine_routing.py`. In each case a default raster attains the bound.

**Inline upper bound.** Use layout units and write
$B(h,w)=(10-h,h+6,2-w,w-2)$ for the top, bottom, left and right extents.
At ten inputs the four pairs $(288,136),(136,480),(240,184),(224,272)$
cover every nonempty projection. The finite check in
`tests/test_inline_maximum.py` verifies that *one* box contains every
leaf choice for a given projection. The two arms of any additional fork
therefore share a valid envelope.

Prepending a kept bit sends $(h,w)$ to $(w,2h)$. The move before each arm
adds five forward units, the fork rotates its arms in opposite directions
with a two-unit gap, and the new input adds six forward units. Substitution
in `_fork` gives $B(w,2h)$ whenever $h,w\ge 16$.
An ignored prefix read shifts the box forward by six, so a following
pair $(x,y)$ covers it if $x\ge h+6$ and $y\ge w$. The four pairs satisfy
this condition on both parity transitions. Two kept transitions double
all coordinates of the pairs, preserving the inequalities thereafter.
If no suffix input is kept, the constant reader and the single fork with
a trailing drain both fit within unsigned extents $6n+16$. The smallest
normalized coordinate is already 136 at ten and eleven inputs and doubles
every two inputs, which covers these cases including the box offsets.

The area of $B(h,w)$ with borders is $(2h-2)(2w-2)$. The second pair has
the greatest $hw$ and the greatest $(h-1)(w-1)$ at both base parities.
These comparisons persist under common scaling by $d\ge1$ since
$(dh-1)(dw-1)=d(d-1)hw+d(h-1)(w-1)+1-d$.
Multiplying by the squared 20-pixel pitch gives the ceiling for $n\ge10$:

$$400(960\cdot2^{\lfloor(n-10)/2\rfloor}-2)
     (272\cdot2^{\lfloor(n-9)/2\rfloor}-2).$$

**Attainment.** At ten through thirteen inputs the consecutive binary
words in `resource_tables`, with each bit doubled, attain that ceiling.
From fourteen inputs choose the least power of two $L\ge16$ for which
$k=n-1-\log_2 L\le3L/4$. Encode each of the $K=2^k$ successive indices
in $L/4$ octal digits, replacing each digit by its four-bit word in
`_PIXEL_DIGITS`. Double each output bit to ignore the final physical input.
Distinct words make every index bit essential. Word one has exactly one
set bit, so every within-word address bit is essential too.
All eight digit encodings have the same two-fork box. Seven further kept
prefixes take it to $B(136,480)$, as checked in
`tests/test_inline_maximum.py`. Each additional level applies the kept
transition, so the inline drawing attains the ceiling.

The first $k$ shared levels form an unshared binary tree because the
$K$ words are distinct. With $p$ parents, child columns are $8j$ and
their source rails are $8\lfloor j/2\rfloor\pm2$. The $p+1$ padded spans
for $j=p-1,\ldots,2p-1$ all contain $8(p-1)+1$. Thus the fold has width
at least $8(K-1)+2$ and height at least $24k+2(K-1)$, from the fork-row
separations alone. Their product exceeds $16K^2$ for $k\ge1$.

For $14\le n\le17$, $L=16$ and $L^2\le2^{n-6}$. Thereafter minimality
of $L$ gives $3L/8<k+1\le n$. At $n=18$, $(8n/3)^2\le2^{n-6}$, and
the right side doubles faster than the square grows. Hence
$16K^2\ge256\cdot2^n$ for every $n\ge14$. The inline area is strictly
below $255\cdot2^n$ layout units squared by the formula above, so the
shared drawing cannot displace the attaining inline witness.

## Best-case bounds

The minimum is $n+3$ commands for every $n\ge1$. The zero table reads
all $n$ inputs into one cell, moves to the unused zero cell, outputs it
and halts. Through five inputs the projected chain wins or ties the
loaded constant on this command count (direct enumeration of the five
zero tables). From six inputs it is the inline construction. A constant
has one residual per level and no join, so the streaming fold drops out.

Every path executes $n$ reads, an output and a terminal transition.
A constant also moves to the fresh answer cell. A nonconstant tree,
including a projected tree, reaches a test before it can take either
answer path. Skipping identical halves at the root preserves a
nonconstant residual until that first test. A streaming fold likewise
executes a test or a pointer move after its first reader. Each supplies
the extra command.

| Inputs | Minimum pixels at scale one | Minimum written bits |
| ---: | ---: | ---: |
| 1 | 9,447 | 3 |
| 2 | 12,267 | 5 |
| 3 | 15,087 | 6 |

For each arity above, generate all $2^{2^n}$ default rasters, measure the
rendered width times height, and run every row with newline-separated
digits. Sample the native workspace components through halt. The zero
table attains minimum area; projecting the final input on the all-zero
row attains minimum workspace. The exact workspace minimum at every arity is
$$1+b(n)+b(2n-1)$$
bits, where $b$ is bit length.

The input cursor reaches $2n-1$ on newline-separated bits. Let $B,I$
be the peak widths of the frame number and instruction offset. Both
components are written: the frame reaches halt and the offset advances
on a read. Each generated path is acyclic. An inline path descends
the tree; in a streaming fold each arm advances to the next input
level, including when it joins another stem. Thus the $n$ reads and
the output occupy distinct pairs of nonnegative frame and offset
indices. At most $2^{B+I}$ such pairs fit, so $B+I\ge b(n)$.
Any pointer move supplies the additional bit in the formula.

On a path without a pointer move, all $n$ reads occur in the initial
frame. Indeed the full loader separates its cells with moves; a
projected loader moves after every retained input except the last
physical input. An inline tree moves before every subsequent test
and uses a spare cell for trailing reads. A constant and every
streaming terminal move to a fresh output cell. The only remaining
case from four inputs onward is a single test of the final input.
The offset reaches $n$ before that test, and the frame number costs
at least one bit independently.

Project the final input on the all-zero row. Its initial frame has
$n$ reads followed by the test, whose zero branch is frame 1 with
just an output. The pointer stays at zero and the sparse tape stays
empty. From six inputs this is the inline construction; its residuals
have a single successor until the final fork, whose two terminals
differ, so no shared join is eligible. At four and five inputs the
default raster yields the same path, with measured minima of seven
and eight bits. The table above covers the first three arities.

The minimum raster area in pixels at the default 20-pixel unit and
scale one is
$$
\begin{cases}
47(60n+141),&1\le n\le5,\\
20^2\cdot4(6n+13),&n\ge6.
\end{cases}
$$
Constant zero attains both prices with $n$ reads, a move and an output.
The small renderer gives each read and the output 60 pixels of forward
advance and the move 40. Its final stem adds 20, the arrow allowance
14 and the margins and inclusive endpoint seven. The read's sideways
excursion spans 40 pixels, giving width 47. Every straight constant
candidate contains these commands. Every nonconstant small tree forks,
so its two arms span at least 60 pixels before margins. Along a path
all child stems still face south. The reads, output, final stem and
margins alone give height at least $60n+101$. Thus a fork costs at
least $67(60n+101)>47(60n+141)$.

For the large renderer, measure sides $W,H$ in instruction units,
including the two units of margin. The straight zero program spans
two units sideways, advances six per read, five for the move and six
for output. Constant one also includes an increment. In any nonconstant
inline tree, choose the east arm when heading south and the south arm
when heading east. Each read and the output increase the sum of the
two coordinates by six. Pointer moves add five, and even a correction
diagonal that moves sideways against the chosen axis still makes a
positive net contribution. The first fork adds a stem of two and an
arm of at least one. Including both side margins gives
$W+H\ge6n+6+3+4=6n+13$. The initial southbound read ensures $H\ge8$.
At the first fork both arms advance at least five along opposite
horizontal headings in their first opcode, so $W\ge8$ as well.
Now $(W-4)(H-4)\ge16$ gives $WH\ge4(W+H)$, the required floor.

Finally, a nonconstant streaming fold has two terminal stems at least
eight units apart, hence width at least ten. The next level's base
is four units below the preceding fork and its fork is at least twenty
below that base. Comparing the first and final stem starts gives height
at least $24n$ units. Thus every fold costs at least $240n$ square
units before pixel conversion, exceeding both claimed minima in their
respective ranges. Constants have no join. At five and six inputs the
native zero rasters measure $47\times441$ and $80\times980$ pixels.
