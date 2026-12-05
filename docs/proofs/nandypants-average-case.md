# Nandypants average-case formulas

Let $b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$ and let $n$ be
the input count. A constant answer $a$ takes $8n+11+2a$ steps
and writes $15+b(8n+10+2a)+b(n)$ bits on every row. The two
tapes each peak at one bit. Control peaks just before the last
output bit, with a six-bit partial byte, a three-bit output count
and four one-bit fields besides the token cursor. During reading
the shifted input buffer and its count cost at most five and
three bits, and the output fields each cost one. The final output
resets both output fields.

For the chain and bank layouts, use the parsed tokens and the
first and last token indices for each label. Represent each tape
cell by an ordered Boolean decision diagram, initially zero.
The first read of each byte writes the next independent input
bit to tape B. The other seven reads have fixed values from the
high bits of ASCII 48. The remaining input count and shifted
byte are therefore deterministic on each execution path.

The tape moves update concrete pointers. Compute NAND at their
current cells pointwise and place it in the indicated tape on a
store. At a label away from its target, an even label jumps to
its first occurrence on NAND zero, and an odd label jumps to its
last occurrence on NAND one. If the predicate remains symbolic
after restricting to the path's fixed inputs, split at its first
free variable and retry the label on both children. Each child
has half the weight. Reaching the target label itself advances
without a test. An output appends the current A bit to the
partial byte and resets the byte and count after eight bits.
Track the partial byte as an integer decision diagram. Clear
the output fields also at source exit.

Charge one step per executed token. At each boundary, form the
control width by summing $b$ over the token cursor, two tape
pointers, shifted input byte, remaining input count, partial
output byte and filled output count. Separately form each
tape's width by summing $b(j)$ over addresses $j$ whose bits
are set. Take a pointwise running maximum of each of the three
widths. The tapes start empty and control changes on every path.
The input cursor contributes $b(n)$.

At a terminal path with $k$ fixed bits, average each peak over
the free diagram variables by averaging its child expectations.
Weight the sum of these three means plus $b(n)$ by $2^{-k}$ and
add over the terminal paths for the exact mean written workspace.
Use the same weights on path command counts for exact mean steps.
