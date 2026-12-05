# Subleq and S*bleq best-case bounds

Either constant attains all three minima on every row for $n\ge1$.
Write $C=\operatorname{bl}(3n+3)+\operatorname{bl}(n)$ and let $a=3n+2$
through two inputs and $a=2$ thereafter.

| Generator | Characters | Commands | Written bits |
| --- | ---: | ---: | ---: |
| Subleq | $7n+7$ | $n+1$ | $C+4n+12+\operatorname{bl}(a)$ |
| S*bleq | $7n+7$ | $n+1$ | $C$ |

Both constants use one three-cell instruction per input, then one output.
The literal 48 or 49 occupies an unused branch operand. It sits at
address $3n+2$ until that address needs two decimal digits, then moves
to address 2. In either spelling all other positive operands have one
digit. The $3(n+1)$ cells, $n+1$ minus signs, one extra literal digit
and $3n+2$ separating spaces give $7n+7$ characters.

The hoisted tree, bit lookup and packed lookup each emit distinct reads
for the $n$ physical inputs and at least one output. Each of those triples
has at least three digits and one minus sign. Every nonconstant image also
contains at least one further cell for dispatch or arithmetic. This gives
the size floor, while executing all reads and one output gives the command
floor. The constant instruction cursor ends at $3n+3$ and the input cursor
at $n$. Each nonconstant route lays out its reads in order before the
decoder or tree and executes an instruction beyond the last read at
address at least $3n+3$ (the direct packed reader starts at zero and adds
arithmetic for every essential input). Thus $C$ is a workspace floor.

S*bleq's constant discards writes to its negative input port, and the
output falls through past the image. Only the two cursors change. In
Subleq, the first read overwrites cell zero, so the entire image counts.
Its initial bit cost is $4n+8+\operatorname{bl}(a)$: each read triple
costs four bits, the signed output port two, the literal six and its
address $\operatorname{bl}(a)$. Relocating the literal exchanges it with
a zero and preserves that count. Replacing $-1$ by an ASCII bit adds four
bits to the image, and subsequent reads stay within that peak.

Every nonconstant direct image also writes memory. Its $n$ signed read
triples alone cost at least $4n$ bits. Beyond those triples the tree
stores $-49,48,49$, the bit lookup stores 48 and 49 plus its nine-cell
load/output/exit tail, and the packed lookup reserves its arithmetic cells
including $-48,48$. Each supplies at least 16 more initial bits, covering
$12+\operatorname{bl}(a)$ throughout.
