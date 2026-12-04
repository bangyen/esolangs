# Malbolge best-case bounds

Constant one attains the minimum of 86 source characters and 48
commands on every row at all supported arities, one through seventeen.

The constant builder reads at consecutive instruction addresses, then
rotates and applies two crazy operations to form the answer. Each read
replaces a no-op on the same straight-line path. The data-pointer offset
stays fixed after the initial jump. The one program's last operand is
at address 85 and its halt at 47. For zero these addresses are 87 and
49. Executing both at every arity gives the stated lengths and counts.

Through sixteen inputs the nonconstant digit template has at least
13,340 source characters. Its main planner starts at address 282
after the initial no-op walk. At seventeen inputs the packed image
fills 59,049 cells. Its fixed reset prefix passes address 177 before
its first input, with no instruction-pointer jump or halt up to that
point. Both routes therefore exceed the constant minima.

Minimum workspace is 592,542 bits at one input (identity on row 0) and
592,563 at two (AND on row 10). Exhaust all four and sixteen tables,
respectively, and run each row through halt. Initialize the memory
width to the sum of the 59,049 word widths (zero costs one bit).
At each step add the width changes at the written addresses, retaining
the largest resulting sum. Add the three register peak widths, one
halt bit and the input cursor width. Sampling the declared workspace
on both minimizing runs gives the same totals.

At three through six inputs the workspace minima are:

| Inputs | Bits | Table (hex, first row most significant) | Input row (decimal) |
| ---: | ---: | --- | ---: |
| 3 | 592,517 | 48 | 0 |
| 4 | 592,544 | 08c5 | 12 |
| 5 | 592,492 | 12b0c047 | 24 |
| 6 | 592,506 | 1720bc01c0090270 | 32 |

For each input row, fix the two-bit answer pair selected by its prefix.
Each other pair has a distinct source address; choose the pair whose
emitted glyph has least bit length there. Break ties lexicographically.
If this makes the table constant, change one unselected pair at the
least additional cost. The constant templates are evaluated separately.

To verify the reduction, run each of the four choices of selected pair
on each row, recording every memory address read or written. In all
$4(8+16+32+64)=480$ runs the selected cell was the only answer cell
accessed. All answer cells precede the final two glyphs that seed the
memory fill. Thus changing unselected pairs preserves the initial
fill and every executed transition by induction. Their glyph widths
add the same amount to memory at every step; minimizing their sum
minimizes peak workspace for the fixed row and pair. Taking the least
over the runs gives the table above. The constants use at least
639,387 bits at these arities.

The digit-template reduction gives the following remaining minima.
For each witness, fill unselected pairs by the same least-width,
lexicographic rule. Rows are decimal and pairs are in table order.

| Inputs | Minimum bits | Row | Selected pair |
| ---: | ---: | ---: | :---: |
| 7 | 592,529 | 72 | 01 |
| 8 | 592,481 | 130 | 01 |
| 9 | 592,404 | 256 | 11 |
| 10 | 592,295 | 512 | 11 |
| 11 | 592,016 | 1,026 | 01 |
| 12 | 583,141 | 2,052 | 01 |
| 13 | 581,942 | 4,100 | 01 |
| 14 | 544,990 | 8,202 | 01 |
| 15 | 410,533 | 11,292 | 01 |
| 16 | 376,379 | 22,580 | 01 |

Through fourteen inputs neither fill seed is an answer cell. At
fifteen, cell 52,479 is both an answer and the final fill seed.
Fix its pair before loading memory, then minimize the other cells.
Try all four seed pairs, enforcing agreement when the row selects
the seed itself. This gives 524,264 row/pair/seed combinations;
the winning seed pair is 01. At sixteen the image fills memory,
so there is no fill dependency. In every combination the only
answer cell accessed was the selected one. Each witness was also
generated and run with the native workspace sampler. At each arity
both constants' initial memory alone exceeds the listed minimum.

At seventeen inputs minimum workspace lies between **365,028 and
365,221 bits**. In the packed image charge six bits per printable
glyph in the lookup window, column markers and occupied payload
cells. Charge the actual decoder glyph widths everywhere else after
installing the three printers. The least total over the eight printer
polarities is 363,612. Memory is written during startup, so its
initial size counts. The two constant images start at 639,344 and
639,351 bits.

For the upper witness fix all navigation operand and selector-row
words to zero answers. Form eight packed images: in image $j$ every
free word answers bit $i$ of $j$ in its occupied slot $i$. These
images share the lookup, polarity, operand encodings and column
markers. Independently choose the least-width glyph at each free
word, breaking ties by smaller $j$, and set its rows accordingly.
The generator emits 364,328 initial memory bits. Native execution
on row zero returns zero and peaks at 365,462 workspace bits.

The column constraints and the common startup path sharpen the
seventeen-input floor. Each marker glyph is at least 83. For each
navigation operand use the smallest glyph width over its declared
source instructions. With the eight printer polarities checked as
above, these charges raise the initial floor to 363,854 bits.

Moreover each column uses a single permutation of the eight
instructions as its ordinary answer labels. For every partial
occupancy mask in the column with $r$ occupied slots, only $2^r$
labels can occur: unoccupied answer bits stay zero. Over every subset
of $2^r$ instructions count the non-operand words in that group for
which every glyph is at least 64. Take the smallest count for each
group and sum over columns. This forces eighteen further bits
without requiring the minimizing subsets to be mutually compatible.

Start the interpreter at reset, branching on zero and one at each
read. Stop before the first access to a lookup-window cell, a marker,
an occupied word or a glyph that differs across printer polarities.
A navigation operand with only one legal instruction has a fixed
glyph and can be followed. Before stopping, every accessed cell is
fixed for that input prefix. Track memory width changes from the
initial floor after each complete step, and the peak widths of the
three registers. Add one halt bit and five cursor bits, since every
completed run consumes seventeen input characters.
Across all 131,072 rows the smallest prefix bound is 364,863 bits,
including the eighteen forced column bits. Row 11,276 attains that
prefix bound.

The 335 lookup cells contribute another 152 bits above their six-bit
allowance. In `render_lookup`, center-lane cells and cells with no
glyph options retain the decoder byte. Their excess widths sum to 80.
Group the remaining addresses by the periodic color coordinate used by
the renderer. For each group, minimize the sum of glyph widths minus
six per cell over colors available at every address in the group.
These independent minima sum to 72. The prefix stops before accessing
any lookup cell, so the full 152 bits persist at its memory peak,
raising the workspace floor to 365,015 bits.

Enforcing the ordinary alphabets raises the lookup excess to 165.
For each periodic color, sum the width excess of its glyphs at all
addresses for each color value. Fixed bytes and fixed colors cost 97.
In each lane enumerate the assignments permitted by each
`alphabet_table`. Join successive tables on their common colors,
charging each color at its first table. After each join retain the
minimum for each assignment to colors still needed by later tables.
The lane minima are 30 and 26 for lanes zero and two. The remaining
coordinates cost at least 12, giving a workspace floor of 365,028 bits.

For the upper witness, repeat the free-word construction above with
each fixed word answering bit $i$ of 5 in slot $i$. The generated
image starts at 364,221 memory bits. On row 11,278 the interpreter
returns zero with peak memory of 365,220 bits. The three 16-bit
registers, halt bit and five cursor bits bring workspace to 365,274.

A smaller witness uses the same free-word rule. Start each navigation
word with logical pattern 5 restricted to occupied slots. Override
words 29524, 29525, 39391, 41391, 59035, 59036 and 59037 with
patterns 4, 1, 1, 2, 1, 1 and 0 respectively. This gives polarity
zero. Initial memory is 364,166 bits. On row 11,278 the interpreter
returns zero using 365,221 workspace bits.
