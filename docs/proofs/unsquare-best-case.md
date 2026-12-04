# Unsquare best-case bounds

Constant zero attains all three minima on every row. For $n$ inputs
it uses $2n+10$ source characters, executes $2n+10$ commands and
writes $12+b(2n+10)+2b(n)$ bits, where $b$ denotes bit length.

Each of its $n$ copies of `iA` reads an ASCII digit onto the stack
and pops it into the accumulator. The suffix `OA+++xxxPo` builds
48 by doubling six three times, pushes it and prints it. All commands
execute once. Constant one has a 28-command suffix. Every nonconstant
layout executes a distinct `iA` for each input along the selected
branch. After the last read the common output suffix executes a pop,
24 increments, a push and a print. Those 27 source positions are
distinct from the read pairs. This gives both lower bounds.

Every layout finishes with the instruction cursor at the source length.
The input cursor and read counter both reach $n$. Every answer passes
48 or 49 through the accumulator and onto the stack before printing,
so those two written components cost at least six bits each. Constant
zero keeps at most one stack entry, its accumulator stays between zero
and 49, and it never writes the jump stack. Thus it attains all the
component floors together.
