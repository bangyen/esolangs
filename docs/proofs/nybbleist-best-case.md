# Nybbleist best-case bounds

Constant zero attains all three minima on every row. For $n$ inputs it
uses $4n+4$ source characters, executes $2n+3$ instructions and writes
$5+b(2n+3)+b(n)$ bits, where $b$ denotes bit length.

The affine generator emits one `?Y?Y` per input, reading both halves
of the ASCII byte into Y. With zero coefficients and zero bias it
leaves X at zero. The four-character suffix `!3X@` emits the high
nybble 3 and low nybble X in two instructions, then halts. Every
affine or packed layout contains and executes a distinct pair of
two-character reads per input, followed by the two output instructions
and halt. These give the source and execution floors.

Halt sets the instruction cursor to the parsed instruction count,
at least $2n+3$, and the input cursor advances to $n$. Reading the
high nybble stores 3 in a register. The two-register component thus
costs at least three bits, two for 3 and at least one for its neighbor.
The first output instruction buffers 3, charging two more bits. In
constant zero the other register stays zero, the low input nybble is
zero or one, and the input and output buffers are never occupied
together. No deque, frame or history entry is written.
