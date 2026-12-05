# kxgxyo best-case bounds

For $n\ge1$, either constant attains $2n+12$ characters and $n+5$
steps to the first exact repeat. Returning the last input minimizes
workspace at $n+11+b(n+5)+b(n)$ bits, where $b$ denotes bit length.

Every path reads all $n$ input bytes with distinct `a` instructions.
A constant adds only the twelve-character suffix `k 48 g y z r` (or
49), with one space after each read. All other paths have the same
suffix or add an `x` to combine the last byte with 48. Branches add
tests. Each suffix pushes a literal, duplicates, prints, then executes
the two-instruction spin. Before the spin every transition moves the
instruction index forward, even when a zero test skips its branch.

Each input byte costs one stack bit and advances the cursor, which
reaches $n$. Tests leave their operands in place. At a constant leaf
the duplicate therefore leaves $n+12$ stack bits. At the other leaf
the add consumes the last input, leaving $n-1$ bits below two six-bit
output values. The closing instruction index is at least $n+4$ or
$n+5$ respectively, counting from zero. The extra stack bit at a
constant leaf covers any difference between these indices' bit lengths.

For the last-input projection all preceding reads are untested. Its
closing index is exactly $n+5$. The earlier literal push costs only
$n+6$ stack bits, so the duplicate attains the stack peak and all
three workspace components meet the bound.

A shared-route program, taken only where it is shorter than the tree,
meets none of these bounds from below. It also reads all $n$ bytes with
distinct `a` instructions and ends with a literal, an add and the same
duplicate, print and spin, so it is at least $2n+12$ characters and $n+5$
steps long. A level of $m_k$ subtables with $m_{k+1}$ children takes
$2m_k-m_{k+1}$ merges. With $m_0=1$, $m_k\ge1$ and $m_n\le2$ the total
telescopes to at least $2+(n-1)-2=n-1$. Each merge keeps a one-bit
reservoir zero under the id, so the duplicate leaves at least $n+11$
stack bits. The closing index passes $n+5$, and the cursor reaches $n$.
