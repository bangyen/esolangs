# Subleq and S*bleq average-case formulas

For $n$ input bytes, either constant takes $n+1$ steps. Write
$b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$ and
$C=b(3n+3)+b(n)$. S*bleq writes only its two cursors, costing
$C$ bits. Subleq also writes the loaded image. Its peak adds
$4n+12+b(a)$ bits, with $a=3n+2$ through two inputs and $a=2$
thereafter. The read into address zero replaces a two-bit
signed operand with a six-bit ASCII digit.

For a bit lookup with $m$ essential inputs, the exact mean step
counts are $n+4+3m/2$ for Subleq and $n+3+m/2$ for S*bleq.
Subleq runs a comparison on every essential read and an address
addition on each essential one. Its entry and three-command
output tail cost four. S*bleq compares while reading and adjusts
the address on each essential zero. Its entry and two-command
output tail cost three.

For the other step counts and nonconstant workspace, use a
recurrence on symbolic images. An image cell holds an ordered
decision diagram over the independent input bits. Its leaves are
integers and its initial value is the emitted integer at that
address. Arithmetic and comparisons apply pointwise, splitting at
the earliest variable in either operand and merging equal children.
At each input read use the next variable with leaves 48 and 49.

A recurrence path has a concrete instruction address and a partial
input assignment. Fetch the three operands from the current image.
Whenever a fetch, branch predicate or next instruction address
depends on a free bit, split on the root variable of the corresponding
diagram. Restrict both paths to their choice and give them half weight.
An arithmetic result can stay symbolic when the destination and
route are fixed. Reads past the image yield zero, and a write past
it extends the image with zeros.

In Subleq, the input operand writes a byte and the output operand
leaves the image alone. Both fall through. An arithmetic command
stores the second operand's value minus the first's at the second
address, then jumps to the fetched third operand on a nonpositive
result. Negative or out-of-image addresses end the run.

In base S*bleq, either output operand causes a print and fallthrough.
Otherwise subtract the second value from the first and write to the
first address. The input port supplies one byte and discards writes.
The cursor port reads or replaces the current address. A positive
result adds three to the resulting cursor. A nonpositive result reads
the target through the third operand **after** the write. A negative
target sets the stop flag and retains the resulting cursor. An address
outside the complete triples also ends the run.

At each boundary keep the pointwise maximum $H$ of the sum of
all allocated cell widths, including the initial image. Keep a
diagram $W$ indicating whether any write changed a value or extended
the image. A write updates the width sum by replacing the old cell's
width and adding one for each new zero cell before replacement.
Let $P$ be the largest cursor width on the path, including its
terminal address, and $D$ indicate a written stop flag in S*bleq.
The workspace at a terminal path is
$$b(n)+P+D+\mathbb E[WH\mid\text{path}].$$
Compute the conditional expectation by averaging free diagram children
and following fixed children. Weight each terminal path by $2^{-k}$
for its $k$ fixed bits and sum. Using its instruction count instead
gives the exact mean steps. This recurrence includes the hoisted
trees and the bit and packed lookups with self-modifying operands.
