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

The exact workspace minima for three through seventeen inputs remain open.
