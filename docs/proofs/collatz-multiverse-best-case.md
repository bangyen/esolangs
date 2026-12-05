# Collatz Multiverse best-case bounds

Constant zero attains all three minima on every row. With $n$ inputs
it uses $23n+228$ characters, executes $n+10$ lines and writes
$132+b(n+11)+b(2n-1)$ bits, where $b$ is bit length. Constant one
ties both runtime minima and costs 20 more characters.

Each constant reads the $n$ digits into r, using 23 characters per
read including its newline. The ten-line suffix constructs and prints
48 or 49 in 228 or 248 characters. No generated line assigns to
lineNumber, so each executes exactly once and the cursor halts one
past the last line.

The affine stream uses the same reads, twelve lines to build 48,
at least five updates for a selected input and a final print. The
packed layout's indexed read lines are longer. Beyond those reads it
has two initial lines, a decoder base and at least four decoder cells,
a table base and at least one table cell. Addressing and printing
require at least six further lines: adjust s, fetch the table code,
weight and fold the last selector, fetch the decoded bit and print.
Hosting or pruning a capture only replaces an existing line. Even
the shortest pad costs 18 characters before its newline, so these
15 non-read lines exceed both constant-zero floors.

Every input cursor reaches $2n-1$. The constant register names
negativeOne, r, a, b and c cost 120 bits together. At halt their
values are $-1$, the last bit, the ASCII answer, 2 and 1, costing
12 further bits. The ten-line construction never exceeds these
aggregate widths, and writes no array. In an affine program the
names negativeOne, k1, k2 and k48 alone exceed 132 bits. Every
packed program has at least two inputs and retains negativeOne,
w0, w1, s, t and o, already 144 name bits. Both alternatives also
reach at least the constant program's instruction-cursor width.

The shared route, taken only where strictly shorter, meets none of
these minima. Its prologue alone builds 48 and 49 from the captures k1
and k2 in at least fourteen lines, all executed, and each level adds a
read-and-jump line, two sets, a pad and a jump, at least four of them
executed. So it runs more than $n+10$ lines and has more than fifteen
non-read lines, and its reads are 31-character jumps. Its registers
negativeOne, k1, k2, k48, k49, s and o already cost 184 name bits.
