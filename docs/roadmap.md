# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Counting-gap size work

Worst of three random tables' size over `T / log2(A)` at n=12
([size lower bounds](limitations.md#size-lower-bounds)), A the alphabet the
generator emits; measured 2026-12-20 with `notes/counting/gap.py`.
Excluded: Line (1,543 since 2026-12-20; a stroke keeps two blank pixels and
20-pixel units).  The unit is a wall: unit 8 would draw the same
construction 78.9/79.6/78.8% smaller at n=7/8/12 (2026-12-21,
notes/gap-reattempt/line/), but the wiki's two examples are drawn on the
20-pixel grid and read no ops at unit 8, and a diagonal's units are
`+`/`-`'s count.  Margins and blank pixels are under 13%. Rows under 20 left the list: kxgxyo 4.2 against its
grammar floor (2026-12-20), LaserFuck 11.6,
Malbolge 19.2 (2026-12-18), Back 12.8, Piet 12.1,
!dragon!eater!67!loves!eating!children! 11.7, Lorry 10.9, Quassaunt 5.9,
OwO 14.9 (2026-12-20), Collatz Multiverse 19.0 (2026-12-20), Markont 8.9 (2026-12-22, words and numbers now spaced),
Shakespeare 20.3 (2026-12-20),
and against grammar floors StackFlow 2.4 (10.2 against `T / log2(A)`,
2026-12-20, after its Horner counter; the table is a character a row) and
BrainIf 8.2 (30.0).
The 20 cut-off was a triage line, not a bar; the rows under it were
reattempted 2026-12-21 (notes/gap-reattempt/round2/): only Markont's
held lever clears 10%, now shipped.  Refreshed 2026-12-22
(notes/counting/n8_12_r1222.jsonl): the one new row, Jumpless Language
21.1, fell to about 10 by de Bruijn windows (a line answers 2^b rows).
That lever needs an indexed read and positional literals; every other
row over 1.5 characters a row lacks one (unary moves or counts: Vertical
bar, Vines, Tubes, Chicken, Back, Bifunge, OwO, Lorry; constant gotos only:
BrainIf, Bitdeque, Suffolk, Caballo, Qrain, Monotonic Boolfuck) or already
packs several rows a literal (BFStack, kxgxyo, Collatz Multiverse, 1 + i,
Blindfolded Arithmetic, Markont).
Shakespeare: 83% is 820 `Remember` pushes at 4.98 of 5 bits; six-row words
save 6.6% at best.  Lorry: unary depot steps (34%) and travel with fuel
(36%) are at their floor; width and top level are optimal.  LaserFuck:
cells cost 2.0 characters at the mod-4 minimum; padding, radix and reads
together reach about 9%.  Dragon eater: the cell pass is 90%, at its level
cap's optimum (top 15 saves 0.1%).  OwO: laps (61%) telescope and the
counter's pad (32%) costs 7 a unit on the cyclic tape.  Piet: pushes are
90% at 1.25 codels a bit; black filler is 9.1% and falling.  Back: a
left-walking top tree drops each leaf's `<` prefix, 14.2% at n=11 but
6.8%/7.8% at n=15/16 by characters (the prefix grows as n, rows as
2^(n/2)).  Markont: sixteen rows a count from n=9 (`2^q <= n + 7`), 37% at n=12,
shipped 2026-12-21 at up to about 10^6 steps a run.

A language that rejects a malformed line only when it reaches it has a
higher floor: blank every line no row reaches, spell the rest canonically,
and count canonical programs by length.  BrainIf's (lines `if V CMD`, V in
0..255, goto targets up to the line count) is 3.65x `T / log2(A)` at n=12
(3,143 characters against 861; `notes/counting/grammar/brainif.py`,
checked against `_parse`, brute-force counts and 672 canonicalized shipped
rows, 2026-12-19).  Its n=12 bank program (25,856 chars) is 65% dispatch:
128 prefix leaves of 8 `if r goto W` lines, each choosing one of 16
four-row words, 4 bits a 14-character line.  Every (selector, suffix) of
15 at n=10, 12 is at least the shipped (3, 2) (2026-12-22,
notes/brainif-dispatch/widths.py): eight-row words need 256 dictionary
words, each reading its input once a rank.  A template adds its n input slots' positions to the
count.  StackFlow's is 4.22x (2,676 against 634): a symbol
must have a rule on its stack, so after renaming each stack's symbols to
single characters a reference picks one of R rules of >= 12 characters
each.  Unbounded literals and names keep the rest near `T / log2(A)`:
kxgxyo's integers 1.30x, Markont's numbers and symbols 1.13x (counted with jammed tokens, before 2026-12-22), and Collatz
Multiverse's identifiers (63 characters a position) fall below it, 0.93x
(`notes/counting/grammar/four.py`; canonical forms checked on 648 shipped
rows, counts against brute force).

- **COD 180:** 52 cells an entry at n=12 (from 68) since the shared blocks'
  codes fell from 12..27 to 6..21 and the traps fold (2026-12-20), and from
  127 since subtables of two inputs stand once, at most 16 blocks
  (2026-12-19).  Each three-input node is a tap, a read, two arms and two
  labels.  Sharing three inputs needs up to 256 blocks and loses through
  n=16 (10.2M cells to 4.8M).  No U-trap is shorter than 5 ops
  (notes/cod-leaves/trap.py), and a split-free `01` leaf is a
  [wall](limitations.md#optimizations-not-shipped).  Under the bar
  (2026-12-20, notes/cod-merged/gen_ma3.py): a leaf's two arms share one
  join and riser, and wire folds rise into rows the corridors leave clear
  (13 rows to 11): 6.3/6.4/9.3/9.2/9.55% at n=8/10/12/13/14, every checked
  row right.  Re-priced on 2026-12-20 against main: it levels off at 9.3-9.4%
  through n=16.  Folding the taps' row-4 runs into the rows below as well
  reaches only 9.53/9.95/9.78% at n=12/14/16 (exact area model,
  notes/cod-price/tapfold.py).  Reading raw bits into an index saves nothing: each of the T/4
  values still needs its own tap and arm.
  Two lanes on one wire, the second reading from the bottom edge, net
  about 0% (2026-12-20, notes/cod-construction/): the wire already holds
  0.85 ops a column at n=7, 8 and 1.15 at n=12, so halving the columns
  adds a fold row (ceiling 12.5%/15%), and a bottom trap hangs away from
  the wire, so its arm's 3-10 ops run sideways (~30% wider lane).  Traps
  above the read row would give 8 + rise rows, but a south arm cannot
  reach the wire without crossing the bit-0 run on row 2.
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
  11.1/11.9/4.6/7.3% at n=9..12 on the thrifty-solve chain (2026-12-22,
  notes/sacv-combo/combo.py; every random table the same size).  Choosing each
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
  The table's 3,855 `SPRINT` no-ops at n=12 have no cheaper word: 5-character
  ones would save at most 9.1% (2026-12-20).  Through n=8 a Horner arm ships (array 0's sum doubles per read; n=8
  31,215 to 6,372, 2026-12-20); from nine its sums wrap 255.  Runs of
  interchangeable neighbours add undoubled, so symmetric tables keep the arm
  at any n (n=12 parity 49,776 to 3,277, 2026-12-22); the 86.2 is random tables.  A chain over
  the high inputs feeding a Horner low eight, through a ladder that adds a
  block stride to array 0's sum (notes/gap-reattempt/sacv-hybrid/), wins
  46.9/35.4/14.9% at n=9/10/11 and loses 1.8% at 12 under I/O 255: a block
  must step a multiple of 255, so 510 addresses hold 256 rows and 3,810
  dead SPRINTs fill n=12's table.  Under the bar.  I/O 256 tiles densely
  and needs no search (2026-12-21, notes/sacv-rule/front.py): the window is
  dense iff array 0's sum is not 2 mod 4, one stash chunk (255) fixes that,
  and the ladder, loop and 475-token print tail go first behind the opening
  jump, as `_emit` places its table.  It saves setup only, both spending a
  token a row: 47.5/49.0/35.6/17.7/10.4/1.6% at n=9..14, every checked row
  right.  Under the bar.
  Rows cannot share its slots either (2026-12-20): `SEED`s between `DIGEST`s
  would give one landing several parities, but `DIGEST DIGEST` cancels, so t
  tokens of `DIGEST`, `SEED` and `SPRINT` have 3, 6, 11, 19, 32, ... effects
  for t = 1, 2, ..., under the 2^(t+1) that t+1 rows need; the count is a sum
  of Fibonacci numbers, so this holds for every t.
  Moving array 0's `SEED` solves to odd-index arrays, where a solve can be
  shorter, saves at most 7.4/3.1/2.7% at n=8/10/12 with routing free
  (2026-12-20): array 0's live `SEED`s are 26.8/18.9/14.0% of the program, and
  each new host needs its own stash chunks to follow the address.
- **ZTOALC L 111** (477 at n=8; 109 at n=14, 16; 2026-12-21,
  notes/gap-reattempt/ztoalc/): `jump if 1` corridor lines are 60% of the
  characters.  A sweep row is `jump if u[i]` and three of them, 4 lines
  apart so every landing is even (33%); the filler corridor is R lines
  (11%) and loop 1's about P1/19 (11%).  Below n=12 (m = 1, stage 2's own
  K = 2^7 for random tables) the floor sets size.  Through n=10 it is 2^9,
  the fill loop under stage 2's corridor with its exit just above (40.6%
  at n=8, 2026-12-22); the window is empty at 2^8, and at n=11 that ladder
  finds no route for n2 = 2, 3, so 2^10 stays there.  A fill block above
  stage 2 needs ell > 4K and Q1 near 18K + R.  Both large-n levers are
  under the bar (2026-12-22, notes/ztoalc-low/): rows 2 apart save 22.5%
  of sweep lines and 5.6% of filler gross, but odd landings step to about
  0.75 P1 + 1.5t, a 1.5R-line corridor (17%) that rejoins the descent only
  through 3b + 1 = 8 Q1, forcing a 0.46R filler gap (5%): about 6% net.
  Loop 1 low cuts its corridor (10.4%) but its exit at about 12K sits
  within 3x of P1, so it must halve to an odd start for a second ladder:
  3.7/5.9% at n=14/16 where a layout exists, none at n=12, 13.
- **Clockwise 33.1 by area** (33.5 in characters): cut from 42.1 by
  letting alternate lanes climb a second column, so no lane needs a spacer
  row: 14 rows to 11, area 11T+176 (2026-12-20).  Left: six gadget rows,
  the countdown and four lanes.  Two inputs a lane needs 16 lanes over half
  the columns, 22 rows or 11T again.  Merging `00` and `11` into one lane
  whose accumulator's parity is the answer saves a row but pads one step in
  eight: 3%, by price.  Strips chosen by the first inputs need the gadget
  bands shared across strips.  Packed freely, two strips would save 12.0%
  at n=12 and 13.1% at n=14, and each wiring row costs 5%, but with none
  each run of gadgets starts in the column where the last ended: the best
  such layout of up to four runs a strip saves 2.5%/2.8% at n=12/14, the
  same with or without the clockwise rule (2026-12-21,
  notes/clockwise-strips/spiral.py; unchained, the same runs save
  10.3%/10.8%).  That ceiling is the wall: free packing tops out at
  -0.8/3.5/9.0/12.0/13.1/13.2% at n=7/8/10/12/14/16 (notes/clockwise-strips/model.py),
  a wiring row costs 1/19 (5.3%), and travel inside a bin takes the bin's
  columns, so it is a chained piece made wider (2026-12-21).  No doubling gadget has pitch 2: 0
  of 7.56M 3- and 4-row patterns double (the pitch-3 control does).

## Small-n counting gap

The same ratio at n=8 (median 10.6 over 101 generators), re-measured
2026-12-20 with `notes/counting/gap.py`. Rows at 25 or more that the n=12
list above does not already carry, with the n=12 ratio after the slash:
Malbolge 217.5 / 19.2 (after its held-1 lanes, 2026-12-20), Collatz Multiverse 64.0 / 19.0,
StackFlow 45.2 / 8.8 (after its Horner counter, 2026-12-20) and Quassaunt 32.0 / 4.4. No route races late: artppeice's packed words
(beta 1, 2), Back's chunk widths, Chicken's input loop and Taglate's
shared route are all raced at n=8.  The n=2
program, a proxy for setup, is 23% of n=8 for Quassaunt (336 of 1,450
after its weighted tails, 2026-12-22; 729 before;
keyword-bound: 1,112 of its n=8 characters are fixed command words), 26%
for Chicken and artppeice and 7-13% for the rest, so the fall toward n=12
is sharing and packing that grow with n (notes/counting/small-n/curve.py).
Chicken's n=8 is mostly unrolled reads (about 300 characters an input).
Malbolge's n=8 is setup: 9,503 characters from n=2, with about 1,000 live
code cells spread to address ~7,700, so the tables cannot start at 6,562 (the
overflow goes to continuation pages: 9,948 at n=8).  Holding the fourth
group at `111` starts them at 8,020; under the eleven-input hubs the stubs
fit lanes 31-34, shipped at n=7-9 (8,387 / 8,497 / 8,742, 12-14%,
2026-12-20, notes/gap-reattempt/malbolge/).
Collatz Multiverse's n=8 has no lever over the bar either (2026-12-20,
notes/cm-price-*.py): every line pays 11 characters of `,NOT PRINT.`
(54% of n=8), and its 2,723 characters are a 23-line frame (25%), a
constant pool of two lines a constant (28%), quotient cells (29%) and
three lines an input (18%).  Reading an input in two lines saves at most
6.3%/5.6% at n=7/8: every weight constant also spells cells, so only the
weight lines go.  A pool of K constants against cells carrying 2 log2 K
bits a line is at best ~9 lines (~7%) under the swept pool size, so the
two together stay near 13%/12%, under the 20% declining bar.

Reattempted 2026-12-20 (notes/gap-reattempt/), no lever over the bar:
Quassaunt's low-input loop leaves ~11% (no Dup; ~35-40 characters a global
access); Bitdeque's address-digit layout <=1.7%; Chicken's loop costs ~260
chickens, alignment plus sub-reads ~13-15%; artppeice's rename block and
free refill 21.7%/18.2% at n=7/8, a ceiling, not a construction; Backstroke's
best rebuild 5.3%/16.3% at n=7/8 (peak at 8); Clockwise one free row 9.1% at
every n, two need a construction none gives; COD dense label codes 0.3-1.2%;
StackFlow stack renumbering 0.2%, flag drop <=6.4%.

Four rows left at n=8 against grammar floors (2026-12-19,
`notes/counting/grammar/small.py`, checked on 448 canonicalized shipped
rows): Chicken 4.2 (from 39.2; a line of k words costs 8k characters),
Bitdeque 7.1 (from 32.9; six keywords, goto targets up to the command
count), artppeice 9.2 (from 39.3; a word either names one of V queues or is
0, 1 or dead) and Backstroke 17.8 (from 39.8; permutations).  The rest keep
`T / log2(A)`: LaserFuck and Back spend one character an
operation, any `@@` text is a Quassaunt
word (syntax alone gives at most 48 against 45), and SendStuff's macros
paste text, so its names are not counted.

Backstroke returned (d0adec43f) and one-instruction blocks cut it 18.6%
at n=8 (48.8 -> 39.8; 40.0% at n=12).  n=8's 2,544 chars are four
65-index blocks (708), the J routers' XOR over all 48 region cells
(850), the c rotations (465), the regions (434) and block routers (88).  A halving J stage
saves ~5%: both routers of a pair carry its lists.  An exact split is a
[wall](limitations.md#optimizations-not-shipped).

Combientièm left the list at 22.1 (from 25.4) after its bindings moved
to the inputs' Comp entries (13.1% at n=8 on 200 tables).

Taglate left the list at 7.8 (from 27.1) after each input halved the leaves
in one fixed pass instead of spelled rotations (71.2% at n=8 on random
tables, 85.0% at n=12).

Container left the list at 24.3 (from 34.1) after held reads replaced its per-input
windows and latches (26.7% at n=8 on 200 tables).

Lorry left the list at 23.7 (from 31.4) after each answer change rode
the next guard's trip (24.5% at n=8 on 200 tables).

Bifunge left the list at 24.3 after quad leaves (bca0da848, 24.1% of
area at n=8).  Two combs filling each other's rows cut its area 40.0% at
n=12 (2026-12-20).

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

LaserFuck fell to 25.6 (from 30.7) after each lookup cell held
two answers (15.1% of cells at n=8 on random tables, 32.2% at n=12).  Its per-input
51-cell bias run has no shared form (2026-12-18): `,` overwrites, and the
lookup reads each input into the table cell the earlier bits chose, so
the tree's ring that normalizes fixed cells cannot serve it.
Back's chunk route now draws its tree reflected, the indent trailing, and
folds each mux leaf under itself (2026-12-20): 14.9% of area at n=8, 18.6% at
n=12.  A mux leaf still takes two rows, since the dump reads its last cell, so
each chunk bit is copied there through a branch; chunk widths are raced
([ablations.fresh_chunks]).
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

Vandevelo, WII2D and Interprogck8 could each return with an uncapped
`O(T)` construction, but none has a lead: every approach tried so far failed,
and [removed languages](limitations.md#removed-languages) records why. Start
only from an idea those walls do not cover.

- **Vandevelo:** its generator took `O(T log n)`. Whether `O(T)` is possible is
  open, and ruling it out would beat the best known DNF-of-parities bound.
- **WII2D:** no near-optimal fold rule.
- **Interprogck8:** its linear build stops at 40 inputs, and flights cannot
  lift that cap.

BitPush is [deferred](limitations.md#rejected-and-deferred-candidates): its XOR
gadget does not compose, and half-selection costs about `6^n`.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-23 16:20 UTC (revision 208279),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
