# ROTfuck best-case bounds

In either rotation, at $n\ge1$ inputs the minimum is $n+26$ characters.
The minimum execution is $n+106$ commands except at $n=2$, where it
is 107. Constant zero attains both formulas on row zero. At two inputs
use the last-input projection on row 00 for execution.

The constant builder emits $n$ reads and a padded six-trip loop for
ASCII 48, totaling $n+26+b$ characters and $n+106+b$ commands for
answer $b$. A lookup contains $n$ reads. Beyond those, even the
shortest output alternative contains 21 commands, and the final
two-cell (or longer) walk alone contains more than five. Rotation
padding only adds characters.

With one essential input and $n\ge2$, the lookup executes four
strip commands, three commands per ignored input, one essential read,
48 bias decrements, at least the opening of the walk, then a move,
48 increments and a print. Row zero skips the walk, attaining
$3n+101$. At one input exhaustive execution of both nonconstant
tables and both rows in each rotation leaves constant zero fastest.

With two or more essential inputs below seven inputs, the reader
executes at least 96 bias decrements beyond its $n$ reads. Either
output form executes at least 48 increments. From seven inputs,
the symmetric reader transfers the second raw ASCII digit in a loop
of at least 48 trips. The generic reader has a digit of width at
least two (a single short digit or a full five-bit digit). Its first
doubling loop runs at least 48 trips. Both loops execute at least three
commands per trip, already exceeding the constant overhead.

Minimum workspace is $3\log_2 n+O(1)$ bits. Every run reads $n$
characters, advances the instruction cursor to at least $n$ and
rotates at least $n$ times. Each counter costs at least the bit
length of $n$. Constant zero on row zero keeps a bounded tape and
head, with final instruction and rotation counters $n+26$ and
$n+106$. Exhausting every table and row gives 28 bits at one input
in both rotations. At two inputs the minima are 30 bits backward
and 31 forward.
