# Taglate best-case bounds

Either constant minimizes source and execution at $n+3$ characters and
$n+1$ commands. Its source is the answer digit, a newline, $n$ reads
and a print. Every default layout needs a nonempty seed, the separator,
a separate read for each input and a print; all the reads and the print
execute.

Minimum workspace is 15 bits at one input and 22 at two, attained by
either constant. From three inputs onward it is $19+b(5n-3)+b(n)$,
where $b$ is bit length. Return the third input from the end.

The input cursor always costs $b(n)$ bits. The constant also pays
$b(n+1)$ for the instruction cursor and six bits for each of the
$n+1$ queued ASCII digits just before printing. For a positive
projection with $t$ trailing ignored inputs, the three seed values
are 48, 1 and 48. Each leading ignored read adds a six-bit digit,
rotates the queue three times and drops the digit. The selected read
also reaches 19 queue bits. Subtraction reduces its byte to zero or
one, multiplication by one preserves it, and addition produces the
answer digit. Rotations preserve queue width. The trailing reads queue
behind the answer, so the peak is exactly $\max(19,6(t+1))$.
The affine program executes ten tokens plus five per leading ignored
input and one per trailing input. Its halt cursor is $5n+5-4t$.
Negating the projection keeps the same cursor but uses coefficient
65535, so it cannot lower either queue floor.

For $n\ge3$, taking $t=2$ minimizes the cursor among projections with
the 19-bit queue peak. A third trailing read costs at least five more
queue bits. Every layout ends at a token index of at least $n+1$, so
its cursor can save at most three bits against $b(5n-3)$. Constants
also use at least 24 queue bits in this range. Every layout keeping
two or more inputs starts with at least four six-bit seed characters
(the first ghost digit, the two digits in the final input group and
the first packed nibble); the first read changes the queue, charging
the initial seed. This excludes all remaining layouts. At one and two
inputs the constants have the shortest cursor and use only 12 and 18
queue bits respectively.
