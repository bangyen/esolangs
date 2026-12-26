# Line's lookup, tree and walk

Let a truth table have length $T=2^n$, with inputs indexed most significant
first. The emitted size is the raster rectangle in pixels, at a 20-pixel unit
and scale one unless stated otherwise. Three constructions race by area: a
decision tree, a lookup and a state machine.

## The lookup

Let $m\ge2$ inputs be essential, each with a weight $w$, and let every sum of
the weights of the inputs that are 1 decide the answer. Place values do so for
every table. Let $L$ be the least sum. The drawing is one path.

1. Cell 0 becomes 1 and the pointer moves to cell $-1+L$. Each essential input
   is read into the current cell; a loop on it clears it and moves $w$ cells
   left, or $-w$ right. The pointer reaches cell $-1-a$, $a\ge0$ the sum less
   $L$, with every other cell but 0 blank.
2. 2 is added there. A loop moves right while the cell is zero, so it stops at
   cell 0.
3. Trailing ignored inputs land in cell 0. The table runs left: the answer
   $v_j$ of sum $L+j$ is added to cell $-1-j$.
4. From the left end, each cell takes two tests with a decrement between. A
   zero moves right and starts again, so a cell of 0 or 1 is cleared and passed.
   The marked one is left with its answer after two decrements, and prints it.

From six essential inputs under place values a second drawing holds two rows a
cell. With $M=2^{m-1}$, the last input $x$ stays in the cell reached and the mark
is 4. Entries are 0 to 3, so four tests clear any other cell and the marked one
is left with $x+v_a+1$ after three decrements. One more leaves $x+v_a$, and three
tests print entry $x+v_a$ of $0,1,1,0,0$. Its four neighbouring pairs are
distinct, so $v_j$ names the two answers of address $j$. The cell behind, blank or
scanned to zero, supplies the last 0.

Every lookup is drawn a second time with a run of its inputs counted by doubling,
and the race keeps the smaller. In the run each weight is $r_j\ge2$ times the next
and the last is $W$, and the count $c=\sum_j x_j w_j/W$ is at most 31. The run's
first input is read into the cell under the pointer; each later one is read into
the cell left of the count, and a loop subtracts 1 from the count and adds $r_j$
there until it is 0, so that cell holds $r_jc+x_j$ and the count has moved one cell
left. After the run a loop on the count subtracts 1, an inner loop carries what is
left $W$ cells on, and the pointer follows. It ends $c$ strides left of where the
count ended, on a zero, as the plain loops would have moved it, and $k-1$ cells
further left for the run's $k$ inputs; $k-1$ blank cells before the table give
those back. Every cell the count used is left at zero, so the way back to cell 0
is clear.

An ignored input read before an essential one is overwritten by it. So every
row reads each input once, in order, and prints its entry. Every loop jumps
back to a straight leg already walked, at least the extractor's probe from
both its corners, which the interpreter reads as a jump into that leg.

Strokes keep three columns apart and facing corners four. The extractor's
band is three pixels wide: a line three from a corner can carry the corner's
own ink on, and reads as one more branch. Units under 20 keep four throughout;
23,604 drawings at units 8, 10 and 20 were then all read back.

## The tree

A node reads every input since the last essential one into one cell, and its
fork consumes it. Inputs after the last essential one are read into a spare
cell on the last tests' stems. A leaf turns the last bit into the answer and
prints it. Every leaf is reached by the row its path spells, with every input
read once.

Each subtree is laid out in its own box. A child is turned, never mirrored,
and its arm is as long as its box needs to clear the stem and the other side
of the fork, so no two parts meet.

## Equal subtables

The tree draws an equal subtable again. Joining them needs a drawing in layers
with a rail an edge. It was 1,534,400 pixels for eight-input parity, against
122,174 for the lookup by sums, and beside the lookup it was larger on each of
the 12 benchmark tables at 8, 10 and 12 inputs, so it was removed on
2026-12-24. The lookup has no subtable to join, and the walk joins every state
it can.

## Linear area

The lookup is at most 374 rows high with its margins: 134 at the least, and up
to 12 units more, or 314 with two rows a cell. Each of these heights leaves two
fifths of a unit over in a full strand, so the sideways legs of a strand drawn down
and of the next, drawn up, lie on different rows and the two can stand closer.
A run of one cell may go on in the next strand.

A strand of the table may also be one or two kinks short, or start two fifths of a
unit late: its lean and the rows of its legs decide how near the next stands. The
cuts are chosen in one pass over the table's kinks that keeps the three narrowest
ways to each, so choosing takes $O(T)$ steps. Only the drawing depends on them, not
the program: every strand is placed by the same rule as before. Every drawn part starts at most one straight, 16 pixels, right
of all earlier ink, so the width is at most the sum of the parts' own widths and
gaps. A cell leans at most 60 pixels and a full strand holds at least one, so the
table's strands take $O(T)$ columns. The moves of a weight take a strand for
every few cells, and no sum has more cells than the $T$ of place values, whose
weights add to $T-1$. A run is counted only where its hop, the hop's way back and
the pointer's $3W$ moves are fewer than the run's weights, and each of its inputs
takes a loop of five commands.
Each input adds a reading strand, a stem and at most two
part-filled strands. So the area is $O(T)$, and the race keeps the least.

The bound on the height is what keeps this linear. At $\sqrt T/5$ units without
it, tables whose strands are all ones and all zeros in turn take up to 2,199, 2,630,
2,740 and 3,491 pixels a row at 11, 13, 14 and 15 inputs, since strands that
lean differently do not nest. With it that is 2,199, 2,324, 2,298 and 2,283.

## Execution and written workspace

A cell holding $v$ is written in $v+1$ commands and passed in $v+1$ tests, $v$
decrements, a move and a jump: $2v+3$. All ones make 7 a cell, and the address
moves, at most one a cell, the eighth: at most $8T+O(n)$ commands.

With two rows a cell an entry is written in at most two commands and passed in
$v+1$ tests, $v$ decrements, a move and $v+1$ jumps: $3v+3$. With $v=3$
everywhere that is 14 a cell, $7T$ in all. A doubling loop runs $c\le31$
times, each at most $r_j+5\le36$ commands. A count of $c$ hops carries
$c(c-1)/2$ units, each $2W+5$ commands. As $c\le31$ that is at most $465(2W+5)$,
$O(T)$; counting half the inputs, however many, would take $T^{3/2}$.

At its peak the lookup holds the whole table. Cell $-c$ for $1\le c\le T$ takes
$\operatorname{bl}(c)$ address bits, a sign and a value bit, or half as many cells
two, so the workspace is $O(T\log T)$ bits. The tree takes at most $2n+4$ commands and two cells, and
the walk $O(n)$ of each.
