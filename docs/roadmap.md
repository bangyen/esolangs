# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Counting-gap size work

Worst of three random tables' size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), A the alphabet the
generator emits; 2D languages and images count area.  Measured 2026-12-25 with
`notes/counting/gap_area.py` on 106 generators, median 4.0 at n=12.  The top 26,
n=12 / n=14 / a row added between them (the growth in size over the growth in the
floor: fixed overhead drops out, so this is what a better table layout can lower; a
change of route between n=12 and n=14 distorts it):

| Language | Gap | Language | Gap |
| --- | --- | --- | --- |
| Line | 1,114 / 1,018 / 986 | OwO | 8.5 / 7.6 / 7.4 |
| COD | 149 / 144 / 143 | Malbolge | 8.2 / 7.9 / 7.8 |
| SLOW ACV MAMMALIAN | 42.3 / 34.8 / 32.3 | Markont | 8.1 / 7.8 / 7.7 |
| Clockwise | 30.5 / 30.4 / 30.4 | cheeseburger | 8.0 / 5.7 / 4.9 |
| BrainIf | 21.1 / 16.7 / 15.3 | StackFlow | 7.9 / 6.2 / 5.6 |
| Shakespeare | 20.9 / 16.4 / 14.9 | Backstroke | 7.8 / 7.0 / 6.7 |
| Collatz Multiverse | 14.6 / 10.5 / 9.2 | Circuit Diagram | 6.2 / 3.9 / 3.2 |
| Chicken | 13.6 / 11.7 / 11.0 | 2D-Reverse | 7.2 / 6.3 / 6.0 |
| Bitdeque | 10.1 / 8.3 / 7.7 | artppeice | 6.5 / 3.8 / 2.9 |
| Vines | 9.6 / 7.7 / 7.1 | Tubes | 6.4 / 5.7 / 5.4 |
| Blindfolded Arithmetic | 9.6 / 9.0 / 8.7 | Lorry | 5.7 / 4.2 / 3.8 |
| Suffolk | 9.5 / 8.9 / 8.7 | Back | 5.4 / 4.9 / 4.8 |
| Bifunge | 9.3 / 7.7 / 7.2 | bit~ | 5.3 / 4.9 / 4.7 |

Line, COD, SLOW ACV MAMMALIAN and Clockwise are priced out below.  Line: the
20-pixel unit is fixed (the wiki's two examples read no ops at unit 8, which would
draw 79% smaller, notes/gap-reattempt/line/).  The table takes some 900 pixels a
row since its strands are cut to stand close (2026-12-25, notes/line-strands/); the
best code on `+`, `-`, `<` and `>` in strands up to 112 rows high needs about 510
a bit, on `+` and `<` 650.  Under the same cuts a step a row, `+` for a 1 and `<`
for a 0, saves 6% of the table at this height and 11% in strands half as high, and
its reader has to count the ones before a row; signed entries and three rows a cell
take 9% to 27% more.  Against grammar
floors StackFlow is 2.4 (2026-12-20) and BrainIf 5.8.
Of 24 languages closed as "nothing clears", 14 had a saving when looked at again on
2026-12-25, so a price below holds for the constructions it names, not for the language.
Caballo: 85% of a random n=12 program is the table, a character a row, and text
without brackets approaches one bit a character (`notes/caballo-data/price.py`).  The
swaps, the forks or all the rest for free would save 5.5%, 3.6% or 5.5% (2026-12-25).
Bitdeque: 75% of a random n=12 program is the jumps of the eight-row words, 13
characters each, and 15% the 256 pushes they enter (2026-12-25); nine rows a word
would double the pushes to save a ninth of the jumps.
BrainIf: 62% of a random n=12 program is the jumps, 13 characters for four rows, 12%
the lines that pick a group and 12% the words (`notes/brainif-data/`).  A jump lands
with the kept value still in the cell, so a word needs a line for each value: words of
eight rows would take 2,048.  A second value at its least cost saves 6.5% (2026-12-25).
IEBEL: a load holds
twelve rows since 2026-12-25, eight in its value and four in the jump it takes when
its register was marked (notes/iebel-jumps/).  Eight in the jump would take 256
lines to land on, 1,792 characters of some 5,000 at n=12.  Through n=10 eight rows a
load with no jump after a bank are shorter (0.85 at n=8).
Monotonic Boolfuck: a
word has had no blank cells since 2026-12-25, 1.5 characters a row, and no word
at one character a 0 and two a 1 goes below 1.44 (notes/mono-shift/); the rest at n=12 is 1,250
characters, five a shifted cell and 20 a node.
Tubes: the table is junctions in the code since 2026-12-25, two rows a cell.
Suffolk: 64% of a random n=12 program is counter writes and 19% the countdown's
steps; a cell gains at most 1 a write, so no literal holds many rows, and a second
pass to fill the countdown saves at most 9.7% (2026-12-25).
Five counters on the cheapest path over all rows save 5.2%.  Seven on a wider range
of levels save 9.8% over three random tables at n=12, two of them under 10%, but only
an offline search has found such a set, no rule.  A count next to another in its cell
can skip its read of the countdown, about 400 characters.  Both together were 12%
(8731def96, not shipped; notes/suffolk-counters).
Priced together at random n=12 (2026-12-25, notes/ranks-16-25/).  bit~: blocks of
sixteen rows are 1.03 of the eight shipped, as folding one outgrows the sentinel it
saves.  cheeseburger: 83% is table entries, each two bare lines for eight rows;
sixteen would need 65,536 windows.  Tubes: a junction is left by one side, single or
double, so two rows are all it can tell.  Back: 76% is cells of two rows, and lines
all as long as their mean would save 7%.  Backstroke: 78% is blocks, 64 rows in two
orders of 16 indices; an index of 256 for eight times the rows makes its routers'
lists longer than the program.  StackFlow: a symbol is four rows in four characters,
its shortest; one of eight needs up to 256 rules of 27 to 42 characters.
Three more at random n=12 (2026-12-25, notes/five-41-75/).  Forbin: 79% is a name and
a comma for four rows, and the other 547 characters are the reads, the countdown and
the masks; eight rows an item take up to 256 names.  !dragon!eater!67!loves!eating!children!:
chunks of 32 or 128 items are 1.08 and 1.01 of the 64 shipped, and edits free to run
sixteen items ahead 0.98.  Container: 64% is a line for 32 rows, 26% the two lists of
powers that strip the word and mark the row; the mark's alone is 10%, so it would
have to go for nothing.

Super SNUSP at random n=12 (2026-12-25): 89% is one decimal number, so 10% off would
leave 21 characters for twelve reads.
And two (2026-12-25, notes/gap-ba20/), counts on today's programs.  Circlefuck:
683 of its 894 characters are entries of six rows, and only 94 characters go
unescaped, so perfect packing saves about 6%.  Unary: it stops at nine inputs, so it
has no n=12 program.
Four more at random n=12 (2026-12-25, notes/six-recheck/).  SendStuff: 57% is the
constant; doubling an argument in place of a run, and tables for the last four
factors, make it 0.92, run on 120 rows.  Hot: all eight combinators that differ hold
three answers an atom at 0.85, but one of them, A, reads past the inputs when it runs,
and seven do not hold three (notes/hot-triples/).  Kiss: 93% is an atom a row, and
the 256 shortest terms that would hold eight rows average 7.6 characters before
anything tells them apart.  Whitespace: 97% is one binary number, and pushes of either
sign and any length would hold 1.08 bits a character, 0.93 before anything joins them.
B-tapemark: the one-input fold that 0d94dc20e removed is 0.8995 of the area on the three
random tables at n=8 and 1 from n=10, but 0.921 on 100 tables at n=8; four columns are
0.979 and two folds 1.
Shakespeare: a
push of six rows costs ten characters and a name since 2026-12-25, each character
doubling the one before him modulo 67 (notes/shk-push/).  A name costs about 50
characters to bring on, so seven rows take 17% more at n=12 and as much at n=14.  Words of
four rows race them below n=12 (0.758 at n=8), and the inputs are read in a loop
(0.859 at n=8).
Names for part of the words and `twice` for the rest save nothing, and a second name in
a push costs 21 characters against 16 for a push of its own.  Bifunge: 68% of a
random n=12 grid is the table at a cell a row, and no command pushes more than one
bit, so only the other 32% can shrink.  A chute that pops the row's first half in
unary, two columns for a comb of five, is 0.956; forks two rows high, not three,
0.956; one comb whose chunks run out and back 0.959; the best together 0.909, and
0.958 at n=14, before the joins between them (priced 2026-12-25,
notes/bifunge-cells/).  Vertical bar: three cells
hold four rows since 2026-12-25, a 0, a 1 or no mark being three symbols.  Lorry: trips write both ways
since 2026-12-25, on digits of two rows whose
reserve is the fuel, and an index unit starts a trip.  Of a random n=12 program 35% is
changes, 27% steps, 10% tests and 28% the rest.  Piet: 97% of a random n=12 image is the
table, 1.75 codels a push of two rows; three, four or five rows an entry take 1.01,
1.07 and 1.10 times that at least (2026-12-25).  OwO: a cell holds two
rows mod 4 since 2026-12-25, eight rows a lap; a dry pass counts half the index.  A lap costs 10 fixed
characters of its 16; a fifth cell saves 9.1% at most at n=12 and
some 13% at n=14, but an input read before the laps would have to pick it, and all seven
cells are in use: holding it in the seventh takes a character a lap and the count of the
dry pass, about 1.02 in all (2026-12-25).
cheeseburger: a random n=12 program is 60% copies of windows into the table and 30%
the windows, a cell each since 2026-12-25.  The best savings left are 732
characters of the 832 it takes.  StackFlow: 70% is the stored table, four characters a
symbol; five rows a symbol save 452 of 583 at most, decoder free (2026-12-25).  Back: 76% of a
random n=12 program is the table, two rows a cell at 2.5 characters since
2026-12-25; a cell shows one input only, so it holds no more.  Circuit Diagram:
62% of a random n=12 program's 320 rows spell the table, 18% letters, 14% the steps
that read it as a queue since 2026-12-25 and 6% the inputs.  Markont: half of a random n=12
program is the words of its 256 orders, one a count of sixteen rows; a longer count is too many steps.  bit~: 88% of a
random n=12 program is the tape; sixteen rows beside a zero, not eight, are 0.957 before a
longer fold, and 0.990 with it at n=14.  LaserFuck: a cell holds a run; two runs a cell take a quarter more characters.
REFRACTRAN: four rows a prime race two since 2026-12-25 (0.887 at n=14); eight are longer.
The removed bank of a prime a row is 0.894 at n=8 only with its three widths, ranked primes
and rarer answers together, and unmarked edges are 0.933 over the 36 benchmark tables.  Best table
texts at n=12, decoder free (`notes/gap/five-20261225/price.py`, 2026-12-25): 3x 0.941 with four
rows an entry and 0.925 with eight over four, 0.922 at n=14, and 0.883 there with
16 over eight, which leaves 360 characters to tell 65,536 words apart; Vertical bar 1.09 cells a row for eight
rows, 1.17 now.  Turing Code: 79% of a
random n=12 program is the tape, four rows a cell at 2.5 characters, and the rest its
rules, two of eleven characters a symbol.  Sixteen rows in three, four or five cells of
as few symbols as hold them come to 1.03, 0.97 and 0.99 at least, eight rows a cell to
2.4 (priced 2026-12-25).  Stisp: an atom of four rows and the space or bracket after it
are two characters at least, 2,048 of 2,759 at n=12, since lists of 16 race those
of four (0.895 at n=14, 2026-12-25).
INTERCAL: a word of 32 rows is 18 characters, two numbers and a select, the least that
fits its 16-bit operands; without the marks round each right operand, which C-INTERCAL
groups anyway, the program is 0.921 at n=12, its best of n=8 to 14.  A Painter Ant: 4,096 of 5,297 cells at
n=12 are the scan, a step for two rows and a letter for a one, as only `N` and `S`
single out one ant; scanning toward the start would save one of the five letters a
column, 0.947 at n=8 and 0.986 at n=14.  ROTfuck: two rows a cell with four cells to a carrier are 4,587 of
5,874 at n=12; eight to a carrier and strides walked in thirds come to 0.971,
and no size is better
(`notes/gap/batch-41-75/`, 2026-12-25).
Smallfuck: `<` a row and `*` a 1 are 6,139 of 6,482 at n=12, and the best code of those
two symbols, with nothing else in the program, is 0.91.  6-5: a move and two
characters a value hold four rows, 3,075 of 3,476 at n=12.  Eight rows over two cells, on
the 256 cheapest pairs and with no more decoder than now, are 0.94, 0.90, 0.90 and 0.885 of the size
at n=8, 10, 12 and 14.  At n=14 that leaves 196 characters to tell the pairs apart, where a
test takes six and names one value of one cell; with a decoder a cell it is 0.94
(`notes/table-floors/price.py`, 2026-12-25).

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
kxgxyo's integers 1.30x, Markont's numbers and symbols 1.13x (counted with jammed tokens, before 2026-12-22), and Collatz
Multiverse's identifiers (63 characters a position) fall below it, 0.93x
(`notes/counting/grammar/four.py`; canonical forms checked on 648 shipped
rows, counts against brute force).

Gaps against floors that count only useful programs
(2026-12-25, `notes/counting/grammar/`; each script says what it still overcounts):

| Language | Floor n=12 / n=14 | Over `T / log2(A)` | Gap n=12 / n=14 |
| --- | --- | --- | --- |
| COD | 1,412 / 5,652 cells | 1.15x | 130 / 126 |
| Clockwise | 1,292 / 5,169 cells | 1x | 30.5 / 30.4 |
| SLOW ACV MAMMALIAN | 9,435 / 37,736 characters | 9.6x | 4.4 / 3.6 |
| Line, strokes that do not cross | 18,292 / 73,169 pixels | 4.5x | 249 / 227 |
| Shakespeare | 6,357 / 23,929 characters | 8.8x | 2.36 / 1.97 |
| Blindfolded Arithmetic | 3,787 / 15,150 characters | 3.3x | 2.89 / 2.71 |
| Bitdeque | 3,515 / 13,076 characters | 4.0x | 2.49 / 2.21 |
| Suffolk | 2,846 / 11,678 characters | 1.6x | 5.88 / 5.33 |
| Bifunge | 4,084 / 16,370 cells | 1.6x | 5.88 / 4.86 |

COD: unreached cells become waves, ops slide together, and a reached corridor cell
has at most two open neighbours.  Four-column grids set the floor; for grids of 12
rows it is 1,644, and 11 ship.  Clockwise gains nothing: runs can
join only at a cell entered in two headings, and in a grid crossed everywhere any
character is useful.  A gain needs a bound on how many cells runs can share; shipped
programs share a quarter.  SLOW ACV MAMMALIAN: its programs are strings of ten words, 0.434
bits a character; commands that commute are not merged, since a jump may land
between them.  Line: strokes counted by their pixels, one blank pixel apart.  The floor
is partial: strokes that touch are not counted, and strokes that cross bring it to
4,573 (gap 997).  A table written by moves and adds alone, as shipped, needs 157,091
pixels at n=12 (38 a row, gap 29), before kinks have to fit side by side.

Shakespeare: a play in its shortest words, no value overwritten unread, two on
stage; at most 0.67 bits a character.  Blindfolded Arithmetic: 654 statements by
effect, up to swapping neighbours that do not see each other, 1.08 bits.  Bitdeque: a
GOTO names one of the commands, 1.13 to 1.24 bits.  Suffolk: a step adds cells in any order,
1.39 bits; at 8 characters the count is still 1.8 times the distinct effects.  Bifunge:
only a character's parity counts, one bit.  Three move too little to matter: OwO 1.23x
(gap 6.9 / 6.3), as most stretches of `>` and `-` between two jumps do different things;
Vines 1.16x at n=12 (gap 8.4), as almost any character is useful where a vine passes, 3.23 bits a cell at
most against 4.32; Markont 1.11x (gap 7.3), as an order's count is a number of any length and
its digits alone carry 3.3 bits a character.

- **COD 149:** 45 cells an entry at n=12 since copies of the shared labels run
  west to the wire's end, not to a kill at each join, and the wire has no fold row
  (2026-12-25), from 53, and from 68 when the shared blocks'
  codes fell from 12..27 to 6..21 (2026-12-20), and from
  127 since subtables of two inputs stand once, at most 16 blocks
  (2026-12-19).  Each three-input node is a tap, a read, two arms and two
  labels.  Sharing three inputs needs up to 256 blocks and loses through
  n=16 (10.2M cells to 4.8M).  Half the columns are traps: 2,115 at n=12, three
  columns and a wall each, one an arm and one a tap.  They stay: a T sends every passing cod up
  the arm, only `_` turns one back, and only when it swims up, so a loop needs
  two valves side by side.  No U-trap is shorter than 5 ops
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
  the wire, so its arm's 3-10 ops run sideways (~30% wider lane).
  On today's wire the taps, joins and kills need some 8,400 cells at n=12, and two
  lanes in 19 rows clear 10% only under 8,319 columns; the best schedule takes
  12,151.  One lane with every join and tap at its best offset is 0.905 at most, a
  leaf's arms on one join 0.95, and both 0.891, before the rules on returning
  copies (dynamic programs, 2026-12-25, notes/gap/cod4m.py).  Traps
  above the read row would give 8 + rise rows, but a south arm cannot
  reach the wire without crossing the bit-0 run on row 2.
- **SLOW ACV MAMMALIAN:** array 0's sum names the slot, 41,535 chars for a
  random table at n=12 and 497,691 at n=16, 7.6 a row of the seven a slot takes.
  Blocks of 256 rows have abutted since 2026-12-25 (0.68 at n=12): an input past the
  eighth adds another array's sum, which does not depend on the row, where it added
  whole I/O moduli of array 0's own.  So only fewer slots than rows would shrink the
  table.
  Rows cannot share a slot (2026-12-20): `SEED`s between `DIGEST`s
  would give one landing several parities, but `DIGEST DIGEST` cancels, so t
  tokens of `DIGEST`, `SEED` and `SPRINT` have 3, 6, 11, 19, 32, ... effects
  for t = 1, 2, ..., under the 2^(t+1) that t+1 rows need; the count is a sum
  of Fibonacci numbers, so this holds for every t.
- **Clockwise 27.1 by area**: 8 rows, 8.6T cells for a random table.  The last
  gadget stands under the table's countdown, both constant pairs share a lane, told
  by its accumulator's parity, and one ring does every other doubling, a round an
  input (0.89, 2026-12-25).  A lane's count mod 16 would name a four-row word at 6.4T,
  but two pointers that are both nonzero never merge, so no loop can take the
  count down and only its parity can be read.  Left: four gadget rows, the
  countdown and three lanes; one ring for every doubling would be 6 rows of 1.5T,
  or 9T.  A blank column parts two like constants, 6% of the width.  Two inputs a lane needs 16 lanes over half
  the columns, 22 rows or 11T again.  Priced on the 11-row layout: strips chosen by
  the first inputs need the gadget bands shared across strips.  Packed freely, two strips would save 12.0%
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
Collatz Multiverse 64.0 / 19.0,
StackFlow 45.2 / 8.8 (after its Horner counter, 2026-12-20) and Quassaunt 32.0 / 4.4. No route races late: artppeice's packed words
(beta 1, 2), Back's chunk widths, Chicken's input loop and Taglate's
shared route are all raced at n=8.  The n=2
program, a proxy for setup, is 23% of n=8 for Quassaunt (336 of 1,450
after its weighted tails, 2026-12-22; 729 before;
keyword-bound: 1,112 of its n=8 characters are fixed command words), 26%
for Chicken and artppeice and 7-13% for the rest, so the fall toward n=12
is sharing and packing that grow with n (notes/counting/small-n/curve.py).
Chicken's n=8 is mostly unrolled reads (about 300 characters an input).
Malbolge's n=8 is setup: 1,297 characters, as from n=5, of which
942 are code and 90% of that walks the data pointer (2026-12-25).
Collatz Multiverse's n=8 has no lever over the bar either (2026-12-20,
notes/cm-price-*.py): every line pays 11 characters of `,NOT PRINT.`
(54% of n=8), and its 2,723 characters are a 23-line frame (25%), a
constant pool of two lines a constant (28%), quotient cells (29%) and
three lines an input (18%).  Reading an input in two lines saves at most
6.3%/5.6% at n=7/8: every weight constant also spells cells, so only the
weight lines go.  A pool of K constants against cells carrying 2 log2 K
bits a line is at best ~9 lines (~7%) under the swept pool size, so the
two together stay near 13%/12%, under the 20% declining bar.
At n=12 no part clears either (random, 2026-12-25).  63% is 289 cell lines of 25
characters, 17 of them fixed, so only the two names carry the table: at most
`2 log2 E - 1` bits a line for E named values, 17.7 where 14.2 pass now.  10% needs
16.8; larger constants reach 14.7, and closer takes a search.  Inputs read in two lines
with no weight constants would be 0.92 and constants in one line 0.98.

Reattempted 2026-12-20 (notes/gap-reattempt/), no lever over the bar:
Quassaunt's low-input loop leaves ~11% (no Dup; ~35-40 characters a global
access); Bitdeque's address-digit layout <=1.7%; Chicken's loop costs ~260
chickens, alignment plus sub-reads ~13-15%; artppeice's rename block and
free refill 21.7%/18.2% at n=7/8, a ceiling, not a construction; Backstroke's
best rebuild 5.3%/16.3% at n=7/8 (peak at 8); COD dense label codes 0.3-1.2%;
StackFlow stack renumbering 0.2%, flag drop <=6.4%; a stored symbol that
puts the next one back is 1.000 on random tables at n=12, 0.968 on the 12 and
0.763 at n=16 (2026-12-25).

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
saves ~5%: both routers of a pair carry its lists.  A region of L cells and a
spare took n=8 to 1,734 (2026-12-25).

Combientièm left the list at 22.1 (from 25.4) after its bindings moved
to the inputs' Comp entries (13.1% at n=8 on 200 tables).

Taglate left the list at 7.8 (from 27.1) after each input halved the leaves
in one fixed pass instead of spelled rotations (71.2% at n=8 on random
tables, 85.0% at n=12).

Container left the list at 24.3 (from 34.1) after held reads replaced its per-input
windows and latches (26.7% at n=8 on 200 tables).

Lorry left the list at 23.7 (from 31.4) after each answer change rode
the next guard's trip (24.5% at n=8 on 200 tables).

Bifunge left the list at 24.3.  Two combs filling each other's rows cut its
area 40.0% at n=12 (2026-12-20).

artppeice at n=8 is fixed setup with no known cut (2026-12-17): its 1,755
chars are a 525-char table, 531 of per-input lines (join, weight route,
`E` refill) and ~700 fixed, every line paying the mandatory 9-char
timestamp.  The group size formula is already the best k at n=6..12;
the four renames around the low inputs cannot become two (the rename
back lands on an existing queue in pass 2 and halts); and a one-loop
reader needs a pass to double a unary counter or halve the table, one
word a line.  What remains is ~150-250 chars, under the 20% bar.
Packed words (2^beta entries naming their expansion queue) ship from
n=10; at n=8 their 2^(2^beta) queues cost more than they save.  Queues that
put their own name back and share the inputs' took 10.4% off random tables at
n=12 (2026-12-25), where 41% is table, two characters for four rows.

Quassaunt shipped named chunks (30.6% at n=8; 2,090 -> 1,450 chars).  No
further lever (2026-12-18): n=8's 1,450 chars are 184 of hex chunk data,
a 262-char store helper, a 288-char nibble table (`@@[_5] @@0101 @@!` x 16)
and a 716-char reader (one Inputchar/Ifdisjoint block an input, 10 Tails);
the reader now shares one stored step (1,302, 2026-12-25).
Base-4 digits would trade the table for 72 chars but double the data and
add 6 Tails: ~7.6% at n=8, by price, and a loss from n=10.  Setup is fixed,
so the ratio falls to 4.4 at n=12.
Chicken shipped its input loop (26bdcd2a4, 24.2% at n=8), and from n=9 its
rows start right after the code, no alignment lines (15% at n=12,
2026-12-25).  A random table from
11 inputs is popped off the stack in pairs of lines since 2026-12-25, 3.67
characters a row (11% at n=12, 16% at n=14).  A line of k words costs 8k characters,
so useful programs carry 0.323 bits a character: the floor is 12,688 characters at n=12
and 50,761 at n=14, and the gap 1.46 and 1.25 (`notes/counting/grammar/chicken.py`).
What is left at n=12 is 3,600 characters of code and 2,300 of table above the floor.
Four rows as a run of blanks take 3.54, a flip shared by a block 3.83 to 3.97 (both
priced against the one-line rows, 2026-12-25): neither pays for its longer reader.
No further lever at n=8 (2026-12-18): n=8's 3,312 chars are 1,089 of row lines (~4.25 a
row; a line's value is its chicken count, so packing two rows costs 6.5
a row), 224 alignment lines and ~2,000 of loop code at 8 chars a
chicken.  Subtracting each read character (``-`` coerces ``"1"``, so no
``== true``; rows stored reversed) and testing the next character's
truthiness instead of ``push n, sub`` save 8.0%/6.5% at n=7/8 (21.5% at
n=3), under the 20% declining bar (notes/chicken/sub_read.diff).  The
loop's counter is read three times at 18 chickens and its backward jump
costs ~55; with no dup or swap neither shrinks.

## Searches to replace with rules

These generators try a bounded list of candidates, which the
[rules](CONTRIBUTING.md#code-shape) allow, but a short list probably has a rule,
as 6-5's sixteen values did (a de Bruijn torus, 2026-12-25). Tries are the most in
one call at n=6, 8 and 10, or at the n given. Done when the rule stands in the
generator and the route still clears its bar.

- **Once, for fixed pieces:** Malbolge's 17-input decoder glyphs (8 a cell),
  Underload's two marker pairs (found offline, short strings in order of length),
  Collatz Multiverse's step of 98 between array values (best of eleven).
- **A constant or offset a table:** Collatz Multiverse's quotient cells (25 to
  60,042 at n=12; digits in one base try nothing, but random tables at n=12 were 18%
  longer, before the setup shrank), SendStuff's modulus (9), Blindfolded Arithmetic's
  first code (5), its and Super SNUSP's start for the state codes (at most 202;
  fitting outward from a power of two leaves programs up to 28% longer), SLOW ACV
  MAMMALIAN's `SEED` counts (8 to 256), Taglate's ASCII
  seed (one pass over the characters makes it 25% longer, 2.4 times at worst).
- **A stored cell's text:** Painfuck's, by shortest path over at most 4,352 numbers a
  start (44,363 in all at n=8 and 10).
- **Walks and padding:** ROTfuck's pads (4), Malbolge's lookup phase (one of 94
  values, the same for every table; 40 work, no pattern seen), ZTOALC L's loops at
  line 379 (a constant picked offline from a list of starts and bands), Line's
  strand cuts (three kept a cut).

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
check across every revision. Screened through 2026-12-24 16:20 UTC (revision 208390),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
