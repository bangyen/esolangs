# Bifunge best-case bounds

Either constant attains the minimum area of $4(16n+17)$ text cells and
the minimum execution of $16n+17$ commands. It also attains the minimum
workspace of $30+b(16n+16)+b(n)$ bits for $n\ge2$, where $b$ is bit
length. At one input the workspace minimum is 36 bits, attained by the
identity on input one.

The constant layout is a single command row. Each ignored digit costs
16 commands, followed by a 17-command leaf that pushes the answer bits,
prints them and halts. Each command occupies a two-by-two text tile.
With $m$ essential inputs the tree and diagram readers take $16n-m$
commands. Every path then executes a distinct branch for each of the
$m$ levels and the 17 leaf commands. The counted lattice has $m=n$
and the same count of mandatory commands. In all three layouts these
reader, branch and leaf tiles are distinct, giving the area floor too.

The cursor records two coordinates and two direction components. The
constant halts at column $16n+16$, and its other components each cost
one bit. A diagram starts its branches at column $16n-m+1$, advances
at least one column per level and halts 16 columns into its leaf.
The counted lattice halts at column $16n+17$. A nonconstant tree
visits its root at row $16n-m+18\cdot2^{\lfloor(m-1)/2\rfloor}$,
at least $16n+16$: the radius covers $m+16$ at $m=1,2$ and doubles
for each additional pair. Thus every route pays the constant cursor floor.

For $n\ge2$ every reader retains at least one bit after the first
digit, including the explicit zero for a leading discard. Reading the
second byte stacks eight more bits before folding. The constant uses
at most these nine slots, including while pushing its answer. Every
run buffers a six-bit ASCII input with seven bits pending (nine bits
together), and a five-bit output prefix with seven bits pending (eight
together). Halt and the input cursor add one and $b(n)$ bits.
At one input, generating all four tables and running both rows gives
37 bits for either constant, and 37 and 36 respectively on rows zero
and one of both nonconstants.
