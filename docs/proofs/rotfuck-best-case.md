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

At one input the workspace minimum is 28 bits in both rotations,
attained by the identity on row zero (all four tables and both rows).
For $n\ge2$ constant zero on row zero minimizes workspace. Write
$b(x)$ for bit length. The minimum in bits is
$$b(n)+b(n+26)+b(n+106)+
\begin{cases}16&\text{backward},\\17&\text{forward}.\end{cases}$$

The three counters peak at the number of reads, source length and
executed commands. For constants, changing the number of reads shifts
all later opcodes and seeks by the same phase, preserving the decoded
loop and its padding. Tracing that fixed loop with either final digit
gives a two-bit head and a tape peak of 14 bits backward or 15 forward.
Constant one adds an increment after the loop. For any lookup, the three
counter widths separately meet the constant-zero floors by the size and
execution bounds above (107 and 108 both take seven bits at two inputs).

* With one essential input there is an ignored read. If one precedes
  the essential read, cells four and three simultaneously hold ASCII
  digits. Otherwise the final ignored digit remains just above the
  carrier while the output is built just below it. The tape retains
  at least four visited cells, so two six-bit digits charge at least
  14 tape bits, and reaching cell three costs two head bits. The
  $3(n-1)$ ignored commands, two runs of 48 and essential read alone
  exceed $2(n+26)$ characters, giving an extra instruction bit.
* A generic lookup with at least two essential inputs starts its
  highest digit at cell seven or higher. The first read charges at
  least 13 tape bits. The highest digit has at least two bits, so
  its unconditional second-read scratch moves reach cell nine or
  higher, costing four head bits.
* A symmetric reader with $m$ essential inputs reads its second
  digit at cell $2m+2$. For $m\ge3$ that read costs at least 14 tape
  bits and four head bits. For $m=2$ it costs at least 12 tape bits
  and three head bits. In raw mode the first ASCII digit is still
  present alongside the second, adding five tape bits. In normalized
  mode $n\le6$: the 96 decrements alone put the source cursor above
  63, and 48 more output increments put rotation above 127. Each
  counter gains at least one bit over constant zero.
