# Circuit Diagram residual sharing

Let a truth table have length $T=2^n$, indexed most significant input first.
The default generator minimizes rectangle cells. Emitted ASCII characters,
including spaces and newlines, break ties with a complete fold. This proof concerns
unconstrained default generation; an explicit width retains the existing
complete shared fold and banding rules.

## Construction and admission

The generator projects ignored inputs and builds complete reduced residual
DAGs in two fixed models: natural order, and the complement table with the
root gate negated. Each node is keyed by its selector level and
its two child identities. Equal children eliminate the selector; identical
keys reuse a node. Thus every repeated residual in each ordered fold shares
one signal, including residuals outside the former node and class caps.
Projection preserves the function because an ignored input cannot change
its output. The physical input ports remain in their original read order.

Both interval models survive until final selection. A one-hot address matrix, primitive small fold and bounded cofactor bank
compete for the fallback.
The generator compares the fallback and both complete models by rectangle
area and emitted character count before rendering the winner.
A complete model wins a fallback tie; the first complete model in the fixed
order wins subsequent ties. There is no order search or node-count cutoff.

If the fallback wins, both complete drawings rank strictly behind it. This is a per-table instance of the average-larger
canonical exemption in [Contributing](../CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping).
It is not an assertion that every possible physical embedding is larger.

## Modeling work

At residual width $k$, there are at most $2^{n-k}$ occurrences and at most
$2^{2^k}$ distinct Boolean functions. The number $M$ of distinct residual
nodes therefore satisfies

$$
M\le\sum_{k=1}^n\min(2^{n-k},2^{2^k}).
$$

For $n\ge16$, split at $a=\lfloor\log_2n\rfloor-1$. The low-width sum is at
most $n2^{n/2}\le T/n$, since $n^2\le2^{n/2}$ in this range. The high-width
sum is at most $T/2^a\le4T/n$. Hence $M\le5T/n$. For $8\le n<16$,
$M<T$ and $\log_2(M+n)<16$, which supplies a uniform constant bound for
the finite initial band. Projection cannot increase this count: extending
the projected order with ignored inputs gives the same reduced graph.

Complete-fold residuals use a native mux where needed. Its fixed definition
is derived from NOT/AND/AND/OR gates; copied banks retain their primitive
three-gate muxes. Each residual still emits at most three outer gates.
In the unbanded builder,
gate rows increase, and a tap extends a bus from its last reached row.
Consequently each column's new vertical interval follows its previous
interval. A column is recycled only after the counted last read, and every
later gate lies below that read. Glyph-column insertions append; a gate row
contains a fixed number of horizontal intervals. These facts make interval
insertion append and bound overlap inspections by a constant. Index
bisection, glyph insertion searches and Fenwick column allocation take
logarithmic time. The complete model costs
$O((M+n)\log(M+n))=O(T)$ expected RAM work and $O(M+n)$ records.
Essential-input detection, projection and the complement also cost
$O(T)$; only two models are built.

## Counting and rendering

The character oracle sweeps vertical-interval starts and exclusive ends.
A heap gives the largest active column, with counts retaining overlapping
same-column intervals until their last end. Empty exclusive intervals,
which bank copies can retain, contribute no cells. Horizontal endpoints,
junctions and glyphs supply the other row maxima. A row ending at column
$x$ contributes $x+1$ characters; an empty row contributes zero. Adding
height minus one counts exactly the newlines inserted by the renderer.
Complete folds also count the derived mux definition: 330 characters,
23 rows and width 31. Rectangle area includes those rows and takes the
maximum of body and definition widths.

A complete model has $O(M+n)$ intervals, points and rows. The sweep therefore
costs $O((M+n)\log(M+n))=O(T)$ without expanding vertical runs. Unbanded
columns have disjoint intervals, and horizontal runs per gate row are
bounded, so painting a selected complete model costs its emitted length.
The winner never exceeds the fallback's $O(T)$ characters. Rendering the
fallback first avoids applying a logarithmic interval sweep to its
potentially $O(T)$ records. No linear rectangle-area claim is needed for
the complete drawing.

## Execution and written workspace

The two-input residual pool needs at most fourteen binary gates: eight
one-gate functions and two three-gate muxes. Each remaining residual uses
at most three gates. Including at most $n$ shared complements gives
$G\le14+3(T/4-1)+n\le T+n$ for $n\ge6$. The scalar wiring values and
two-input latches use at most $3G+n+2$ written bits, which is below
$7T+2n-9$ for $n\ge8$. A reduced projection only decreases the gate count.
The longest gate path is at most $2n-1$; output and the quiet halt add two
commands, preserving the $2n+1$ contract. Replacing a primitive mux with one
native mux node cannot lengthen that path, including a complemented root.
Its internal definition runs within the node; the written-state ledger counts
outer latches, as before. Copied banks retain their primitive gates and existing
clock admission checks. Full parity uses a derived XOR ladder: execution is
$n+1$ and written scalar values require at most $3n$ bits. Constants and every
previous finite proof scope retain their existing bounds.

Balanced generation also compares an H-pool whose atoms use native muxes.
Each leaf rounds its largest atom dimension plus the existing $8k+48$
routing clearance up to eight cells. Admission reserves another 24 cells
below the primitive leaf ceiling, covering the 23-row shared definition.
The old area ceiling therefore still holds. Counting each native mux as
four primitive gates and requiring $G\le T+n$ preserves the workspace bound;
atomic evaluation only shortens the existing prefix/atom/return path.
The fixed seven/eight-input atoms and unchanged H recurrence keep emission
and construction linear. This candidate minimizes enclosing-square shape;
its emitted text can be larger than the default's.

## Exact default rectangle

At one, two and three inputs the exhaustive maxima are 6, 345 and 1,924
cells. From four inputs compare $r=\lceil n/2\rceil$ and
$r=\lceil n/2\rceil+1$. Put $R=2^r$ and $C=2^{n-r}$. The exact maximum
is the smaller of the two rectangles

$$
F_r(n)=(2n+4(R+C)+5)(9n+5C+9).
$$

The high input bits select a row and the low bits a column. Each decoder
starts with one true signal, delayed by one NOT until both literal polarities
are ready. At each level, AND with the two polarities gives exactly one true
child of the selected prefix. All gates at a level emit once together. A
cell ANDs a decoded row with a decoded column; when the decoder depths
differ, the earlier signal waits in its input latch. Thus all programmed
cells drive the result wire in one generation. Their XOR selects the table
entry. Program the less frequent bit, breaking ties in favor of ones. When
programming zeros, make exactly one cell a NAND to invert the shared XOR.
The output prints once.

With $m$ essential inputs the first $n$ rows hold the physical ports.
Each decoder stage owns nine columns. Its gate output is two columns
away from the next literal rail, which prevents diagonal joins. Leaves
stay four rows apart. The decoder shifts its parent one row above its
first child, separating the driver from the next gate's diagonal pins.

Row taps enter matrix cells from above and column taps from below. A
matrix column uses five columns of pitch. Its column rail sits one cell
inward, two columns from the preceding return dots. Row wires cross
vertical rails through independent channels. For the rightmost programmed
column $j$, the width is $9m+5j+14$ and the height is
$n+m+4(R_m+C_m)+5$. The output colon and bottom return attain both.
The two splits are priced before either is drawn. The second split
requires at least four essential inputs so both decoders retain an
address bit. For smaller projections the regular split fits within
both full-support rectangles. The dimensions increase with essential
arity at either split, and $R_m C_m=2^m$ keeps emission linear.

The former large H pool cannot beat this rectangle. From nine essential
inputs even its bottom-right leaf's AND gives dimension floors
$8n+8+D_m-15$ and $8n+8+D_m-L+9$, where the leaf side $L$ is 584 or 976.
At $m=9,10$ these exceed the respective matrix dimensions; adding two
essential inputs doubles the decoder sizes while $D_{m+2}=2D_m+16(m+2)+8$.
Each extra physical port adds eight to both H floors and one to matrix height.

There are $E=2(R_m+C_m)-4$ decoder ANDs and at most $T/2$ cell gates.
They use at most $2E+T+m+2$ latch bits including the NOTs and output.
A generation holds at most $\max(n+1,R_m+C_m)$ pulses, and the stop
flag takes one bit. At four and five inputs the shifted split has at
most eight and sixteen pulses, respectively: the shorter decoder
finishes before the larger one. Including latches and the stop flag
gives 63 and 120 bits. These bounds also cover the regular split and
smaller projections.

From six inputs, both full-support splits have $R+C\le T/2$ and
$R+C\ge n+1$. The largest such sum bounds every projection. Total
written bits are at most $T+5(R+C)+n-5$ using that sum, within the
existing workspace ceiling. Execution takes at most $r+4$ commands
including quiescence, at most $\lceil m/2\rceil+5$ for the shifted
split.

### Attainment

At four inputs use `0001000001000110`. At five through
sixteen, the public generator attains the rectangle on the fixed
`Random(seed).getrandbits(T)` table (MSB first), with seed 2 at five
and 1847 thereafter. At seventeen and eighteen the tagged table below
attains 3,726,894 and 7,488,611 cells in the public race. The large-arity
witness uses the same rectangle formula.

For all $n\ge19$, take the least power of two $w$ with $w+\log_2w\ge n$.
Let $B=T/(2w)$. In the left half concatenate the $w$-bit words $2j+1$
for $0\le j<B$; in the right half swap the words in each adjacent pair.
Exchange the last two bits of every word. The tags fit and are distinct;
the singleton first word depends on every suffix bit. The word identities
distinguish every prefix bit, and the table is non-affine. For either split $C/w$ is
even ($w<2n$ and $C\ge4n$), so the final column sees odd-indexed words in the
left half and even-indexed words in the right. Their final bits differ.
Either minority polarity therefore uses the full rectangle.

The bank admits at most $4d$ nonzero classes of $d=128$ or $256$ bits,
according to arity parity. If $w<d$, each atom contains an even number
of distinct words, and reversing each sibling pair distinguishes the
halves. All $T/d>4d$ classes are distinct and nonzero. For $w\ge d$ the
last atom alone takes $\min(B,2^{d-1})>4d$ distinct nonzero values:
swapping the final bits permutes their encodings.

Both complete folds retain the $B$ distinct words for the right half,
where each pair has a different child order. At most $2\log_2w+1$ words
are constants or literal rails. The $J=B-2\log_2w-1$ remaining word
outputs require at least $6(J-1)$ columns until their final reads and
$4J$ gate rows. At least $B-2$ distinct pair nodes cost six further rows
each; only two pairs can contain the constant word. Complementing the
table preserves the counts. Since $B\ge4096$ and $2\log_2w+2<B/6$,
these dimensions exceed $5B$ and $9B$. Thus either fold costs more than
$45B^2>91T$ (use $B>T/(4n)$). The regular matrix costs less than $91T$ since
$n\le C/16$, $R\le2C$, and its sides are below $13C$ and $7C$.
This rules out every smaller competitor.

## Executed evidence

The following measurements of earlier generators predate the address matrix.
The 17-input spread-pair witness contains 513 distinct seven-input classes.
Its three complete drawings, measured before the transposes were retired, emit 56,113,416, 34,953,320 and 30,802,168 characters;
the smallest occupies 24,101 by 1,463 cells and executes zero/one controls
in 33 commands. The public sparse bank emits 30,228,859 characters in
31,716,375 rectangle cells. Every class was checked at both of its one
positions and a zero control: 1,539 native rows, at most 24 commands.
The public program matches audit SHA-256
`7103420777d5ecd1439eac0fc3be24a42b3126021a0e4dfb2df912ca36a1763b`.

Tests compare the character oracle with painted layouts, including empty
rows, overlapping runs and empty bank intervals. Complete folds execute
every row at arities three through five, with projection and port-order
controls at larger arities. Both dense families pass native growth cohorts
8/10/12, 9/11/13 and 10/12/14. The deep diagnostic then reached thirteen,
supplying three rungs per parity after default H routing begins at eight.
It reads 4.480 against the 4.4 threshold (4.476 before the transposes were retired); the language is exempt by its linear area ceiling, not by passing it. The former cap
of ten mixed routing regimes and reported 4.758 before and after this change.
These finite diagnostics are not the linearity proof above.
