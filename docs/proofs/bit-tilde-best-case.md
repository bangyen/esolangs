# bit~ best-case bounds

Parity attains all three minima on every row. With $n$ inputs, source
length in characters and execution in commands both equal $L=n+1$ for
odd $n$ and $L=n+9$ for even $n$. Written workspace is
$b(n)+b(L)+8$ bits for odd $n$ and $b(n)+b(L)+13$ for even $n$,
where $b$ is bit length.

The affine generator XORs the $n$ ASCII bytes into one eight-bit window.
For odd $n$ the fixed bits of ASCII 48 survive and the low bit holds
parity, so one print suffices. For even $n$ the fixed bits cancel.
The generator walks right three cells, flipping cells 2 and 3, and
returns to print. This adds eight commands. Neither route loops.

Every build has a separate read for each input and a print. For even
$n$, an affine build using every input must make both fixed-bit
corrections; a nonzero bias also flips cell 7. An ignored affine input
requires an eight-cell round trip to a scratch window. Constants move
right eight cells after reading. Both lookup layouts reach at least
cell 27 while planting the lower print windows, before any branch
that can skip pointer movement. Thus every alternative emits and
executes at least the claimed command count, and the generator's
shorter-source race selects the affine parity program.

Halt charges at least $b(L)$ bits for the instruction cursor and the
completed reads charge $b(n)$. Writing the tape costs at least its
initial eight bits. For even $n$ every route reaches at least cell 3,
so its eight-cell window extends the tape to at least eleven bits and
the pointer costs at least two more. Parity reaches exactly that cell
for even $n$ and leaves the pointer untouched for odd $n$.
