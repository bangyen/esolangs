# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Counting-gap size work

Worst of three random tables' size over a counting floor, n=12 / n=14 / a row added
between them (the growth in size over the growth in the floor: fixed overhead drops
out, so this is what a better table layout can lower; a change of route between n=12
and n=14 distorts it). Alphabet: the floor `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), A the alphabet the generator
emits; 2D languages and images count area. Syntax: `max(T / log2(A), T / C)`, C the
bits a character a valid program can carry, only where a script in
`notes/counting/grammar/` counts every program that could compute the table (it may
overcount, never leave one out) and an audit found it sound (2026-12-26,
`notes/size-fresh-eyes/floors/`). Measured 2026-12-26 with `notes/counting/gap_area.py`
on the top 26 of 2026-12-25 (106 generators, median 3.8 at n=12), and in size round 4
on the 10 largest of the other 82 (`notes/size-round-4/`, after its builds), and in size
round 5 on eight more (`notes/size-round-5/`, after its builds), and in size round 6 on
ten more (`notes/size-round-6/`, after its builds), and in size round 7 on nine more
(`notes/size-round-7/`, after its builds), and in size round 8 on eight more
(`notes/size-round-8/`, after its builds), and in size rounds 9 to 11 on 24
more (`notes/size-round-11/gap.jsonl`, after their builds), and again on all of them
from size round 12 (`notes/size-round-12/gap_all.jsonl`, its three builds' rows after them, and size round 13's three and size round 14's 2D-Reverse, size round 15's three, size round 16's six, size round 17's five, size round 18's six, size round 19's seven, size round 20's three and size round 21's Collatz Multiverse likewise, its n=12 and n=14 rows unchanged, and size round 22's three and size round 23's four and size round 24's three, alphabet columns only; size round 31 measured twelve again on main 0649c76ab after the 2026-12-30 cleanups, `notes/round-31/gap.jsonl`, the syntax columns scaled by size), ranked by the syntax gap where there is one:

| Language | Alphabet | Syntax | Floor |
| --- | --- | --- | --- |
| Line | 1,081 / 995 / 966 | | |
| COD | 149 / 144 / 143 | 130 / 126 / 124 | `cod.py`, `cod_check.py` |
| Trill Gag | 112 / 97 / 92 | | |
| Clockwise | 17.8 / 15.0 / 14.0 | | |
| Collatz Multiverse | 13.5 / 9.3 / 7.9 | | |
| cheeseburger | 7.8 / 5.6 / 4.9 | | |
| StackFlow | 9.1 / 6.1 / 5.1 | | |
| Backstroke | 7.8 / 7.0 / 6.7 | | |
| Markont | 69.3 / 74.3 / 76.0 | 66.2 / 70.8 / 72.1 | `markont.v2.py`, `markont_check.v2.py` |
| Vines | 31.2 / 28.8 / 28.0 | 28.0 / 25.2 / 24.6 | `vines.py`, `vines_check.py`; the one memory of 2026-12-31, its syntax column scaled by area (3.84 / 4.51 / 4.82 times) |
| Malbolge | 7.0 / 5.4 / 4.9 | | |
| OwO | 8.5 / 7.6 / 7.4 | 6.9 / 6.2 / 6.0 | `owo.py` |
| artppeice | 6.5 / 3.8 / 2.9 | | |
| Tubes | 6.4 / 5.7 / 5.3 | | |
| Suffolk | 8.3 / 7.7 / 7.5 | 6.22 / 5.64 / 5.45 | `suffolk.v2.py`, `suffolk_check.v2.py` |
| Circuit Diagram | 6.2 / 3.9 / 3.2 | | |
| 2D-Reverse | 5.7 / 4.7 / 4.4 | | |
| IRC trench | 3.6 / 3.5 / 3.5 | | |
| Bifunge | 9.3 / 7.7 / 7.2 | 5.9 / 4.9 / 4.5 | `bifunge.py`: one bit a cell |
| BrainIf | 21.1 / 16.7 / 15.3 | 5.8 / 4.9 / 4.5 | `brainif.py`, `brainif_check.py` |
| Quassaunt | 5.3 / 2.1 / 1.0 | | |
| Back | 6.4 / 5.4 / 5.1 | | |
| bit~ | 5.3 / 4.9 / 4.7 | | |
| Vertical bar | 7.4 / 6.5 / 6.2 | | before the two-row routes alone (2026-12-31), about 4.7 times the area at n=12 |
| REFRACTRAN | 5.0 / 4.1 / 3.7 | | |
| Caballo | 4.8 / 4.7 / 4.6 | | |
| LaserFuck | 4.9 / 4.1 / 3.8 | | |
| Monotonic Boolfuck | 4.8 / 4.5 / 4.4 | | |
| Lorry | 4.7 / 3.7 / 3.4 | | |
| Boolfuck | 4.4 / 4.3 / 4.2 | | |
| im a queue | 4.8 / 4.6 / 4.6 | | |
| Emblema | 5.0 / 3.7 / 3.3 | | |
| B-tapemark | 14.1 / 9.1 / 7.4 | | |
| Bitwise Cyclic Tag | 4.3 / 4.2 / 4.1 | | |
| 67tag | 4.1 / 3.5 / 3.3 | | |
| Container | 4.3 / 3.2 / 2.8 | | |
| Turing Code | 4.3 / 3.6 / 2.9 | | |
| A Painter Ant | 4.7 / 4.0 / 3.8 | | |
| 3x | 3.4 / 3.2 / 3.2 | | |
| EGL | 4.2 / 3.8 / 3.7 | | |
| Qrain | 3.7 / 3.3 / 3.2 | | |
| 6-5 | 3.9 / 3.6 / 3.5 | | |
| Smallfuck | 10.2 / 8.1 / 7.0 | | |
| INTERCAL | 4.0 / 3.8 / 3.7 | | |
| SLOW ACV MAMMALIAN | 31.2 / 30.5 / 30.2 | 3.3 / 3.2 / 3.2 | `slow_acv.py`, `slow_acv_check.py` |
| Blindfolded Arithmetic | 9.0 / 8.8 / 8.7 | 3.83 / 3.71 / 3.67 | `blindfolded.v2.py`, `blindfolded_check.v2.py` |
| BFStack | 3.6 / 3.2 / 3.1 | | |
| Piet | 3.8 / 3.8 / 3.7 | | |
| ROTfuck | 3.6 / 3.4 / 3.3 | | |
| Minsky Swap | 3.7 / 2.8 / 2.4 | | |
| Forbin | 3.6 / 3.0 / 2.7 | | |
| oBrainfuck | 3.5 / 3.3 / 3.2 | | |
| Nandypants | 3.4 / 2.9 / 2.8 | | |
| Unlambda | 3.5 / 3.2 / 3.0 | | |
| !dragon!eater!67!loves!eating!children! | 3.1 / 3.0 / 3.0 | | |
| Jumpless Language | 3.4 / 2.8 / 2.6 | | |
| moar cheese :3 | 3.3 / 2.5 / 2.2 | | |
| 1 + i | 2.8 / 2.7 / 2.7 | | |
| brainfuck | 3.2 / 3.1 / 3.1 | | |
| Trml | 3.1 / 2.3 / 2.0 | | |
| Stisp | 3.5 / 2.6 / 2.3 | | |
| FRACTRAN | 2.7 / 2.3 / 2.2 | | |
| _@/" | 3.1 / 2.4 / 2.3 | | |
| Retrograde | 3.0 / 2.8 / 2.7 | | |
| Bruijndejx | 2.3 / 2.1 / 2.0 | | |
| Flipscript | 2.9 / 2.4 / 2.3 | | |
| Underload | 2.9 / 2.7 / 2.7 | | |
| Cyclic tag | 2.6 / 2.5 / 2.4 | | |
| SendStuff | 2.8 / 2.1 / 1.8 | | |
| Eval | 2.7 / 2.7 / 2.6 | | |
| Smu | 2.6 / 1.9 / 1.7 | | |
| Unsquare | 2.3 / 2.3 / 2.2 | | |
| Shakespeare | 20.0 / 16.1 / 14.9 | 2.3 / 1.9 / 1.8 | `shakespeare.py`, `shakespeare_check.py` |
| Bitdeque | 9.5 / 7.2 / 6.5 | 2.33 / 1.93 / 1.76 | `bitdeque.v2.py`, `bitdeque_check.v2.py` |
| Decleq | 1.7 / 1.4 / 1.3 | | |
| Combientièm | 2.0 / 1.6 / 1.5 | | |
| FALSE | 2.2 / 2.1 / 2.0 | | |
| Kiss | 2.1 / 2.0 / 2.0 | | |
| Pilas | 2.1 / 1.8 / 1.7 | | |
| CreativeScript v2 | 2.1 / 1.6 / 1.5 | | |
| /// | 2.0 / 1.3 / 1.1 | | |
| Sonata | 2.0 / 1.3 / 1.1 | | |
| Inject | 2.0 / 1.4 / 1.2 | | |
| Globe | 1.7 / 1.3 / 1.1 | | |
| Bleh | 1.6 / 1.2 / 1.1 | | |
| Thue | 1.8 / 1.3 / 1.1 | | |
| Very logical esolang | 1.8 / 1.7 / 1.7 | | |
| Hot | 1.8 / 1.5 / 1.4 | | |
| Whitespace | 1.6 / 1.6 / 1.6 | | |
| Chicken | 13.6 / 11.7 / 11.0 | 1.5 / 1.3 / 1.2 | `chicken.py`, `chicken_check.py` |
| S*bleq | 1.4 / 1.3 / 1.2 | | |
| Subleq | 1.4 / 1.3 / 1.2 | | |
| Circlefuck | 1.4 / 1.1 / 1.1 | | |

Trill Gag (admitted 2026-12-28, not in the measurements above): its table holds one
entry in 12 cells. Its two answer cycles read the other even classes and the walk's
weights read every odd cell. At period 12 no pattern leaves two classes free; periods
18 to 30 leave two or three, but each answers at one read phase only, and entries in
different classes are read at different phases (notes/trill-gag-density/, the shipped
pattern found again as the control). Ranking each row's 1s in colex order, within lanes by the count's parity
(2026-12-28), makes the table exactly T entries, the floor of this one-entry-in-12
layout (notes/size-round-28/trill_gag/). Halving the size needs answer cycles that skip the table.

The syntax floors: SLOW ACV MAMMALIAN, a string of its ten words one blank apart
(0.434 bits a character); Shakespeare, a play in its shortest words, no value
overwritten unread, two on stage (0.67 at most); Chicken, a line of k words is 8k
characters; COD, local rules of a reached corridor counted on worst-case strips;
BrainIf, `if V CMD` lines with V 0 to 255 and gotos past the end merged; Bifunge, a
character's parity alone; OwO, a stretch between jumps as one clamp function a cell;
Vines, paths that do not depend on values, unreached cells blank; Blindfolded
Arithmetic, statements by effect up to swapping independent neighbours (1.50 bits a
character); Bitdeque, tokens at their shortest spelling, a GOTO by its target clamped
past the end; Suffolk, a run cut at its (n+1)-th `,`, dead dots deleted; Markont,
tokens rejoined canonically, each charged its length (v2 scripts, sound by an
exhaustive check at small lengths with controls caught, `notes/floor-repair/`). Chicken's and
BrainIf's floors are one less than their scripts', which charge a last newline the
parser does not need. Kept on the alphabet floor: Line (drawings whose strokes touch
go uncounted), Clockwise (its count is the alphabet's), Collatz Multiverse (0.93x, below
it), and StackFlow, whose script the audit found unsound (rules named 0, 1 or `$` keep
their names, an unchecked allowance) and whose v2's claim that one encoding fixes every
row is checked on samples only.

Quassaunt's programs are no longer than before: since a character may name eight rows
(2026-12-25) they use 306 characters, not 50, which lowers its floor and puts it here
from 3.9. Line, COD, SLOW ACV MAMMALIAN and Clockwise are priced out below. Line: the
20-pixel unit is fixed (the wiki's two examples read no ops at unit 8, which would
draw 79% smaller, notes/gap-reattempt/line/). The table takes some 900 pixels a
row since its strands are cut to stand close (2026-12-25, notes/line-strands/); the
best code on `+`, `-`, `<` and `>` in strands up to 112 rows high needs about 510
a bit, on `+` and `<` 650. Under the same cuts a step a row, `+` for a 1 and `<`
for a 0, saves 6% of the table at this height and 11% in strands half as high, and
its reader has to count the ones before a row; the table's zero runs, a unit a row
and read by one count of the row, ship where their walk stays under 4M steps
(2026-12-29, random n=8 0.804 and n=10 0.787, `[ablations.gap_table]`); signed entries cost 2% to 19% more
(with all 12 axis op pairs joined; 9% to 27% was with four). A look for more rows a cell found
nothing to build (2026-12-25): a strand run several times stores no more, since the
drawing still holds one bit a row, and no reader that counts ones is known. Four
directions priced 2026-12-26 (notes/line-cross/, notes/line-ideas/): four-way crossings in
the tape table 0.931 at n=12 (corner clear zones); a spine tree with merged prints 6.7-24.5
(fork cost); strand packing 0.95-0.97, as strands with different counts of 1s lean
differently; joining all 12 axis op pairs 0.995 at best. Strands on diagonal headings reach
0.70-0.75 on random tables but are out: the page says ops "work in every 4 directions",
and the route steers the extractor with 16 px off-unit legs. Against grammar
floors StackFlow is 2.4 (2026-12-20) and BrainIf 5.8.
Of 24 languages closed as "nothing clears", 14 had a saving when looked at again on
2026-12-25, so a price below holds for the constructions it names, not for the language.
Caballo: 85% of a random n=12 program is the table, a character a row, and text
without brackets approaches one bit a character (`notes/caballo-data/price.py`). The
swaps, the forks or all the rest for free would save 5.5%, 3.6% or 5.5% (2026-12-25).
Bitdeque: 84% of a random n=12 program is the jumps of the eight-row words, 13
characters each, which land in their own run since 2026-12-25 (0.85 at n=10). From n=13
a word holds ten rows since 2026-12-26: seven inputs are counted and popped in tens, 0.882
on the random tables at n=14 and 0.968 on one at n=13. At n=14 91% is still the jumps, 13 or 14
characters each, and 4% the zeros the counted inputs inject. At n=12 nine rows price at
0.95 and ten have too few places to land on.
BrainIf: 62% of a random n=12 program is the jumps, 13 characters for four rows, 12%
the lines that pick a group and 12% the words (`notes/brainif-data/`). A jump lands
with the kept value still in the cell, so a word needs a line for each value: words of
eight rows would take 2,048. A second value at its least cost saves 6.5% (2026-12-25).
Counting only the values that reach a word, eight-row jumps and words take 18,971
characters to 11,280 for today's jumps at n=12 and 52,001 to 42,921 at n=14 (2026-12-25).
IEBEL: a load holds
twelve rows since 2026-12-25, eight in its value and four in the jump it takes when
its register was marked (notes/iebel-jumps/). Eight in the jump would take 256
lines to land on, 1,792 characters of some 5,000 at n=12. Through n=10 eight rows a
load with no jump after a bank are shorter (0.85 at n=8).
Monotonic Boolfuck: a
word has had no blank cells since 2026-12-25, 1.5 characters a row, and no word
at one character a 0 and two a 1 goes below 1.44 (notes/mono-shift/). Since 2026-12-26 the
tree reads the first inputs and the last walk right over blank cells, with no ruler set
or walked back (0.892 at n=8, 0.956 at n=12).
Tubes: the table is junctions in the code since 2026-12-25, two rows a cell. The margin
round it is 23% of the area at n=12 and 57% at n=8, where 10% off takes three lines; the
start's row and the right-hand column are two, 0.92, and no third is known. The lanes
between junctions cannot hold answers, as a character that turns one pointer aside turns
those that pass through too.
2D-Reverse: at n=12 the table is 80% of the area. Rows all as long as their mean, 146.5
to the longest's 160, would save 8%, and three rows a cell 7% of the table before a larger
decoder. A line wider than the drawing folds into bands since 2026-12-26 (0.774 at n=8,
0.839 at n=10, 0.995 at n=12).
Malbolge: the code has run around the table since 2026-12-25, 0.69 at n=14 and 0.55 at
n=13; a random n=12 stays, its table's last cell being the end. Three rows a cell would
need the eight characters of every cell to lead to eight places, and eight does not
divide the 94 characters.
Suffolk: seven counters have moved the two levels since 2026-12-25, 0.884 of the
size at random n=12 and 0.878 at n=14. Their moves follow a rule; the best set a
random search found was 0.879 at n=12 (notes/suffolk-counters). A cell gains at
most 1 a write, so no literal holds many rows.
The countdown is 7% to 7.5% of the program from n=12 on, a character a row group, and a first pass
with cell 1 still zero would raise it for nothing: that is all it saves, as the inputs
of the second pass then cost two characters a unit (2026-12-25).
Priced together at random n=12 (2026-12-25, notes/ranks-16-25/).  bit~: blocks of
sixteen rows are 1.03 of the eight shipped, as folding one outgrows the sentinel it
saves.  cheeseburger: 83% is table entries, each two bare lines for eight rows;
sixteen would need 65,536 windows. Tubes: a junction is left by one side, single or
double, so two rows are all it can tell. Back: 76% is cells of two rows, and lines
all as long as their mean would save 7%. Backstroke: 78% is blocks, 64 rows in two
orders of 16 indices; an index of 256 for eight times the rows makes its routers'
lists longer than the program. StackFlow: a symbol is four rows in four characters,
its shortest; one of eight needs up to 256 rules of 27 to 42 characters.
Looked at again on 2026-12-25 (notes/siege/gaps-8d8c/), at n=12 and 14.  cheeseburger:
`~a b` writes only through b's pointer and nothing writes and steps, so a cell is `+4` and
`~k 4`, 7 characters and 2.2 digits for 5.6 rows (81% at n=12, 91% at n=14); windows
renumbered by use save 1%. StackFlow: 90% at n=14 is 4,097 symbols. Six rows a symbol
need a gate that pops the table every sixth token of a count of all the inputs, and a rule
a kind pushing its 1s onto six stacks: 64 rules of about 62 characters and some 840 for
the gate and the stacks against 5,460 saved, 3.6% at n=14 and a loss at n=12; five
rows 6.5% at best. Backstroke: a list names each
of 1 to 2L+1 once, so a block is 92 characters for 64 rows (91% at n=12, 98% at n=14)
whatever its bijections; L = 256 is 1.05 rows a character for 0.70, but each of the c
routers' six lists is 1,944 characters.  artppeice: a word of four rows is 2 characters, 43%
of n=12 and 72% of n=14; every line opens with a 9-character timestamp (24% at n=12), and
words of eight rows need 256 kinds with a decoder line or more each, against 4,096 saved
at n=14. Circuit Diagram: 76% at n=12 and 87% at n=14 is lines of letters; blocks of one
to five bits race already, 0.4 characters a bit, and six bits need two-letter names, 0.5.
bit~: 88% at n=12 and 95% at n=14 is the tape, a `>` a cell and a `~` a 1, 1.675 a row;
a polarity flag a block of eight leaves 2.9 ones of 4 but costs 1.5 or more, 12.4 a block
against 12.
Three more, judged at the best of n=8, 10, 12 and 14 (2026-12-25, notes/best-size-6f/).
!dragon!eater!67!loves!eating!children!: chunks of 32 or 128 items are longer than the
64 shipped, and edits free to run sixteen items ahead are 0.957 at n=14, 0.99 at 8 and
10. Container: 64% is a line for 32 rows, 26% the two lists of powers that strip the
word and mark the row; the shipped word is the best size at n=8, 10 and 12, and words
of 64 rows are 0.97 at n=14. Whitespace: 97% is one binary number, and at n=8, where
it is least, only 96 of 357 characters are anything else.

Size round 3 (2026-12-26, notes/size-round-3/), ideas that do not clear, random geomeans
at n=8 / 10 / 12 unless named. Vines: a pair's prelude padded to its own climb, not the
longest, 0.89999986 / 0.954 / 0.967, but with it on, climbs down past a digit saves only
0.911 and fails its bar, and without that route it nets 0.988 (patch in
notes/size-round-3/vines/); digits sown right 1.000 / 1.068 / 1.102; ground pairs side by
side 0.989 / 1.000. OwO: cells mod 3 hold 1.5 bits but are 0.886 at n=12 with
the decoder free; mod 5 or 6 fall faster; the height raised in both passes 0.958 / 0.938 /
0.925 at most; cells 5 and 6 as data give 12 rows a lap, not a power of two. Back: the
chunk route at m0-2..m0+2 0.990 / 0.982 / 0.976; codes for two chunk cells are 2.5
characters a cell, as now; a polarity a row 1% to 2%; two columns a tree level 2.6% at
most. Tubes: the start row and outer column 0.920 / 0.952 / 0.973, with a bottom row 0.928
at n=10; one climb side's detour shared with its down column cannot be built (a 0 entering
from the right always goes down); the ◉ lane row and a pass-on-0 descent cannot go.
Circuit Diagram: a function cannot take no input, and a second set of 16 sources is 1.07
at n=12; step and choice in 11 columns 0.896 at n=8 before the rows they add; the choice
inlined 0.97; 5- and 6-bit letters 0.99 at n=14. Quassaunt: (high, within) raced 0.955 /
1.000; `%%Evaluate` for `%%Evaluatereplace` 0.989 / 0.992 / 0.995; both 0.945 / 0.992;
names and items trimmed about 0.93 at n=8 at best.  artppeice: four-entry words without
renames save 0.8% at n=12 only.  bit~: printing in place with the group slots kept 0.937 /
0.958 / 0.987; (low, group bits) raced 0.976 / 1.000.
Size round 4 (2026-12-26, notes/size-round-4/), the 10 largest gaps of the 82 generators
not above: 67tag, Monotonic Boolfuck, Lorry, BFStack, Vertical bar and LaserFuck built
(a next-zero tree whose leaves chain, 0.425 at n=12; the tree first and a rail of blank cells, 0.892
at n=8; the tank counting the stock passes, 0.883 at n=8; a code for two rows, 0.744 at
n=14; plain pages with banded detours, 0.815 at n=8;
odd chunks back on the row above and a run code ranked for each table, 0.872 on the 12), Boolfuck's base two and one
characters shorter a node and a read (steps 574 -> 172 on div3 n=12). Ideas that do not
clear, random geomeans at n=8 / 10 / 12 / 14 unless named. Caballo: segments folded by
the low inputs, the constant after the fold, gaps coded mod 3 to 6 and five smaller
changes, 0.908 / 0.961 / 0.988 / 0.996, the 12 tables 0.905; the walk's last `pq` and the
summed lookup's pops 0.987 and 0.989 on the 12; all together 0.883 on the 12, none alone.
A dense table cannot go below a character a row: values are read only by counting them
down. REFRACTRAN: primes ranked by use 0.961 / 0.955 / 0.973 / 0.931 (the 12 tables
0.976); with a free pattern a group 0.951 / 0.941 / 0.941 / 0.923; a prime in the root
and every decoder numerator so the last scan leaves backward, with the ranking, cuts 14
of 36 benchmark programs' steps to 0.82-0.83 but 0.929 by geomean, under the speed bar
(patch notes/size-round-4/refractran/). im a queue: a two-cell marker whose windows tile
the table, no line-up zeros, 0.996 / 0.950 / 0.922 / 0.906, the 12 tables 0.981; every
split of the rows of words raced 1.000 / 1.000 / 0.971 / 0.945. Boolfuck: no size idea
reaches 0.92 at any n even with a 1.34-a-row table and a free decoder; a branch depth of
(m-2)//2 to m=8 steps 0.897 but a piecewise rule. Monotonic Boolfuck: a polarity flag a
leaf 1%, leaves ended at their last 1 under 1%. BFStack: codes of two rows without 0
about 0.91 of the payload; zero-allowed codes of four rows 1.25 a row, worse. Lorry: a
digit modulus of 6 to 8 at most 8% of the trips; chunk widths and stock units past 8
change nothing. Vertical bar: defaults a cell shared by the pages 4.5% at n=12, the best
3-cell mark code 3%, any straight run of marks about 0.90 with the decoder free at n=12.
67tag: the run-tree with relay exits 0.60 to 0.64.
Size round 5 (2026-12-27, notes/size-round-5/): Emblema, Container, A Painter Ant,
Dimensional, 6-5, Bitwise Cyclic Tag and Markont built (the first input read before the
`+`, steps 0.874; the reader alternating itself, 0.947 on the 12; the walls under A, 0.880
at n=8; every input read before the bytes are painted, 0.846 at n=8; nine merges and three
tests for twelve keys, 0.887 at n=8; blocks read modulo B, 0.898 at n=10; halting with no
block active, 0.899 at n=8). Ideas that do not clear, random geomeans at n=8 / 10 / 12 / 14
unless named. Vines: a second slant feeding the writer pairs 0.915 / 0.968 / 0.987, the
12 tables 0.963; writer pairs on the ground 0.978 / 1.000 / 0.997; every pair two rows
above its own columns, stems free, 0.850 / 0.887 / 0.929, but the input fold and the digit
vines block every middle stem; a feed carrying the pointer needs straight segments, some
k^2/2 rows. B-tapemark: the stack in up to 8 columns 0.979 / 0.974 / 0.978 / 0.995, the 12
tables 0.989; columns above the table 0.975 at n=12; climbs writing on their return lanes,
12 mirror writes a stage, 0.921 at n=14 and 0.923 at n=12 with today's seven legs (0.875 at
n=14 with eight, the other branch carried outside). Emblema: three held inputs take 3,514
characters or more at n=12 to 3,186. Container: no sign and a digit fewer a line 0.947 at
best at n=12, no threshold list at all 0.898, which no construction reaches. Markont 0.972
and Bitwise Cyclic Tag 0.949 on the 12.
Size round 6 (2026-12-27, notes/size-round-6/): !dragon!eater!67!loves!eating!children!
built (item inputs rotate the queue, chunks start filled, 0.861 at n=8), ROTfuck built (up
to seven inputs summed into one byte beside two rows a cell, digits of five gone, 0.862 at
n=8 and 0.833 at n=10; an eighth index input was 0.853 at n=12 but made steps grow 2.17x an
input). Ideas that do not clear, decoder free unless
named. Turing Code: 4-row halves written as 4-row blocks, so the 2-row level and its rules
go, 0.931 at n=10, its best. 3x: all overhead free is 0.909 on the 12 and 0.933 at n=12; a
counted outer loop for the guards is longer once its keys are real, about 0.95 at n=8.
Qrain: three rows a leaf 0.980 / 0.973 / 0.970 / 0.968; with every clear free too 0.812 at
n=8 only, and no clear of the queues it needs is under 11 characters, about 0.92 built.
EGL: k rows in c stacked cells, travel solved exactly, 0.806 codes a row at best against
0.87 now, 0.929 at n=12. Smallfuck: two rows a `<`, the answer cell holding an input and
four ops on it, 0.931 at n=8. INTERCAL: shorter masks 0.955 at n=8; with bare right operands
0.890 at n=8, but those rest on the interpreter's right-grouping decision (183f6ead7), not
the page. Piet: entries of a variable number of rows over a prefix code, repeats and t±1, 2t,
t*t of the last entry cheap, 0.794 codels a row against 0.785 needed at n=12 before any
decoder.
Size round 7 (2026-12-27, notes/size-round-7/): Stisp built (one indexer selects at every
level, lists of 2**7, 0.899 at n=12), moar cheese :3 built (each input a bare call before
its pass, the first between the table's halves, 0.883 at n=8, steps 0.795), Forbin built
(masks of equal halves are their half, a complement !name, 0.853 at n=8), Nandypants built
(banks scan in from the row's end, steps 0.835 on the 12), Jumpless Language's second
window at its last place (no bar: nothing longer, 0.980 at n=12). Ideas that do not clear,
decoder free unless named. Minsky Swap: the answer superstring at its floor with the
frequent texts on the cheapest jump targets, both at once, 0.923 at n=12. Unlambda: an element of eight
rows, every test of up to six leaves, splits the elements of five characters or fewer
into 104 classes of 256, 0.927 at n=8. Jumpless Language: a line holds 32 rows (2^34 hops
for a third window), so Move and ten digits leave 0.978 at n=12. oBrainfuck: a run-length
table, a 1 and the zeros after it as a signed cell, 0.842 at n=8 with a decoder of up to
160 characters; its flowchart is about 85 straight, but a `[` pairs with the same-numbered
`]`, so loops cross and never nest, and no layout of it was found with up to two relays
(open: one loop doing a step a pass).
Size round 8 (2026-12-27, notes/size-round-8/): Eval built (an entry equal to the one
before it is `^`, no bar: nothing longer, 0.917 at n=14), Retrograde built (the turned pass
bounces forward to the slot, no walk back, 0.897 at n=8). Ideas that do not clear, decoder
free unless named. brainfuck: a run-length table, zigzag runs of zeros, blocks padded to a
fixed stride, 0.886 at n=10 before a decoder of some 100 characters; unpadded 0.839 at n=12
carries a counter of several bytes, past linear steps. Trml: nodes over three or four bits
above the one-bit levels, 0.946 at n=12; dropping node letters rests on shortest binding, a
Decision. FRACTRAN: every packed word a one-digit prime, 0.927 at n=14. _@/": eight or
sixteen letter rows, 0.926 at n=12 (0.754 at n=14); the letters route itself rests on `'`
run through `\` skipping a cell, which the page does not state (3.18x without it at n=12).
Bruijndejx: an ideal dictionary code on the list stream, 0.908 at n=8 with digit/name pairs;
drops of three steps 0.909 in steps. 1 + i: a value of eight rows, its bits the binary digits
of arg G(x), 0.925 at n=10. oBrainfuck: the run-length decoder has some 158 characters
under 0.900 at n=8; no layout of copy, race, clear and shift with up to eight relays, nor
of "k zeros then a 1" with known-value jumps (2,073 nodes, exhaustive): a flat `[X]` needs
equal counts of `[` and `]` before it, so each inner loop needs a second test. A hand-built
chain `[A1[A2..[An]B1]..]Bn` leaves only by its last stage, so every pass runs every stage:
five modes each need a trigger cell, a row step two stages and a second head lane, and a
fired mode must park the head on zero cells, some 160-190 characters sketched, not run.
Size round 9 (2026-12-27, notes/size-round-9/): Flipscript built (a word a line, num
T(k)=word, read as T(Y), 0.806 at random n=8), Smu built (a four-row tree is two
two-row macros, the most used named shortest, 0.826 at n=10), SendStuff built (from
seven used inputs a letter names each place, no bar: nothing longer), Unsquare built
(heavy pops by a counter, no read branches, 0.882 at n=10; steps sqrt T to T), Decleq
built (words of sixteen rows held as numbers and counted down in chunks of 2**r replace
the de Bruijn cycle words, 0.749 at n=12). Ideas that do not clear, decoder free unless
named. Cyclic tag: the blocks route with one marker, the fewest pads, no trailing 0 and
the shortest empty run, 0.952 at n=8; an answer bit still costs a character. Pilas:
every digit 1 to 9 at log2 9 bits, 0.869 at n=8, but past three answers a digit needs
radix blocks and division, which the page lacks; at three bits 0.883. Combientièm: a
third macro for Mb, 0.991 on the 12 tables; a counter digit with one named state, 0.962
at n=8; an eight-row symbol costs some 11 characters to define. Underload: three rows a
command at 0.625 characters a row would be 0.844 at n=12, but *~ and ^~ find no markers
(every Z and B up to four atoms), and without them it is 0.948. Kiss: entries
Tunstall-coded as K, S and 11xy, 0.875 characters a bit, built with a 308-character
expander: 0.903 at n=14, 0.978 at n=12.
Size round 10 (2026-12-27, notes/size-round-10/): Bleh built (a literal character holds
seven answers, from U+00C0 for a seventh 1, raced with six, 0.887 at n=14), FALSE built
(eight rows are one 'c literal, picked through conditionals, 0.663 at n=8), Very
logical esolang built (B is O C G C, four atoms against the page's six, 0.811 on the 12
tables). Ideas that do not clear, decoder free unless named. ///: entries qA and qB as
A and B, 0.911 on the 12 tables; the plain swap makes greater at n=11 longer (348 to
358), and racing the two namings is a route. Hot: a stored atom has seven behaviours,
so a list takes at least T/2.81 characters, 0.885 at n=14 and 1.000 at n=8 and 10.
Inject: at n=12 the data, seven rows a symbol, is 848 of 952 characters; 24 off every
program would be needed (0.892 on the 12 tables), and the best lever, dropping the
first and halving in one rewrite, saves about 10 and rests on regex behaviour the page
does not state. CreativeScript v2: one-letter names and 2-x again, 0.930 at n=8, 0.933
on the 12 tables. Sonata: with no back-references each symbol of 2^k pays its own
9-character rule, 0.932 at n=10 at best. Thue: one rule a distinct block with every
dictionary level paid, 1.000 at n=8 to 12 and 0.972 on the 12 tables: the pair and
k-block packing sits at the dictionary optimum. Globe: five-row symbols are the optimum
of 4096/k + 2^k(k+5); deleting the T check outright, which termination needs, gives
0.899 at n=8.
Size round 11 (2026-12-27, notes/size-round-11/): nothing clears, and no other
generator lacks a gap row or a round. Whitespace: a number is binary digits, 97% of a
program, so about 0.99 on random tables; summed weighted steps and walked moves through
shared bodies, decoders paid, 0.911 on the 12 tables (greater and palindrome alone
shrink by a quarter or more, 0.64 to 0.73). S*bleq: the whole table as one decimal
literal, the shipped decoder free, 0.902 at n=14 and 0.989 on the 12 tables. Subleq:
the same with the decoder's constants free, 0.888 at n=12 and 0.896 at n=14; building
2^(T-1) costs about 30 more (about 0.907 at n=12). Circlefuck: every tail character at
log2 94 bits, decoder free, 0.921 at n=14 and 0.963 on the 12 tables; bare characters
stop at the 94 printable ones.
Size round 12 (2026-12-27, a second pass, notes/size-round-12/): the ten largest n=12
alphabet gaps again; three clear. 67tag: the tree reads n-k inputs and each leaf
points into one shared run of answers (de Bruijn or overlapped sub-tables), 0.264 at
n=12 (cf3cdbd15). Clockwise: quads, a countdown entry for four answers read by a one-row
router a lane, 0.851 at n=14 (bbf7b0ad1). SLOW ACV MAMMALIAN: three jumps place the high
inputs' blocks from one shared pool, 0.830 at n=12 (5a1fa3d51). Not clearing, decoders
free unless said: Bitdeque, every command a landing place, 0.81 at n=12, but a GOTO
landed on is taken (the page), so pops only, 0.883 jumps free. Chicken: block prefix codes
of 3 to 8 rows, 3.26 chars a row at best against 3.15 needed with a 300-char decoder.
Blindfolded Arithmetic: every statement is the 6-char minimum; a fused negate is exactly
1.000, free high bits 0.998. Shakespeare: one token a push, names 43 chars at best,
0.971 at 6 rows a push. Collatz Multiverse: `]x+` unspaced, 0.974 at n=8, rests on the
unspaced reading the interpreter's Decision rejects; with one read loop 0.906. BrainIf:
every split raced is the shipped one (1.000); a K-way word dispatch costs K lines. OwO:
the output's 48 built free 0.831 at n=8, no cell holds it at X-1 for every index; reads
without their 48s 0.795, but each input needs a zero test, 0.974. Clockwise's other two
angles: eighths, pitch 4 forced, 0.911 perfect packing; a placement rule, the lane band
at a perfect 1.000x of 3P is 0.905 at n=12 and 0.898 at n=14, the beam's 1.075x 0.969.
Size round 13 (2026-12-27, notes/size-round-13/ in the pricing worktree): the next ten
n=12 alphabet gaps; three clear. cheeseburger: the window blocks in use overlapped into
one run, 0.860 on the 12 tables (4f936169c). StackFlow: six rows a symbol from n=12,
0.860 at n=14 (df4220969; its alphabet grew, 48 to 85, so the gap row rose at n=12).
IRC trench: pair cells, blank 0, `~` 1, `1` x, `0` not x, through a frozen 15-cell
decoder that reads x once, 0.771 at n=12 and 0.756 at n=14 (853689314; a `?` cell
leaves input unread). Not clearing: artppeice 0.911; Suffolk 0.978; Bifunge 0.975;
Vines, a perfect code 0.858 at n=10 but a real one 4.8%; Backstroke, 0.865 needs a
three-way bijection search; Malbolge, a 0.833 layout gives 12 residues three targets;
Tubes 0.920, and a lead: stacked junctions bound 0.843, not priced.
Size round 14 (2026-12-27, notes/size-round-14/): the next ten; two clear. 2D-Reverse:
a memory-1 cell holds two answer pairs, `C` turns pair A vertical, so one cell answers
four rows, 0.851 at n=14 (7f3f28abf). LaserFuck: inputs summed by one ring into an
accumulator instead of ~49 `-` a '0', then a nested ring walks a table, 0.747 on the 12
tables (514dde13e). Not clearing: Circuit Diagram 0.906; Quassaunt 1.000 (an inline t4
0.978); REFRACTRAN 0.900, not buildable; bit~, entropy ceiling 0.909; Vertical bar,
marked pages with the header folded to their width, built, 0.914 at n=10; Caballo, a split
on any input j<=9, 0.977; Back, 0.93 at best, codes over several cells are no shorter,
one cell for four rows reaches 6 of 16 patterns; Monotonic Boolfuck, 0.900 with the walk
back free; dropping the `1` before the padding commas is 0.986 but rests on byte packing,
an interpreter Decision.
Size round 15 (2026-12-27, notes/size-round-15/): the next ten; three clear. Qrain:
every word cell prefilled with 100 so a leaf may use `-` too, one cell for the 4 rows of the
last two inputs, 0.806 at n=14 (371fb44e5). Boolfuck: swim, the inputs one binary counter
and one loop carrying each table cell into a hole, 0.881 at n=10 (7c3c11b74; execution and
workspace now T log T). 3x: one character a row, a run of ones one entry on a chain
w(k+1) = 3w(k) + 3, walked to the row, 0.799 at n=12 (f0a1e20aa). Not clearing: IEBEL,
0.94 built, one-digit bank registers run out at ten; Bitwise Cyclic Tag, a doubling cascade
of 1s 0.897 at n=8 only with its phases free; Lorry, 0.95, a depot's +-1 a character caps a
digit's bits; Container, no threshold list 0.916; Turing Code, boustrophedon sweeps cut steps
to 0.751 but lengthen every lookup program; im a queue, a shared answer run 0.939 with free
pointers; B-tapemark, ruler jumps built, 1.06 to 1.11 against shipped.
Size round 16 (2026-12-27, notes/size-round-16/): the next ten; six clear, most by folding a
per-input cost into one shared pass. Emblema: four doubling entry lines step the shared de Bruijn
line one `+` an answer, 0.897 at n=14 (fc94869e1). INTERCAL: constant subtrees folded to literals,
repeated subtrees raced into at most n variables, 12 tables 0.886 (0c8ca4ceb). ROTfuck: the byte
index by ping-pong Horner, each cell unbiased by a raced trip, 0.857 at n=8 (eb3162d15). 6-5: table
cells adjacent, written leftward, so the home mark and loop go, steps 0.679 (3ec64be6e). BFStack: the
first inputs share one read inside a loop, 0.833 at n=8 (62df7bf5c; the guard gained a table with
the second input ignored, 8f83bfc7a). A Painter Ant: the folded scan's last pass also gathers the
ants, 0.868 at n=8 (181a966e5). Not clearing: Smallfuck, 0.953 priced; EGL, 0.99 and over; Piet,
0.908; Minsky Swap, 0.931.
Size round 17 (2026-12-27, notes/size-round-17/): the next ten; five clear. brainfuck: the
first up to seven inputs read by one counted loop, two a pass, and one 12-char decode landing
every answer on a shared 48, 0.873 at n=8 (91ca42abd; its own module, no other language imports
brainfuck.generator). Nandypants: one marker cell instead of a row of ones, constant halves
jumping to shared printers, 0.891 at n=8 (e479ba54f). moar cheese :3: a counting-free pass lookup
replaces the doubling-count one, 0.872 at n=8 (ec347c586; steps 1.49x). FRACTRAN: one fixed
11-fraction halving loop instead of three fractions a chunk bit, 0.835 at n=10 (412ea1a0a; its
worst row's steps rise from 1,219 to 40,235 at n=8). 1 + i: a word may build on a copy of the
number before it, from a fixed list held to the shipped 0.04 sign margin, 0.828 at n=12
(6b1dcec15). Not clearing: oBrainfuck, 0.914; Forbin, 0.96, no bare call; !dragon!eater!67!loves!
eating!children!, 0.97 to 0.99; Jumpless Language, Horner reads 0.912 with its copies priced;
Unlambda, `@` as a one-character element, 0.941 measured (0.898 only if all 16 cheapest forms
were realised).
Size round 18 (2026-12-27, notes/size-round-18/): the next ten; five clear. Bruijndejx: each
four-row block one argument of the selector with no `.`, the page's implicit trailing dots
applying it, 0.873 at n=10 (d2a54338a). Flipscript: one loop reads every input, the body met
only going down, 0.849 at n=8 (c07dc734c). _@/": the code runs along four rows where the code,
not the data, sets the width, 0.868 at n=10 (4435aed87). Cyclic tag: Bitwise Cyclic Tag's
modular blocks, no pads, 0.893 at n=8 (339225f78; the padded blocks and generation/tag_blocks.py
retired). Stisp: one-character atoms carry five rows, a chunk of nine inputs flattened by one
fixed loop, 0.864 at n=14 (6490644f4; its alphabet column rises with the 0-9A-V atoms). Eval:
the halving loop tests the entry it drops against the marker, a base change with nothing longer
and steps 0.961 (fa0d3c415), not a clear. Not clearing: Retrograde, Bennett's walk-and-unwalk
0.925 at n=8 and against page semantics; SendStuff, one end filter instead of a filter a level,
0.966; Underload, the per-input overhead folded, 0.928 optimistic; 1-866-025-4037, elements of
variable length, only 37 of 256 patterns within four atoms.
Size round 19 (2026-12-27, notes/size-round-19/): the next ten; seven clear. FALSE: the picks
summed on their raw bytes, three factors c - 47 dividing to one bit, 0.886 at n=8 (6c723772d).
Globe: each input rewritten to the parity of those before it by one frozen rule pair, no level
chain, 0.827 at n=8 (6d54f1490). Pilas: the counted inputs fold into one Horner number counted
down by a shared loop, its pads by formula, 0.733 at n=8 (193ad628e). Unsquare: one loop runs
every Horner step, its counter on the stack, 0.794 at n=8 (baf1779ca). Trml: a first rule may
reorder the bits once, into one of four fixed orders, 0.829 over the 12 tables (f345c9a12).
Kiss: a continuation-passing level replaces STEP, 0.882 at n=8 (599d87751). Decleq: one loop
reads the word inputs, counting the word pointer down by weights the row select holds, 0.659 at
n=10 (9e564fcb2; steps O(T)). Not clearing: Smu, one literal decoded by unary Horner, 0.613 at
n=8 but every program reads EOF r + 3 times on row r, against the one-EOF input contract;
CreativeScript v2, two operations an input, 0.795 at n=8 on paper but its constant needs a
search (about 2^258 at n=8); Combientièm, no counter under 17 chars an input, 0.951 at best.
Size round 20 (2026-12-27, notes/size-round-20/): the last ten of the n=12 ranking; three clear.
Bleh: one halving loop reads every input of the literal's span, no per-input halving rules, skip
functions or selector, 0.883 at n=10 (6a057bde4). ///: the decode prints the digit directly
(592215723), then one-character entries with entry 0 spelled as a 0 input, 0.896 over the 12
tables (1250396e1). Very logical esolang: one continuation-passing selector replaces the
absorber and selector, +79 for +169 a lookup, 0.720 at n=8 (fb18be1a8). Not clearing: Hot 0.904;
S*bleq 0.950; Inject 0.961; Subleq 0.973; Thue, two routes of 0.938 and 0.952 that clear only
bundled under one switch, and the bar is per route; Sonata 0.924; Whitespace 0.942.
Size round 21 (2026-12-28, notes/size-round-21/): ten languages ranked by the geomean of their
n=8, 10 and 12 gaps (ranking.txt), all priced before, each needing a new idea; one clears.
Collatz Multiverse: constants captured from line numbers in a pool after the fixed setup, worth
38-50 for 1-16, 0.868 at n=8 (53c77c8cb). Not clearing: SLOW ACV MAMMALIAN, a 3-hop bit read,
0.9012 at n=8 with its array build free, over at every n; Clockwise, 01 and 10 pairs sharing a
lane, 0.821 on paper but entries keep distinct lane values without an S or a read, so a bounded
decode serves at most five (an exhaustive 5-cell interpreter check), 0.933 unbounded; BrainIf,
a kept '0' for the 48-line climb, 0.904; Shakespeare, every constant free, 0.904; Bitdeque,
zeros in the pool's doubling loop, 0.920; Vines, the reader, lookup and leaf rows each free,
0.917 at best; Chicken, the loop counter as a self-modified push line, 0.954 built; Markont,
run orders on the sell side and MARKET orders, 0.956; StackFlow, nothing under 1.0.
Size round 22 (2026-12-28, notes/size-round-22/): the next ten by the same ranking; two clear and
one base change. Quassaunt: a Horner drop code, each input's step one %%Concatenateall of a fixed
set with D as its separator, so no per-input tail bodies, 0.889 at n=14 (5fbe84f98). Blindfolded
Arithmetic: one Horner step run once a pass of the page's rerun until a division by zero, 0.881
at n=8 (e4c93df0a; steps T log T). Suffolk: an EOF mask on the flag 2 - raw byte, amplified by a
fixed formula, every program shorter (0.918 at n=8, 0.937 over the 12 tables; 82497684f), with a
page-rerun test. Not clearing: Malbolge, a two-cell loop for a repeated op, 0.855 on paper but
only four of its seven loops can have S-1 at S+1 (the rest decode to no instruction or sit past
cell 127 and their neighbour is in use), 0.902; OwO, one decode loop for a batch of reads, 0.904
with the costs the page forces; Bifunge, the seven fixed bits read through, 0.981; Circuit
Diagram, multi-wire letters and wiring XOR, 0.931; artppeice, the digit queue free, 0.940;
Backstroke, an XOR-chain J stage, 0.972; cheeseburger, the common window free, 0.959.
Size round 23 (2026-12-28, notes/size-round-23/): the next ten; four clear. Turing Code: the
table first on the tape, B reading and erasing each input on its way right, 0.873 at n=8
(343816959). Tubes: a transposed junction block at n=8, the walk heading right so the 3-arm
cells pass on 0, 0.880 (38c610b47). LaserFuck: once the doubling ring empties the number cell,
an 8-lap ring takes the 48 of '0' off each input in place of 48 inline '-', a base change that
also clears, 0.840 at n=8 (b81f3a5f9). B-tapemark: each stage only moves the second grid's
pointer a row a pipe and one loop walks it back writing them, raced at every n, 0.886 at n=8
(8bd93dec6; steps restated linear). Not clearing: Vertical bar, band detours in the blank
middle of rows 0-1 with perfect packing, 0.908; REFRACTRAN, decoder group tags as powers of
the shared prime, 0.939; Lorry, the inputs read on one outward sweep, 0.956-0.967 once the
depot round trips a test forces are counted (a free decoder's 0.888 is not reachable); IEBEL,
the last input read straight into the shift register plus a decoder reorder, 0.958; Container,
the walk's pairs in bit-major order, 0.960 built; 2D-Reverse, the paired route on quad's
`=`-mask pair codes, 0.969.
Size round 24 (2026-12-28, notes/size-round-24/): the next ten, skipping every language priced
since this ranking began; three clear. Caballo: one counted loop folds the segment lookup's
inputs in place of 15 characters an input, 0.878 at n=8 (833412367). IRC trench: the pair
cells on two rows, layer 0 running them while layer 1 is still halted, 0.653 at n=8 and 0.666
at n=14 (f510f06a6; its 13-cell decoder is listed below under searches to replace). _@/":
round 8's eight letter rows, reopened once the re-audit settled the skip it rested on, built as
two stacked four-row bands the first input picks, 0.867 at n=14 (9af6cb245). Not clearing: Back,
a one-row reader (it leaves cells right of the answer) or a one-column-a-level tree, 0.903 at
best; Monotonic Boolfuck, a flat stride-1 tape, 0.954 over the 12 tables; bit~, planting data
XORed with each read's junk, 0.980; Jumpless Language, one self-copying Horner loop, 281
characters against a 170 break-even; SendStuff, no uniform loop step on one integer, 0.952 for
the small savings; EGL, the page's reflections as guard moves, 0.963 (0.917 with every move
free); 67tag, one-literal run leaves (0.878 bound): with no empty-queue pop allowed the leftover
items must cross the run, an exhaustive drain search finds every drain skips about the program,
and a built attempt on one n=10 table decodes no row over 3.3M leaf and tail choices (tails of
four or more tokens, or a free head, unsearched); 67tag, one-digit pointers, which an exhaustive
check rules out from n=7.
Size round 31 (2026-12-30, notes/round-31/): bit~, Container, Vines and Chicken; none clear.
bit~: a sentinel-free plant is 1.5 a row against 1.66, 0.904 at n=14 with reads free; reading
at the pointer saves 7 a read but drifts each stride off its zero cell. Container: cells clamp
at 0, so the word index can only lose its offset by counting down under `<=`, 0.975 at n=12;
one counter a hundred words 0.962 at n=14. Vines: digits nudged straight onto the reader's
`^`, no digit cells to clear, about 0.96 at n=8. Chicken: at n=8 the back jump factored and a
cheaper counter cell save under 100 of the 301 needed, and the gap to base 256 costs more to
close than it holds; from n=12 rows need 3.15 characters each against 3.26 at best.
And two (2026-12-25, notes/gap-ba20/), counts on today's programs. Circlefuck:
683 of its 894 characters are entries of six rows, and only 94 characters go
unescaped, so perfect packing saves about 6%. Unary: it stops at nine inputs, so it
has no n=12 program.
B-tapemark: the one-input fold that 0d94dc20e removed is 0.8995 of the area on the three
random tables at n=8 and 1 from n=10, but 0.921 on 100 tables at n=8; four columns are
0.979 and two folds 1.
Shakespeare: a
push of six rows costs ten characters and a name since 2026-12-25, each character
doubling the one before him modulo 67 (notes/shk-push/). A name costs about 50
characters to bring on, so seven rows take 17% more at n=12 and as much at n=14. Words of
four rows race them below n=12 (0.758 at n=8), and the inputs are read in a loop
(0.859 at n=8).
At n=12 the 683 pushes take 10,522 of 14,360 characters and the 63 names 3,142; 10% off
by the names needs 27 characters each, and the shortest entrance found takes 50
(2026-12-25). Names for part of the words and `twice` for the rest save nothing, and a second name in
a push costs 21 characters against 16 for a push of its own. Bifunge: 68% of a
random n=12 grid is the table at a cell a row, and no command pushes more than one
bit, so only the other 32% can shrink. A chute that pops the row's first half in
unary, two columns for a comb of five, is 0.956; forks two rows high, not three,
0.956 (priced 2026-12-25, notes/bifunge-cells/). One comb whose leaves run out and back,
its mux on a two-row ribbon, races since 2026-12-26: 0.798 at n=8, 0.899 at n=12, 0.944
at n=14. A leaf that works out a two-input part from read bits takes about
0.9 cells a row before its routing, no more than 7% of the table, as with no dup or swap
the bit read first cannot be dropped (2026-12-25).
Blindfolded Arithmetic: 93% of a random n=12 program is 1,680 statements `b=b op r`, 6
characters and 2.44 bits each, a multiply by one of four registers and nearly always an
add; one accumulator has 17 effects, 4.09 bits at most, and three statements a digit give
2.33. Only a search over several remainders a step reached 2.8 bits (2026-12-25,
notes/siege/gaps-8d8c/). Vertical bar: three cells
hold four rows since 2026-12-25, a 0, a 1 or no mark being three symbols. Lorry: trips write both ways
since 2026-12-25, on digits of two rows whose
reserve is the fuel, and an index unit starts a trip. Of a random n=12 program 35% is
changes, 27% steps, 10% tests and 28% the rest. Piet: 97% of a random n=12 image is the
table, 1.75 codels a push of two rows; three, four or five rows an entry take 1.01,
1.07 and 1.10 times that at least (2026-12-25). OwO: a cell holds two
rows mod 4 since 2026-12-25, eight rows a lap; a dry pass counts half the index. A lap costs 10 fixed
characters of its 16; a fifth cell saves 9.1% at most at n=12 and
some 13% at n=14, but an input read before the laps would have to pick it, and all seven
cells are in use: holding it in the seventh takes a character a lap and the count of the
dry pass, about 1.02 in all (2026-12-25).
OwO's cells fall half a unit a lap: the height they start at is 15% of a random n=12
or 14 program and the ladder that counts them down 7%. Raising them between laps does
away with the ladder, but takes a `-` a unit off the index: 5% at most (2026-12-25).
cheeseburger: a random n=12 program is 60% copies of windows into the table and 30%
the windows, a cell each since 2026-12-25. The best savings left are 732
characters of the 832 it takes. StackFlow: 70% is the stored table, four characters a
symbol; five rows a symbol save 452 of 583 at most, decoder free (2026-12-25). Back: 76% of a
random n=12 program is the table, two rows a cell at 2.5 characters since
2026-12-25; a cell shows one input only, so it holds no more. Circuit Diagram:
62% of a random n=12 program's 320 rows spell the table, 18% letters, 14% the steps
that read it as a queue since 2026-12-25 and 6% the inputs. Markont: with one block active at a time (6cb67a2ef), a bid holds four or eight rows as a residue under moduli the last inputs pick, eight with an input that adds 100 bids; every bid is a step, and eight rows stop at 2.5 million bids, under the deep check's 10^7 steps a row, from n=15 (2026-12-27).  bit~: 88% of a
random n=12 program is the tape; sixteen rows beside a zero, not eight, are 0.957 before a
longer fold, and 0.990 with it at n=14. LaserFuck: a cell holds a run; two runs a cell take a quarter more characters.
Looked at again on 2026-12-26 at the best of n=8, 10, 12 and 14, the 12 tables too
(ratios priced on emitted programs, every row checked). Blindfolded Arithmetic: a
fifth register free for the digits saves 5.6% of them at n=10 before its decoder; no
three-statement step to 1 + bit was found. Suffolk: with no EOF flag, printing from cell 0, 0.866 at n=8 and 0.943 over the 12,
correct only because the interpreter ends the run at EOF; on the page's rerun the flag
is what keeps later passes quiet, so it stays. Bulk decrements in the counted sweep
reach 0.926 over the 12 only with it; one input a pass saves under 2%, three levels a
round cost 4.3 characters a row to 3.2. StackFlow: no halt stack in the stored route of
two rows a symbol and in the walk, 0.962 at n=8 and 0.978 over the 12; a stack a run of
adjacent inputs read by the diagram 1.000; a mode symbol for weighted sums about 0.99.
Backstroke: block selection free is 0.884 at n=12 and 0.889 at n=14, about 0.92 at one
index a block; the step-over merged into the first router under 1%; w = 8 at n=14
1.03; bools ordered to halve a router's window 3% at n=8. Malbolge: jump pads walked
from the start are 0.938 at n=8 at most; the fill moved into spare pointer cell 114,
three cells a return, needs stride 61 and gives 0.954 at n=8, 0.961 at 10 and 1.0 from
12; the n=12 table moved down to 730 is 0.981 at most. Bitdeque: the halves read in
step beside the ends are 0.924 (greater 3,878 -> 965); cheeseburger: S waiting in cell
48 0.973 (limitations.md).
REFRACTRAN: four rows a prime race two since 2026-12-25 (0.887 at n=14); eight are longer.
The removed bank of a prime a row is 0.894 at n=8 only with its three widths, ranked primes
and rarer answers together, and unmarked edges are 0.933 over the 36 benchmark tables. Best table
texts at n=12, decoder free (`notes/gap/five-20261225/price.py`, 2026-12-25): 3x 0.941 with four
rows an entry and 0.925 with eight over four, 0.922 at n=14, and 0.883 there with
16 over eight, which leaves 360 characters to tell 65,536 words apart; Vertical bar 1.09 cells a row for eight
rows, 1.17 now. Turing Code: 79% of a
random n=12 program is the tape, four rows a cell at 2.5 characters, and the rest its
rules, two of eleven characters a symbol. Sixteen rows in three, four or five cells of
as few symbols as hold them come to 1.03, 0.97 and 0.99 at least, eight rows a cell to
2.4 (priced 2026-12-25). Stisp: an atom of four rows and the space or bracket after it
are two characters at least, 2,048 of 2,479 at n=12 in lists of 2**7 under one indexer
(2026-12-27).
INTERCAL: a word of 32 rows is 18 characters, two numbers and a select, the least that
fits its 16-bit operands; without the marks round each right operand, which C-INTERCAL
groups anyway, the program is 0.921 at n=12, its best of n=8 to 14. A Painter Ant: 4,096 of 5,297 cells at
n=12 were the scan (5,015 since its walls stand under A, 2026-12-27), a step for two rows
and a letter for a one, as only `N` and `S` single out one ant; scanning toward the start would save one of the five letters a
column, 0.947 at n=8 and 0.986 at n=14. ROTfuck: two rows a cell with four cells to a carrier are 4,587 of
5,874 at n=12; eight to a carrier and strides walked in thirds come to 0.971,
and no size is better
(`notes/gap/batch-41-75/`, 2026-12-25).
Smallfuck: `<` a row and `*` a 1 are 6,139 of 6,482 at n=12, and the best code of those
two symbols, with nothing else in the program, is 0.91. 6-5: a move and two
characters a value hold four rows, 3,075 of 3,426 at n=12 (2026-12-27). Eight rows over two cells, on
the 256 cheapest pairs and with no more decoder than now, are 0.94, 0.90, 0.90 and 0.885 of the size
at n=8, 10, 12 and 14. At n=14 that leaves 196 characters to tell the pairs apart, where a
test takes six and names one value of one cell; with a decoder a cell it is 0.94
(`notes/table-floors/price.py`, 2026-12-25).

A language that rejects a malformed line only when it reaches it has a
higher floor: blank every line no row reaches, spell the rest canonically,
and count canonical programs by length. BrainIf's (lines `if V CMD`, V in
0..255, goto targets up to the line count) is 3.65x `T / log2(A)` at n=12
(3,143 characters against 861; `notes/counting/grammar/brainif.py`,
checked against `_parse`, brute-force counts and 672 canonicalized shipped
rows, 2026-12-19). A template adds its n input slots' positions to the
count. StackFlow's is 4.22x (2,676 against 634): a symbol
must have a rule on its stack, so after renaming each stack's symbols to
single characters a reference picks one of R rules of >= 12 characters
each. Unbounded literals and names keep the rest near `T / log2(A)`:
Markont's numbers and symbols 1.13x (counted with jammed tokens, before 2026-12-22), and Collatz
Multiverse's identifiers (63 characters a position) fall below it, 0.93x
(`notes/counting/grammar/four.py`; canonical forms checked on 648 shipped
rows, counts against brute force).

Gaps against floors that count only useful programs
(2026-12-25, `notes/counting/grammar/`; each script says what it still overcounts):

| Language | Floor n=12 / n=14 | Over `T / log2(A)` | Gap n=12 / n=14 |
| --- | --- | --- | --- |
| COD | 1,412 / 5,652 cells | 1.15x | 130 / 126 |
| Clockwise | 1,292 / 5,169 cells | 1x | 18.3 / 17.5 |
| SLOW ACV MAMMALIAN | 9,435 / 37,736 characters | 9.6x | 3.9 / 3.2 |
| Line, strokes that do not cross | 18,292 / 73,169 pixels | 4.5x | 249 / 228 |
| Shakespeare | 6,357 / 23,929 characters | 8.8x | 2.26 / 1.94 |
| Chicken | 12,688 / 50,761 characters | 9.3x | 1.46 / 1.25 |
| Blindfolded Arithmetic | 2,725 / 10,923 characters | 2.4x | 3.83 / 3.71 |
| Bitdeque | 3,525 / 13,091 characters | 4.0x | 2.24 / 1.90 |
| Suffolk | 2,387 / 9,698 characters | 1.35x | 6.22 / 5.64 |
| Bifunge | 4,084 / 16,370 cells | 1.6x | 5.88 / 4.86 |

Blindfolded Arithmetic's, Bitdeque's and Suffolk's rows are the v2 scripts' (2026-12-26,
`notes/floor-repair/`), which replace the floors the audit found unsound.

COD: unreached cells become waves, ops slide together, and a reached corridor cell
has at most two open neighbours. Four-column grids set the floor; for grids of 12
rows it is 1,644, and 11 ship. Clockwise gains nothing: runs can
join only at a cell entered in two headings, and in a grid crossed everywhere any
character is useful. A gain needs a bound on how many cells runs can share; shipped
programs share a quarter. SLOW ACV MAMMALIAN: its programs are strings of ten words, 0.434
bits a character; commands that commute are not merged, since a jump may land
between them. Line: strokes counted by their pixels, one blank pixel apart. The floor
is partial: strokes that touch are not counted, and strokes that cross bring it to
4,573 (gap 998). A table written by moves and adds alone, as shipped, needs 157,091
pixels at n=12 (38 a row, gap 29), before kinks have to fit side by side.

Shakespeare: a play in its shortest words, no value overwritten unread, two on
stage; at most 0.67 bits a character. Blindfolded Arithmetic: 654 statements by
effect, up to swapping neighbours that do not see each other, 1.08 bits. Bitdeque: a
GOTO names one of the commands, 1.13 to 1.24 bits. Suffolk: a step adds cells in any order,
1.39 bits; at 8 characters the count is still 1.8 times the distinct effects. Bifunge:
only a character's parity counts, one bit. Chicken:
a line of k words costs 8k characters. Its rows take 3.67 each at n=12; four rows as a run
of blanks take 3.54 and a flip shared by a block 3.83 to 3.97, and neither pays for its
longer reader (2026-12-25). Cells written each on its own take 3.10 a row at least; the
code is 3,599 of 18,594 characters at n=12 and 1,858 of 3,018 at n=8, the loop counted
down from its first line (2026-12-29). Three move too little to matter: OwO 1.23x
(gap 6.9 / 6.3), as most stretches of `>` and `-` between two jumps do different things;
Vines 1.16x at n=12 (gap 7.4), as almost any character is useful where a vine passes, 3.23 bits a cell at
most against 4.32; Markont 1.11x (gap 7.0 then, 15.7 since the offset runs), as an order's count is a number of any length and
its digits alone carry 3.3 bits a character.

- **COD 149:** 45 cells an entry at n=12 since copies of the shared labels run
  west to the wire's end, not to a kill at each join, and the wire has no fold row
  (2026-12-25), from 53, and from 68 when the shared blocks'
  codes fell from 12..27 to 6..21 (2026-12-20), and from
  127 since subtables of two inputs stand once, at most 16 blocks
  (2026-12-19). Each three-input node is a tap, a read, two arms and two
  labels. Sharing three inputs needs up to 256 blocks and loses through
  n=16 (10.2M cells to 4.8M). Half the columns are traps: 2,115 at n=12, three
  columns and a wall each, one an arm and one a tap. They stay: a T sends every passing cod up
  the arm, only `_` turns one back, and only when it swims up, so a loop needs
  two valves side by side. No U-trap is shorter than 5 ops
  (notes/cod-leaves/trap.py), and a split-free `01` leaf is a
  [wall](limitations.md#optimizations-not-shipped). Under the bar
  (2026-12-20, notes/cod-merged/gen_ma3.py): a leaf's two arms share one
  join and riser, and wire folds rise into rows the corridors leave clear
  (13 rows to 11): 6.3/6.4/9.3/9.2/9.55% at n=8/10/12/13/14, every checked
  row right. Re-priced on 2026-12-20 against main: it levels off at 9.3-9.4%
  through n=16. Folding the taps' row-4 runs into the rows below as well
  reaches only 9.53/9.95/9.78% at n=12/14/16 (exact area model,
  notes/cod-price/tapfold.py). Reading raw bits into an index saves nothing: each of the T/4
  values still needs its own tap and arm.
  Two lanes on one wire, the second reading from the bottom edge, net
  about 0% (2026-12-20, notes/cod-construction/): the wire already holds
  0.85 ops a column at n=7, 8 and 1.15 at n=12, so halving the columns
  adds a fold row (ceiling 12.5%/15%), and a bottom trap hangs away from
  the wire, so its arm's 3-10 ops run sideways (~30% wider lane).
  On today's wire the taps, joins and kills need some 8,400 cells at n=12, and two
  lanes in 19 rows clear 10% only under 8,319 columns; the best schedule takes
  12,151. One lane with every join and tap at its best offset is 0.905 at most, a
  leaf's arms on one join 0.95, and both 0.891, before the rules on returning
  copies (dynamic programs, 2026-12-25, notes/gap/cod4m.py). Emitted and run (2026-12-26,
  notes/size-fresh-eyes/cod/dpemit.py) those offsets are wrong programs: with the
  shipped free flags 22 of 30 rows at n=8 are wrong; with every join guarded they
  price 0.966 / 0.940 / 0.928 / 0.931 at n=8 / 10 / 12 / 14 and 14 of 20 rows still
  fail at n=10, two cods meeting in a trap, as a stray circles it longer than the DP
  allows. So that set is 0.93 at best. Also priced: a node sending its bit-1 child
  back down its own tap needs a two-way trap, 7 ops at least, 1.7%; arms' row-4 runs
  dipped as the taps' 0.998 on today's offsets. Traps
  above the read row would give 8 + rise rows, but a south arm cannot
  reach the wire without crossing the bit-0 run on row 2.
  A tap a value is not forced: a leaf could keep its bit, join a second wire of steps
  that numbers the rows, and pass sixteen wires of `(` and `<`, each letting through the
  rows of one word. By estimate the leaves lose 19 cells a row, the sixteen wires add
  15.5 and the second wire 4.7: about zero (2026-12-25).
  Four directions priced 2026-12-26, none clears (notes/cod-ideas/): a read overwrites a
  cod's value and cods never interact, so any layout is a branching program over positions
  (a lookup tree 122 cells a row to 45 shipped); 76-81% of the area is traps, arms and
  splits, 0.765 of today's with every label op free. Traps a row up (10 rows) 0.966 on
  random tables, at most 10/11; mirrored traps 0.991; taller risers 1.07-1.36.
- **SLOW ACV MAMMALIAN:** array 0's sum names the slot, 36,941 chars for a
  random table at n=12 and 431,318 at n=16, 6.6 a row of the six a slot takes on
  average. A `SEED` turns the answer since 2026-12-25 (0.89 at n=12), five
  characters where `DIGEST` took seven, and the tail prints from their parity.
  Blocks of 256 rows have abutted since 2026-12-25 (0.68 at n=12): an input past the
  eighth adds another array's sum, which does not depend on the row, where it added
  whole I/O moduli of array 0's own. So only fewer slots than rows would shrink the
  table: two rows a slot, the last input read after it, is 5.75 a row at best, 2% off
  the program (priced, 2026-12-25).
  Rows cannot share a slot (2026-12-20): `SEED`s between `DIGEST`s
  would give one landing several parities, but `DIGEST DIGEST` cancels, so t
  tokens of `DIGEST`, `SEED` and `SPRINT` have 3, 6, 11, 19, 32, ... effects
  for t = 1, 2, ..., under the 2^(t+1) that t+1 rows need; the count is a sum
  of Fibonacci numbers, so this holds for every t.
  Setup, not the table, is 45% of a random n=10 program and 31% at n=12; the pools for
  inputs past eight are 34% and 27% (2026-12-25). Priced: the bit read at acc 48 and
  hopped by cells 6 and 7 of array 0, so no 48-cell pad and a short way to the middle,
  0.93 at n=10 at most, since the code it saves becomes fill under the same sum.
  `SEED`s between the last `DIGEST` and `LEAPFROG`, which take the jump a token back
  each, halve the fill: shipped 2026-12-29 as a base change, random n=8 0.955 and
  1.000 at n=10 and 12 (none longer at n=5..14). One pool of a power-of-two sum for every input
  cannot hold that sum: its head moves (P+1) a SEED, so uses would have to be 16 to
  128 SEEDs apart, while each read needs array 0's head first on the pool and then
  on the idle array, a whole number of laps of 23 a read. The 48 source is near its fewest hops: no SEED count and array
  beats array 2's 11 `SPRINT`s a bit (`notes/sacv-gap2/`).
- **Clockwise 18.3 by area**: from n=10, where it is smaller, the first two inputs
  pick a quarter table: each side stacks two countdowns over four shared lane rows,
  13 rows of about 3T/8 columns (0.910 on the random tables at n=12, 0.888 at n=14,
  2026-12-26, [ablations.four_quarters]). A's last round comes down through A'
  where A' has a `+` over a `-`, and lane rows alternate `+` and `-` between their
  `!`, so a way down may cross one of each. Its placement packs 1.115 of the least
  width; a 48-state beam packs 1.075, 0.883 at n=12. Below it, 8 rows, 6.2T cells
  for a random table. The first
  input picks a half table each side of three lane rows both share: the upper on rows
  0 to 4, the lower turned half a turn on rows 2 to 6, and row 7 brings the lower home
  (0.84 of five rows at n=12 and 14, 2026-12-26). Seven rows cannot do: every row west
  to column 0 meets the upper's turn about, its tails or the lower's corner, and a lane
  run east can only step down into one run west, so none reaches row 2. In each half
  one ring does every doubling, a round an input, and its countdown is the table's
  too: the rounds cross it going west and turn north, the last comes back east and
  turns south. A pair is three columns: a round adds two a pair going east for
  one going west, and needs a turn for each of P values, so units of two pairs on
  rows of their own would be no narrower. Both constant pairs share a lane, told
  by its accumulator's parity; a read sets the parity, so `01` and `10` cannot.
  A lane's count mod 16 would name a four-row word at 6.4T,
  but two pointers that are both nonzero never merge, so no loop can take the
  count down and only its parity can be read. Two inputs a lane needs 16 lanes over half
  the columns, 22 rows or 11T again. Priced on the 11-row layout: strips chosen by
  the first inputs need the gadget bands shared across strips. Packed freely, two strips would save 12.0%
  at n=12 and 13.1% at n=14, and each wiring row costs 5%, but with none
  each run of gadgets starts in the column where the last ended: the best
  such layout of up to four runs a strip saves 2.5%/2.8% at n=12/14, the
  same with or without the clockwise rule (2026-12-21,
  notes/clockwise-strips/spiral.py; unchained, the same runs save
  10.3%/10.8%). That ceiling is the wall: free packing tops out at
  -0.8/3.5/9.0/12.0/13.1/13.2% at n=7/8/10/12/14/16 (notes/clockwise-strips/model.py),
  a wiring row costs 1/19 (5.3%), and travel inside a bin takes the bin's
  columns, so it is a chained piece made wider (2026-12-21). No doubling gadget has pitch 2: 0
  of 7.56M 3- and 4-row patterns double (the pitch-3 control does).

## Small-n counting gap

The same ratio at n=8, with A the alphabet of the n=8 programs alone (2026-12-25,
`notes/counting/r1225e/`): median 8.3 over 106 generators. Fifteen are at 25 or more, all
of them in the n=12 table above. Setup is the largest n=2 program over the n=8 one (Line's row
measured again 2026-12-29):

| Language | n=8 | n=12 | Setup |
| --- | --- | --- | --- |
| Line | 1,712 | 1,081 | 10% |
| COD | 248 | 149 | 3% |
| BrainIf | 86.3 | 21.1 | 21% |
| Collatz Multiverse | 57.1 | 13.5 | 18% |
| Shakespeare | 49.0 | 20.0 | 20% |
| SLOW ACV MAMMALIAN | 45.5 | 37.6 | 16% |
| Chicken | 39.2 | 13.6 | 26% |
| artppeice | 35.2 | 6.5 | 30% |
| StackFlow | 33.6 | 7.9 | 35% |
| Malbolge | 32.6 | 7.0 | 105% |
| Bitdeque | 28.8 | 9.1 | 9% |
| Quassaunt | 28.7 | 5.7 | 26% |
| Vines | 27.9 | 8.6 | 6% |
| Circuit Diagram | 26.9 | 6.2 | 3% |
| Clockwise | 25.6 | 18.3 | 10% |

From n=8 to 12 the table grows 16x. SLOW ACV MAMMALIAN grows 13x, Clockwise 12x and COD
9.6x; the other twelve 7.1x or less, so their gaps fall most. Malbolge's n=8 is all setup:
1,219 to 1,288 characters at each of n=5 to 8. Collatz Multiverse's n=8 is 122 lines that end in
the 11 characters of `,NOT PRINT.`, half the program. At n=12 a line that
set a table cell held 14.6 rows, as it named two of 350 values; some 2,000 values, whose
constants cost 19 characters and not 28, took 12% off at n=14 (2026-12-25).

Against grammar floors at n=8 (`notes/counting/grammar/small.py`): Chicken 4.2, Bitdeque
6.2, artppeice 9.2.

## Balanced area growth

Balanced area (`balance=True`) may grow as at most `T**1.25` from n=12 to 14
(`tests/generators/test_balance_growth.py`, weekly); these fail it and record `open`:

| Language | n=12 to 14 | Mean area n=12 / n=14 |
| --- | --- | --- |
| Container | 1.39 | 228,484 / 1,572,516 |
| Vines | 1.82 | 462,400 / 5,798,464 |
| Vertical bar | 2.00 | 828,345,961 / 13,182,024,969 |

Vertical bar ships only its two-row routes since 2026-12-31, as the page's grid has no
blank cell: the banded pages, the row pages and the state walk left blanks that the
pointer met over a 0 on one pass and a 1 on another, where no instruction does nothing
(the corner's three were redrawn; the walk's lower rows run over the input bit and are
crossed by climbs over a 0). Each route returns once its blanks have fillers, checked by
`fill.py`'s dataflow. Without them default area is 1.0 times at n<=4, 1.26 at n=6, 2.9
at n=8 and 3.4 at n=10 (mean of four random tables and parity), random 1847 11,229 ->
57,563 chars at n=12; the balanced side is the width.

## Searches to replace with rules

These generators try a bounded list of candidates, which the
[rules](CONTRIBUTING.md#code-shape) allow, but a short list probably has a rule,
as 6-5's sixteen values did (a de Bruijn torus, 2026-12-25). Tries are the most in
one call at n=6, 8 and 10, or at the n given. Done when the rule stands in the
generator and the route still clears its bar.

- **A constant or offset a table:** SLOW ACV MAMMALIAN's dispatch constants for
  n=10..12 (`_dispatch.FROZEN`: lead, zeros, the low cycle and the pool, from bounded
  enumerations in `notes/size-round-12/slow_acv_mammalian/derive.py`, the same for
  every table). SLOW ACV MAMMALIAN's cells for each input past
  the eighth (the same for every table; the pools it picks show no pattern, and the
  rules tried are 34% longer at n=9 for one pool filled by arithmetic, 3% at n=12 for
  one stop a lap).
- **A codebook a language:** Qrain's two 16-value books, `lookup.HUNDRED` (a BFS in
  `notes/size-round-15/qrain/design.py`) and `lookup.TEN` (start `10`, turns 3/2/7: the
  start over every 0/1 string of length up to 6 reachable from `1`, turns over 0..15, books
  by BFS to depth 10 on queues of up to 16 bits, in `notes/size-round-26/qrain/setup_search.py`
  and `pick_setup.py`), whose clears are a rule (`Setup.clear`); 3x's constants `_NEG1`, `_THIRD`,
  `_NEG2` (`notes/size-round-15/three_x/consts.py`, `consts2.py`) and its -1/2 key
  `_NEG_HALF` (`3333333x3xx3333xx3x`, 19 chars, for the run walk's Horner: every value of
  `C ::= 3 | C C C x` up to 22 characters, kept to |numerator| < 10^5 and denominator
  < 10^3, in `notes/size-round-26/three_x/negh.py 22`; -1/2 first appears at 19); IRC trench's
  13-cell decoder `001!#.?#.##1~` (`_DECODE`; a BFS over 9 commands on all 8 cell x input
  cases, stacks of at most 4 bits, length at most 18, finite and deduplicated so it always
  finishes, in `notes/size-round-24/irc_trench/bfs_hash.py`). The same
  for every table and n, checked on every row.
- **An arity's layout:** Malbolge's table, the shortest program over the last group's
  constants, three ways to finish a readout, the held reads and no swap or one of two, in
  order of the table's last cell until that alone is longer than the best (2026-12-25; one
  list an arity, none a table). No swap is best to n=9, `u` at n=10 and `v` from 13 to 15.
  Its short last groups (2026-12-28): the 40 lowest-celled folds of the group before by
  one chain cell of the free words with trit 0 below 2 (two reads: the first of 8, the
  second of all 94) by five finishes, each kept only if every prefix decodes to its own
  cell. A rule would name the chain cells from the fold's word.
- **Columns, first fit:** Clockwise's shared lanes, west to east over the two
  halves' pairs, each column the first of four placements (both, upper, lower,
  neither) whose rows clear the last `!` of each and its parity, with no
  backtracking (2026-12-26). A rule would place each pair from its own pattern and
  its neighbour's. The four quarters' lanes: first fit over a fixed list of
  moves a column, the one that places most entries in two more columns, taken only
  if three can follow (2026-12-26); a rule would place each column from its pairs'
  kinds.

- **Fixed candidate lists:** BFStack's two-row codes, the shortest of four turns of
  0011 times offsets 1 and 2; Vertical bar's banded pages, fronts 1..n-2 by widths from
  the least that holds a page to the one where the first band holds every detour, cut at
  the first whose two-band area cannot beat the best (2026-12-26); LaserFuck's run codes,
  m = 4, 5, 6, 7, 8, 10, 12 lengths by split shifts -2..2, and the shipped code.  A rule would pick
  the turn from the pairs' counts and the width from the detours' sum, and m from the
  runs' lengths.
- **Two trees a table:** Caballo's tree, the shorter of the selector tree with a
  last `i` (`caballo`) and the tree whose leaves write the answer plus one, a
  last-level `01` node a lone `i` (`shifted_tree`), `caballo` on a tie
  (2026-12-29). Two candidates every table. A rule would count the second's
  extra `i` a written leaf against the first's one `i` and the nodes a lone `i`
  saves, and build only the shorter.
- **A constant found offline:** 6-5's free codebook `_FREE_BOOK`: sixteen cell values found by annealing in `notes/size-round-26/six_five/codesearch3.py 4 48 8 12000` (8 seeds x 12,000 flips of landing values in [-24, 40]); the objective is the mean fewest value tokens over the 16 free variants on 48 uniform tables from its own RNG, plus the decoder's chars. The two codebooks' decoders to V=30..33 are Prim spanning trees from every root (`tree2.py`); all 64 landings are checked at each V. A rule would derive the book from the landing costs.
- **A constant found offline:** Hot's rotated readers `_ROW_READERS`, the three
  readers of bit 0, 1 or 2 of an atom over all eight atoms, from a bounded search
  (`notes/size-round-27/hot/rd.c`, `./rd 46 1`: `λx. x L_1 .. L_k` over arguments of
  one atom or a pair, at most 46 characters each), and `_ROT` (`λu a b c. u b c (K a)`),
  the 47-character bracket abstraction after `rot.c` found no `S`/`K`/`0` term of at
  most 10 leaves. Both are the same for every table.
- **A constant found offline:** 1-866-025-4037's `_TWICE` (``` ``qq`o`ok ```, TWICE in 9
  characters), the first hit at 5 atoms of an exhaustive enumeration over k, o, q and r terms of at
  most 6 atoms (`notes/size-round-27/one_866_025_4037/twice.py`). The same for every table.
- **A constant found offline:** Markont's pair-run cleanup head (`_pairs`: `BUY 4 O LIMIT top`,
  `SELL 3 O LIMIT 1`, `SELL 2 O LIMIT 0`, `BUY 1 O LIMIT 1`), found once by a bounded
  enumeration over heads of up to 4 orders, buy or sell, at 0, 1, top or market, of a
  fixed list of counts, on the books the loop leaves (`notes/markont-pairs/heads2.py`,
  `heads4.out`, 2026-12-31). The same for every table. A rule would derive it from the
  four books the count mod 4 leaves.
- **A bounded exact search a table:** Backstroke's shared D2 blocks (`_shared_b`): for each pair of
  blocks, a bijection b with f0^b and f1^b both D1 maps, from 16 fixed value orders (each a
  row-by-row backtrack capped at 3,000 nodes) and then a forward-checked backtrack capped at
  5,000; a pair it misses leaves the route out (2026-12-28). A rule would build the shared b
  constructively, as `_split`'s chain does for one block.
- **A fixed scan an arity:** Circlefuck's pass-count start (`_start`): the shortest of
  the 256 start bytes V, each spelled plus the `+`/`-` run that brings
  `2**k * V + 48 * (2**k - 1)` to one pass, for k = n - 8 high inputs (2026-12-28).
  The same for every table. A rule would solve the congruence for V directly.

Looked at and staying (2026-12-25, notes/search-rules/):

- Malbolge's lookup phase is computed, not tried: each instruction rules out the same
  five phases moved by its opcode (4, 5, 23, 39, 40, 62, 68, 81), a tap 15 more, and the
  first of the 40 left is taken. The opcodes are the specification's, so no formula.
- Malbolge's 17-input decoder glyphs: a cell has eight legal characters, one an
  instruction, and takes the first that leads to the hub it needs; every instruction is
  taken, 21 to 104 times in 534.
- Underload's first marker pair, a constant; the second has a rule. The rule's mirror
  for the first fails a row under each of 96 labellings.
- Collatz Multiverse's quotient cells, the best of the first four digits that fit:
  the factor that fits is spread evenly over the names, and digits in one base, each named by its residue,
  are 19% longer at n=10 and 36% at n=12 (notes/gap/rules-8d8c/).
- SendStuff's modulus, 2 to 10: 2, 3, 5 and 10 alone are still a list, and take four of
  1,947 count and remainder tables from 97 characters to 359 or 395.
- Very logical esolang's ending `(?C)C10?C` is a constant the generator never searches;
  the comment on `_ENTRIES` derives each entry's function from it (2026-12-26).
- Blindfolded Arithmetic's first code, a first fit over odd numbers from half the start's
  code: 11 of 88 tables reach it (n=5 to 12), and each pick, 17 to 521, is the least odd
  number there sharing no odd factor with a modulus, a prime every time. The least
  number coprime to a set has no closed form (Jacobsthal's function bounds only the
  gap); one coprime by construction, the moduli's product plus one, lengthens the
  residue number by every modulus's bits, and a spare state code is up to 24% longer.

## Scaling-removed languages

Vandevelo, WII2D and Interprogck8 could each return with an uncapped
`O(T)` construction. WII2D has one, blocked by an open reading; the
other two have none, and [removed languages](limitations.md#removed-languages)
records why. Start
only from an idea those walls do not cover.

- **Vandevelo:** its generator took `O(T log n)`. Random tables are `Theta(T)`
  asymptotically; whether the worst case is `O(T)` is open, and ruling it out
  needs a DNF-of-parities bound past Cohen–Shinkar's plus its extension to
  conditional reads. This holds under the reading that `x :: y` takes only an
  expression, which stands on the page's "each line has zero or one statements"
  ([limitations](limitations.md#removed-languages)).
- **WII2D:** an `O(T)` build exists (2026-12-27, notes/scaling-removed/wii2d/), not
  readmitted: it fails the open-reading test. An input pair of width W = T/b, (`>v` x
  W/2, `#` x W), makes every even cell of a run a branching node, so control holds a
  tree over n - log2 b inputs; each leaf writes a constant naming its b-entry
  subtable, and one shared decoder, floor((Y - 2^(S-1))^2 / 2^(S-2)) (angle doubling),
  reads the last log2 b inputs. S = 2b suffices (proof in the log); about 7 characters
  an entry, every row right at n = 1 to 9. The page says only "half", and with `/`
  rounding odd values up the programs fail from n = 2 (n = 8 random 253 of 256 rows).
  Ways back: a decoder that never halves an odd value (`s` also collides, x with -x),
  or a generator for each rounding as a dialect.
- **Interprogck8:** its linear build stops at 40 inputs, and flights cannot
  lift that cap.

BitPush is [deferred](limitations.md#rejected-and-deferred-candidates): its XOR
gadget does not compose, and half-selection costs about `6^n`.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-31 22:34 UTC (revision 209700),
including uncategorized articles. No candidate is open (notes/wiki-screen-next/2026-12-31/: 36 failed). merry christmas! (208647) is held:
a `!` deletes one instruction, so items interact only by one alignment shift each and no
gadget turns a 1 into a row address (notes/wiki-screen-next/2026-12-28/); its page also leaves
a `!` run inside another `!` open. Trill Gag (208658) was admitted 2026-12-28.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
