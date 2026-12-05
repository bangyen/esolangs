# oBrainfuck best-case bounds

Constant zero attains both the shortest source and the fastest run at
$n+50$ characters and commands. The last-input projection on the all-zero
row attains minimum workspace of $10+b(n+106)+b(n)$ bits, where $b$ is
bit length.

Constant zero reads all $n$ bytes into cell zero, moves right once,
increments 48 times and prints. Constant one adds an increment.
A nonconstant lookup also executes all $n$ reads and the 49-command
print sequence, plus the layout and return walks of at least two
cells each.

With $m\ge1$ essential inputs, $t=2^m$ projected rows and $s\ge1$
ones, the source contains $t+s$ layout commands, $n$ reads, $51m$
normalization and loop commands, $t-1$ stride moves, $t$ return moves
and 49 print commands. Its length is at least $n+106$, attained by
the last-input projection. At halt the instruction cursor reaches
this length and the input cursor reaches $n$. The head reaches cell
$t$, costing at least two bits. Reading an ASCII digit there charges
at least eight tape bits: six for the digit and one for each of at
least two preceding cells.

On row zero the projection has three cells. Its final read normalizes
to zero and skips the stride, so the head peaks at two. Only the scratch
cell during input or the answer cell during output needs more than one
bit at a time. This attains the eight-bit tape floor. A constant instead
retains the final ASCII input beside its ASCII output, charging twelve
tape bits and one head bit. Its instruction cursor saves at most two
bits because $n+106<4(n+50)$, so its workspace exceeds the projection's.
