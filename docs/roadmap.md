# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Counting-gap size work

Worst of three random tables' size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), A the alphabet the
generator emits; 2D languages and images count area.  Measured 2026-12-25 with
`notes/counting/gap_area.py` on 106 generators, median 4.1 at n=12.  The top 26,
n=12 / n=14 / a row added between them (the growth in size over the growth in the
floor: fixed overhead drops out, so this is what a better table layout can lower; a
change of route between n=12 and n=14 distorts it):

| Language | Gap | Language | Gap |
| --- | --- | --- | --- |
| Line | 1,114 / 1,018 / 986 | Bifunge | 9.3 / 7.7 / 7.2 |
| COD | 177 / 174 / 173 | OwO | 8.5 / 7.6 / 7.3 |
| SLOW ACV MAMMALIAN | 62.0 / 54.9 / 52.5 | Markont | 8.1 / 7.8 / 7.7 |
| Clockwise | 30.5 / 30.4 / 30.4 | cheeseburger | 8.0 / 5.7 / 5.0 |
| Shakespeare | 23.0 / 18.7 / 17.3 | StackFlow | 7.9 / 6.2 / 5.6 |
| BrainIf | 21.1 / 16.7 / 15.3 | Backstroke | 7.8 / 7.0 / 6.7 |
| Malbolge | 18.7 / 8.1 / 4.5 | artppeice | 7.8 / 4.3 / 3.1 |
| Collatz Multiverse | 17.1 / 11.7 / 9.9 | Circuit Diagram | 7.2 / 4.3 / 3.3 |
| Chicken | 15.2 / 14.0 / 13.6 | 2D-Reverse | 7.2 / 6.3 / 6.0 |
| Blindfolded Arithmetic | 10.9 / 10.3 / 10.1 | Tubes | 6.5 / 5.7 / 5.4 |
| Bitdeque | 10.1 / 8.3 / 7.7 | Monotonic Boolfuck | 5.9 / 5.3 / 5.2 |
| Vines | 9.6 / 7.7 / 7.1 | Lorry | 5.7 / 4.2 / 3.8 |
| Suffolk | 9.5 / 8.9 / 8.7 | IEBEL | 5.6 / 5.2 / 5.1 |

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
IEBEL: 72% of a random n=12 program is 512 loads.  Ordering a bank's loads,
one-digit registers and banks that run on into the next save 6.5%, 5.2% and 7.2% at
most alone, and 0.889 together (built, 2026-12-25), no part at 10%.  A de Bruijn run
of words is out: a jump names a fixed line, so entering it takes 6,647 characters
before the run, against 6,195 now.
Tubes: the table is junctions in the code since 2026-12-25, two rows a cell.
Suffolk: 64% of a random n=12 program is counter writes and 19% the countdown's
steps; a cell gains at most 1 a write, so no literal holds many rows, and a second
pass to fill the countdown saves at most 9.7% (2026-12-25).
Shakespeare: 75% is 820 pushes, ten characters each before
the value; priced 2026-12-25 on random tables, a character for every word is
0.91 and a scene that reads every input 0.96; together with the two commonest
words on stage as `I` and `you` 0.86, no part 10% alone.  A loop has nothing to
repeat: a word costs ten characters and a name, and a second name in it 21 for
five rows more against 16.  The floors hold for any play of pushed names: a name costs
at least 48 characters to cast, enter and set by `twice I`, which puts five rows a
word at 0.91 and six at 0.90, and `twice` makes no odd value; setting odd ones too,
six is about 0.94 (2026-12-25).  Vertical bar: three cells
hold four rows since 2026-12-25, a 0, a 1 or no mark being three symbols.  Lorry: trips write both ways
since 2026-12-25, on digits of two rows whose
reserve is the fuel.  OwO: a cell holds two
rows mod 4 since 2026-12-25, eight rows a lap; a dry pass counts half the index.  A lap costs 10 fixed
characters of its 16; a fifth cell saves 9.1% at most at n=12 (2026-12-25).
cheeseburger: a random n=12 program is 60% copies of windows into the table and 30%
the windows, a cell each since 2026-12-25.  The best savings left are 732
characters of the 832 it takes.  StackFlow: 70% is the stored table, four characters a
symbol; five rows a symbol save 452 of 583 at most, decoder free (2026-12-25).  Back: 76% of a
random n=12 program is the table, two rows a cell at 2.5 characters since
2026-12-25; a cell shows one input only, so it holds no more.  Circuit Diagram:
half of a random n=12 lookup's 286 rows spell the table, 27% are a selector a width,
19% letters.  No selector serves two widths, as AND leaves one wire and a function may
not call itself; folding the wire as a queue is estimated at 0.89 at n=12 and 0.93 at
n=14, in T^2 work (2026-12-25).  Markont: half of a random n=12
program is the words of its 256 orders, one a count of sixteen rows; a longer count is too many steps.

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

The four largest gaps against floors that count only useful programs
(2026-12-25, `notes/counting/grammar/`; each script says what it still overcounts):

| Language | Floor n=12 / n=14 | Over `T / log2(A)` | Gap n=12 / n=14 |
| --- | --- | --- | --- |
| COD | 1,412 / 5,652 cells | 1.15x | 155 / 152 |
| Clockwise | 1,292 / 5,169 cells | 1x | 30.5 / 30.4 |
| SLOW ACV MAMMALIAN | 9,435 / 37,736 characters | 9.6x | 6.5 / 5.7 |
| Line, strokes that do not cross | 18,292 / 73,169 pixels | 4.5x | 249 / 227 |

COD: unreached cells become waves, ops slide together, and a reached corridor cell
has at most two open neighbours.  Four-column grids set the floor; for grids of 12
rows, as shipped, it is 1,644 and the gap 133.  Clockwise gains nothing: runs can
join only at a cell entered in two headings, and in a grid crossed everywhere any
character is useful.  A gain needs a bound on how many cells runs can share; shipped
programs share a quarter.  SLOW ACV MAMMALIAN: its programs are strings of ten words, 0.434
bits a character; commands that commute are not merged, since a jump may land
between them.  Line: strokes counted by their pixels, one blank pixel apart.  The floor
is partial: strokes that touch are not counted, and strokes that cross bring it to
4,573 (gap 997).  A table written by moves and adds alone, as shipped, needs 157,091
pixels at n=12 (38 a row, gap 29), before kinks have to fit side by side.

- **COD 177:** 53 cells an entry at n=12 since the wire folds again
  (2026-12-25), from 60, and from 68 when the shared blocks'
  codes fell from 12..27 to 6..21 (2026-12-20), and from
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
- **SLOW ACV MAMMALIAN:** array 0's sum names the slot, 60,888 chars for a
  random table at n=12 and 826,788 at n=16.  Two blocks of 256 rows take three I/O
  moduli of 255, where each took two (0.83 at n=12, 2026-12-25): the last input
  before the low eight adds one modulus and 1, which seven doublings make half a
  block.  A second such input would add cells that differ from row to row.
  Rows cannot share a slot (2026-12-20): `SEED`s between `DIGEST`s
  would give one landing several parities, but `DIGEST DIGEST` cancels, so t
  tokens of `DIGEST`, `SEED` and `SPRINT` have 3, 6, 11, 19, 32, ... effects
  for t = 1, 2, ..., under the 2^(t+1) that t+1 rows need; the count is a sum
  of Fibonacci numbers, so this holds for every t.
- **Clockwise 30.5 by area**: 9 rows, 9.6T cells for a random table, since the
  last gadget stands under the table's countdown and both constant pairs share a
  lane, told by its accumulator's parity (0.87 at n=12, 2026-12-25; 14 rows to
  11 on 2026-12-20).  A lane's count mod 16 would name a four-row word at 6.4T,
  but two pointers that are both nonzero never merge, so no loop can take the
  count down and only its parity can be read.  Left: five gadget rows, the
  countdown and three lanes.  Two inputs a lane needs 16 lanes over half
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
Malbolge 253.0 / 18.7 (one layout for all arities, 2026-12-24), Collatz Multiverse 64.0 / 19.0,
StackFlow 45.2 / 8.8 (after its Horner counter, 2026-12-20) and Quassaunt 32.0 / 4.4. No route races late: artppeice's packed words
(beta 1, 2), Back's chunk widths, Chicken's input loop and Taglate's
shared route are all raced at n=8.  The n=2
program, a proxy for setup, is 23% of n=8 for Quassaunt (336 of 1,450
after its weighted tails, 2026-12-22; 729 before;
keyword-bound: 1,112 of its n=8 characters are fixed command words), 26%
for Chicken and artppeice and 7-13% for the rest, so the fall toward n=12
is sharing and packing that grow with n (notes/counting/small-n/curve.py).
Chicken's n=8 is mostly unrolled reads (about 300 characters an input).
Malbolge's n=8 is setup: 9,883 characters from n=1, with about 1,000 live
code cells spread to address ~8,000, so the stubs sit past it.  A layout for
each arity saved 4% over the 12 benchmark tables (2026-12-24).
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
A random n=12 program is 37% table, two characters for four rows, and 28% the
16 queues' lines; two rows a word save 14% at n=10, 0.992 over the 12 tables,
and the queues' feeds or quits for free would save 5.5% or 8.1% (2026-12-25).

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
2026-12-25).  Priced again 2026-12-25 on
random n=12: rows are 88% at 4.5 characters each, and four rows as a run of
blanks ended by one or two words take 3.54, 19.6% before a decoder.  10%
leaves the decoder 2,030 characters; finding the run takes 2,061 alone (no
copy of a stack value, so pointer and count go through cells), the run's
length and the last two inputs 1,570 more: about 2%, 15% at n=14.
An offset into a de Bruijn run costs its value in words: 128 characters a row
for eight rows on one line.  Spread over lines it takes 3.98 for four rows and
3.65 for eight (ten lines), no better than the run of blanks, and the lines
must still be turned into the offset.  An answer that is its cell XOR a flip shared by
its block is as cheap to read as a code gets: one flip takes 3.97 a row at best, 10.2%
with 40 characters left for the second load, and a flip a row and a column of 4 x 4
takes 3.83, 13% with 640 left for two loads of at least 330 (2026-12-25).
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

- **Once, for fixed pieces:** Malbolge's 17-input decoder glyphs (8 a cell).
- **A constant or offset a table:** Collatz Multiverse's quotient cells (354 to
  58,738 at n=12; digits in one base try nothing, but random tables are 8% longer
  at n=8 and 10 and 18% at 12), SendStuff's modulus (9), Blindfolded Arithmetic's
  first code (5), SLOW ACV MAMMALIAN's `SEED` counts (8 to 256), Taglate's ASCII
  seed (one pass over the characters makes it 25% longer, 2.4 times at worst).
- **Walks and padding:** ZTOALC L's walks and loop pairs (90,928 at n=12) and
  its coprime step (73), ROTfuck's pads (4 fixed pairs), Malbolge's lookup phase, Line's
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
