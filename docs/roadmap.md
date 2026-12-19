# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Fifty-five ledger cells claim an upper bound, not the attained worst case:
scaling for 1 + i (from n=7), 6-5 (from n=8), Bifunge (from n=9), Caballo, Collatz Multiverse (from n=13), Dragon eater 67 loves eating children,
LaserFuck (from n=7), Minsky Swap (from n=8), REFRACTRAN (from n=5), SendStuff (from n=8) and Shakespeare (from n=12).
Execution for /// and Minsky Swap (n=5), 2D-Reverse (n=3, 5), Algebraic Programming Language (from n=2), Back (from n=3), Backstroke (from n=7), Boolfuck (n=5, from n=8), Circlefuck (from n=5), Collatz Multiverse, Dimensional (from n=9), Dragon eater 67 loves eating children (from n=5), LaserFuck (from n=3), Markont (from n=4), Monotonic Boolfuck (from n=5), Piet (from n=8), Quassaunt (from n=6), StackFlow (from n=11) and Tubes (from n=5), and
workspace for 1 + i (n=7), /// and Minsky Swap (n=5), 2D-Reverse and oBrainfuck (n=1), artppeice (from n=6), Backstroke (from n=4), Bifunge (from n=6), Boolfuck, Circuit Diagram, COD, Collatz Multiverse, CreativeScript v2 (n=9, 11), Dimensional (from n=6), Dragon eater 67 loves eating children (from n=5), FALSE, Hot (from n=7), LaserFuck (from n=8), Line (n=5), Monotonic Boolfuck (from n=5), Quassaunt, StackFlow (from n=9), Super SNUSP (from n=7), Unlambda (n=1..4), Whitespace (from n=9) and IRC trench (from n=6), likewise.
SLOW ACV MAMMALIAN's full-set maximum is unproved at n=18 alone (outside the
ledger's arities): enumeration covers n<=17, the removal argument n>=19.
Prove each exact or show the bound is attained; a proof never gates a generator.
Race size cells pin a raced route instead: kxgxyo and Pilas at n=6, Shakespeare at
n=9..11, Markont from n=4, 2D-Reverse from n=10, LaserFuck at n=4..6, Underload
from n=6, Back, Backstroke at n=4, 5, Line, /// and 6-5 at n=7, StackFlow at
n=16.

## Counting-gap size work

Worst of three random tables' size over `T / log2(A)` at n=12
([size lower bounds](limitations.md#size-lower-bounds)), A the alphabet the
generator emits; measured 2026-12-17 with `notes/counting/gap.py`.
Excluded: Line (16,331; outline packing is a recorded dead end), Circuit
Diagram (138; proved H-layout floor) and Shakespeare (48; the table is
already one packed number). Rows under 20 left the list: LaserFuck 19.3,
Malbolge 19.2 (2026-12-18), Back 12.8, Piet 12.1,
!dragon!eater!67!loves!eating!children! 11.7, Lorry 10.9, Quassaunt 5.9,
and against grammar floors StackFlow 10.8 (45.5 against `T / log2(A)`) and
BrainIf 8.2 (30.0).

A language that rejects a malformed line only when it reaches it has a
higher floor: blank every line no row reaches, spell the rest canonically,
and count canonical programs by length.  BrainIf's (lines `if V CMD`, V in
0..255, goto targets up to the line count) is 3.65x `T / log2(A)` at n=12
(3,143 characters against 861; `notes/counting/grammar/brainif.py`,
checked against `_parse`, brute-force counts and 672 canonicalized shipped
rows, 2026-12-19).  A template adds its n input slots' positions to the
count.  StackFlow's is 4.22x (2,676 against 634): a symbol
must have a rule on its stack, so after renaming each stack's symbols to
single characters a reference picks one of R rules of >= 12 characters
each.  Unbounded literals and names keep the rest near `T / log2(A)`:
kxgxyo's integers 1.30x, Markont's numbers and symbols 1.13x, and Collatz
Multiverse's identifiers (63 characters a position) fall below it, 0.93x
(`notes/counting/grammar/four.py`; canonical forms checked on 648 shipped
rows, counts against brute force).

- **COD 439:** 127 cells an entry at n=12 after reading ignored inputs in
  passing and giving a constant subtable one arm (from 159).  Two-armed
  leaves are 24 columns behind a tap and 18 fed along row 2, 35% of n=12's;
  constant blocks are 16 and 10, 22%: each arm is a 5-column trap, a wall,
  its join and a wall.  Merging a node over two unlike constants into one
  leaf saves 3.1%, under the bar (notes/cod-const).  No U-trap is
  shorter than 5 ops (notes/cod-leaves/trap.py), and a split-free `01` leaf
  is a [wall](limitations.md#optimizations-not-shipped).
- **SLOW ACV MAMMALIAN 86.2:** 37x at n=16 (2026-12-18), after the toggle table (316,678 to 190,695 chars at n=12), seven free weights
  per stride block (to 132,570; n=16 1,962,555 to 1,028,435), exact
  minimum ballast chunks (to 126,220; n=16 1,017,005), packed one-token
  slots for the known `leapfrog_resume` reading (to 116,934; n=16
  787,119; 256 rows per 256 slots at I/O 256, 512 per 765 at I/O 255),
  merging on equal sums at the earliest address (to 96,489; n=16
  769,644), and (m+9)/2 free weights from n=13 (n=16 586,693).  No
  chain lever (2026-12-18): a level's dead slack and pad are fixed mod 256
  (a SEED moves address and head together, so filler only trades dead
  SEEDs for live no-ops), leaving each merge's hop as the one choice.
  All dead tokens are 18.0% of n=8 and 14.9% of n=12, under the 20% bar
  even if removed; a searched one-step lookahead over the hop saves
  1.1%/9.8%/8.7% at n=8/10/12 (notes/sacv-scatter).  Choosing each
  pool's hop cell saves 17.5%/13.2% at n=7/8, also under it
  (notes/slow/hop_choice.diff).  Thrifty solves (cheapest byte a cell
  allows, raced against the forced ones) cut n=8 38,330 to 31,215 and
  n=12 96,489 to 84,664; the table and the chain's trampoline solves are
  what remain (notes/sacv-math/report.md surveys the math: no table
  encoding beats one token a row).  Doubling residue solves (`DIGEST
  EXCRETE` doubles array 0's sum mod 255: 84 chars against a 635-char
  unary run) fit only one-path solves, since a merge's two branches would
  append different cells; on the table jump they move n=5..10 by -16.5,
  -10.7, -10.0, +5.4, +5.1, -9.3% (notes/sacv-next/binary_solve.diff),
  the ~4% saved lost in the chain's scatter.  Live array-0 solves are 20%
  of n=8, other arrays' exact appends 23%, dead slack and pad 28%.
- **Collatz Multiverse 47.7:** cut from 29.2 to 23.7 at n=16 via H/P
  halving decoder and renamed constants; no lever known: 90% of n=16 is
  8-row cell lines `A[lineNumber]=z x+V,NOT PRINT.`, ~29 of 31 chars fixed
  syntax, and a fresh cell keeps only V, so a line carries one name; width
  10 costs ~1,022 distinct values' constant and decoder lines, ~9,600 lines
  against 9,058.
- **OwO 40.7:** cut from 46.5 via three answer cells: no loops or
  multi-bit cells, and a test among a group's leaves catches the miss
  path's flag hop, so each pair keeps two 7-cell laps (~15.5 chars/row).
  No lever (2026-12-18): a pair is 4 `/`, 13 of laps and a 3-5 leaf
  (20.0 chars at n=8); 13 is the floor, since every `>` increments, so a
  lap passes all seven cells and undoes the four live ones plus c0's
  arrival and decrement.  The index is T/2 11-char laps (no doubling).
  Setup and the 48-step reads are 841 of n=8's 4,803 chars, under the
  20% bar even if they vanished.
- **Clockwise 42.1 by area** (33.5 in characters): cut from 43.1 via a
  14-row four-lane layout, area 14T+196, since b-input chunks need
  2^(2^b) lanes.  No lever (2026-12-18): every row spans ~T columns; only
  the three spacer rows (one `+` in column 0) are near-empty, and they let
  climbers pass the `!` that turns each lane north.  A cell sees only
  zero/nonzero and turns only right, so `R` and `?` merge the bottom two
  lanes but every lane above needs a spacer: 13 rows, 7.1%, under the 20% bar.
- **Markont 27.9** (grammar floor; 31.5 naive): cut from 43.6 via run blocks activating several 4-row
  slot patterns, ~5.9 chars/row; no lever known: a stored lookup loses.  A
  trade sets the last price to the crossed order's literal price (BUYs at
  3 and 5 crossed by one SELL leave 5, not 8), so a symbol only takes
  values the source spells.  An index telling T rows apart then needs T
  orders of at least 12 chars (`BUY1I LIMIT5`), over twice the shipped
  23,954 chars at n=12.
- **kxgxyo 20.1** (grammar floor; 26.1 naive): no lever known: 93.5% of n=12 is 751 shared-route
  merges at ~30.5 chars, 24 fixed (`g k -c x z o k w x k 0 r x`), 424 of
  them collapsing level 9's 220 subtables to 16.  A merge collapses one
  point, since a zero test cannot bound a multi-point loop on unbounded
  integers; with no swap a stored lookup cannot discard under a counter,
  and paired entries summing to -1 cost ~6.5 chars a row against 6.
  Literal widths are ~5%.
- **BFStack 22.8:** no lever known: n=12 is 16 blocks, each an 8-input
  byte index (cells wrap at 256) and its 256-row decoder, ~7.6 chars a
  row: 22% normalizing reads (48 `-` each), ~3 a row of `[-` opens and
  unwinding `]`, 1 a row of encoder weights.  Only the top cell is
  reachable: two cells cannot be added or doubled, a shared encoder would
  bury the high index under the low one, and one shared decoder adds the
  same differences on every branch, fitting only tables that are a sum
  of a high part and a low part.

## Small-n counting gap

The same ratio at n=8 (median 13.0 over 98 generators), re-measured
2026-12-18 with `notes/counting/gap.py`. Rows at 25 or more that the n=12
list above does not already carry, with the n=12 ratio after the slash:
B-tapemark 26.0 / 12.9, Quassaunt 32.0 / 4.4, LaserFuck 30.7 / 17.2, Taglate 27.1 / 9.6, SendStuff 27.5 / 16.2 and
Back 25.9 / 12.8. No route races late: artppeice's packed words
(beta 1, 2), Back's chunk widths, Chicken's input loop and Taglate's
shared route are all raced at n=8, and SendStuff is one shared diagram
throughout (2026-12-18).  The n=2
program, a proxy for setup, is 50% of n=8 for Quassaunt (729 of 1,450,
keyword-bound: 1,112 of its n=8 characters are fixed command words), 26%
for Chicken and artppeice and 7-13% for the rest, so the fall toward n=12
is sharing and packing that grow with n (notes/counting/small-n/curve.py).
Chicken's n=8 is mostly unrolled reads (about 300 characters an input).

Four rows left at n=8 against grammar floors (2026-12-19,
`notes/counting/grammar/small.py`, checked on 448 canonicalized shipped
rows): Chicken 4.2 (from 39.2; a line of k words costs 8k characters),
Bitdeque 7.1 (from 32.9; six keywords, goto targets up to the command
count), artppeice 9.2 (from 39.3; a word either names one of V queues or is
0, 1 or dead) and Backstroke 17.8 (from 39.8; permutations).  The rest keep
`T / log2(A)`: B-tapemark, LaserFuck and Back spend one character an
operation, Taglate's seeds are any character, any `@@` text is a Quassaunt
word (syntax alone gives at most 48 against 45), and SendStuff's macros
paste text, so its names are not counted.

Backstroke returned (d0adec43f) and one-instruction blocks cut it 18.6%
at n=8 (48.8 -> 39.8; 40.0% at n=12).  n=8's 2,544 chars are four
65-index blocks (708), the J routers' XOR over all 48 region cells
(850), the c rotations (465), the regions (434) and block routers (88).  A halving J stage
saves ~5%: both routers of a pair carry its lists.  An exact split is a
[wall](limitations.md#optimizations-not-shipped).

B-tapemark fell from 38.1 to 26.0 after its stages moved beside the data
grid (31.9% of characters at n=8 on 200 tables); by area, its bar, it is
25.9 at n=8 (2,660 -> 1,846 cells) and 12.6 at n=12.

Combientièm left the list at 22.1 (from 25.4) after its bindings moved
to the inputs' Comp entries (13.1% at n=8 on 200 tables); its step
ledger is now exact.

Taglate's sixteen-row leaves (astral seed characters) cut n=8 from 959
to 715 chars (25.4%; 43.6% at n=12) after eight-row leaves cut 31.3%;
the ratio falls only to 27.1 because leaf characters widen A to 831.
n=8 is a 66-char seed (32 of leaves) and 648 of commands, 424 of them
the four reduction levels' rotations (76 fixed each).

Container left the list at 24.3 (from 34.1) after held reads replaced its per-input
windows and latches (26.7% at n=8 on 200 tables).

Lorry left the list at 23.7 (from 31.4) after each answer change rode
the next guard's trip (24.5% at n=8 on 200 tables).

Bifunge left the list at 24.3 after quad leaves (bca0da848, 24.1% of
area at n=8); by area it is 14.9 at n=8.

artppeice is fixed setup with no known cut (2026-12-17): n=8's 1,755
chars are a 525-char table, 531 of per-input lines (join, weight route,
`E` refill) and ~700 fixed, every line paying the mandatory 9-char
timestamp.  The group size formula is already the best k at n=6..12;
the four renames around the low inputs cannot become two (the rename
back lands on an existing queue in pass 2 and halts); and a one-loop
reader needs a pass to double a unary counter or halve the table, one
word a line.  What remains is ~150-250 chars, under the 20% bar.
Packed words (2^beta entries naming their expansion queue) ship from
n=10 and lose 15% at n=8: 2^(2^beta) queues cost ~120 chars each.

LaserFuck snakes its lookup to the area-optimal width (34.7% of area at
n=8; 3,120 -> 2,034 cells, area ratio 48.8 -> 31.8).  Its per-input
51-cell bias run has no shared form (2026-12-18): `,` overwrites, and the
lookup reads each input into the table cell the earlier bits chose, so
the tree's ring that normalizes fixed cells cannot serve it.  A per-input
7x7 loop would need its counter, ring and `)` in about 25 cells; the snake's
area model W*(run/(W-4) + 3n) gives 12.6% at n=8 at 25 and 15.0% even at
20, under the 20% bar.
Back has no lever (2026-12-18).  Its bar is area: 29.6 at n=8 (2,392
cells, 52 x 46) and 16.4 at n=12, ink under half the cells.  The chunk
route's top tree takes 62% of n=8's area and its mux 31%: 16 rows (64 of
196 at n=12, 33%), two a leaf, since the dump reads cell n, so each chunk
bit is copied there through a branch.  The mux is under 40% ink, but a mux
beside the tree costs 36 x 83 = 2,988 cells at n=8 and saves ~8% at n=12,
under the 20% bar; chunk widths are already raced ([ablations.fresh_chunks]).
SendStuff has no lever (2026-12-18): n=8 averages 1,104 chars (20
tables), 73 branch nodes at 10 fixed chars each (`|(!y !z )`), 262 of
names and a 64-char macro prelude.  Node count is the reduced diagram's,
since every Input discards the value it receives, so no state outlives a
read.  One InputNumber reads all n bits as a decimal V, and `Divide M`,
`ModuloBy 2` would answer near the counting floor, but M is a searched
constant: floor(M/V) parities for 2^n divisors, where nested intervals
reach only ~3.3n.  A default `0` printed before the reads breaks
"output follows the last read".
Quassaunt shipped named chunks (30.6% at n=8; 2,090 -> 1,450 chars).  No
further lever (2026-12-18): n=8's 1,450 chars are 184 of hex chunk data,
a 262-char store helper, a 288-char nibble table (`@@[_5] @@0101 @@!` x 16)
and a 716-char reader (one Inputchar/Ifdisjoint block an input, 10 Tails).
Base-4 digits would trade the table for 72 chars but double the data and
add 6 Tails: ~7.6% at n=8, by price, and a loss from n=10.  Setup is fixed,
so the ratio falls to 4.4 at n=12.
Chicken shipped its input loop (26bdcd2a4, 24.2% at n=8).  No further
lever (2026-12-18): n=8's 3,312 chars are 1,089 of row lines (~4.25 a
row; a line's value is its chicken count, so packing two rows costs 6.5
a row), 224 alignment lines and ~2,000 of loop code at 8 chars a
chicken.  Subtracting each read character (``-`` coerces ``"1"``, so no
``== true``; rows stored reversed) and testing the next character's
truthiness instead of ``push n, sub`` save 8.0%/6.5% at n=7/8 (21.5% at
n=3), under the 20% declining bar (notes/chicken/sub_read.diff).  The
loop's counter is read three times at 18 chickens and its backward jump
costs ~55; with no dup or swap neither shrinks.  Bitdeque has
no lever (2026-12-17): n=8's 1,792 chars are 768 of `POP GOTO` leaf
entries (one 4-row suffix word each, ~3 chars a row), a 494-char suffix
dictionary, ~430 of selector and fork tree and 95 of input slots; racing
every selector and suffix width saves 0.0% at n=6..8 and 2.0% at n=9.

## Scaling-removed languages

Four removed languages can return with an uncapped `O(T)` construction
([removed languages](limitations.md#removed-languages)): Vandevelo
(`O(T log n)`), WII2D, ZTOALC L and Interprogck8 (40-input cap), plus
deferred BitPush.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-18 23:08 UTC (revision 207694),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
