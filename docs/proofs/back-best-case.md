# Back best-case bounds

Constant zero on the all-ones row attains all three minima. For
$n\ge1$ it uses $3n+1$ rectangle cells (and characters), $2n+2$
steps including the dump, and $n+3+b(n)+b(3n)$ written bits, where
$b$ is bit length.

The flat constant has two cells per input, then $n$ right moves and
a halt. Constant one adds a flip. Each nonconstant default loader
allocates two grid cells per input and a head walk from zero through
$n$ and back to zero, hence at least $4n$ loader cells. The reflected
comb places them in one column and the folded tree places them in one
row. Both add a halt outside the loader. This bounds both rectangle
area and source length from below.

On a one input, the constant's plus on empty scratch skips the following
flip. After $n$ such steps, $n$ moves reach the answer, one step halts
and one dumps. Every layout visits cell $n$, requiring at least $n$
head moves, and executes at least one instruction per input pair before
the separate halt and dump.

Every run writes the tape as it extends through cell $n$, charging
$n+1$ bits, and writes a head index of width at least $b(n)$. The halt
and dump flags add two bits. The constant's beam reaches column $3n$
at halt; its row and direction stay fixed. Constant one's halt is one
column farther. For the reflected comb the beam wraps to the bottom
of the load column, at row at least $4n$. For the folded tree it reaches
the mirror after the loader, at column at least $4n$. Thus every run
also charges at least $b(3n)$ coordinate bits.
