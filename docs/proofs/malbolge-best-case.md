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
639,387 bits at these arities. Exact workspace beyond six inputs
remains open.
