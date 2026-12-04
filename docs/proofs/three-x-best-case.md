# 3x best-case bounds

At every input count $n\ge1$, either constant emits the shortest source
($n+3$ characters) and takes the fewest commands ($n+1$). Its program
reads with $n$ question marks and prints a three-character bracketed
literal in one command. Every nonconstant tree and stack lookup emits
and executes a question mark per physical input, then emits a longer
output expression ending in the print command.

Through six inputs the minimum workspace is
$2n+\operatorname{bl}(n+3)+\operatorname{bl}(2n-1)$ bits.
Each read pushes a rational bit: numerator and denominator cost one bit
each. A constant leaves all $n$ on the stack. Its instruction cursor
reaches the source length, and its input cursor consumes the $n$ digits
and $n-1$ separators. Every route pays at least these cursor costs.

For a nonconstant lookup the key initializer begins with four consecutive
literal threes. For a nonconstant tree the first named input executes
the same four pushes at the start of its scale operation. A nonconstant
root must name an input: skipping every input would give one answer for
all rows. Four copies of the rational 3/1 require twelve operand bits.
This covers the constant's $2n$ operand bits for $n\le6$.

The minimum for larger arities is open. At 16 inputs the constant costs
42 bits on the all-zero row. XOR of the last two inputs emits an
81-character lookup that takes only 38 bits on the same row: discarded
inputs leave no growing operand stack. Thus the constant formula cannot
extend to all arities.
