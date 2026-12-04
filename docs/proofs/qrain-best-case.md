# Qrain best-case bounds

At every input count $n\ge1$, constant one attains the shortest source
and fastest execution, both $n+8$. Its $n$ reads and eight other commands
run straight through. Constant zero takes two more. A nonconstant tree
reads each byte, sets a guard, builds the result, and prints from two
queues. Its initial move to cell $2n+1$, move to the guard, guard setup,
three result commands and two prints alone exceed eight overhead commands.
A lookup likewise reads every byte; its final decoder executes six left
moves and two prints plus the instructions that prepare the output bits.
All those reads and the final decoder moves and prints have distinct
source positions (each input is consumed by its own read or a copy in
the selected prefix).

For one, two and three inputs, the exact workspace minima are 19, 29
and 37 bits, attained by constant one. Exhaust all $2^{2^n}$ truth
tables at each arity, run all $2^n$ rows to halt and sample the native
workspace at entry and after every command. The [workspace model](../../src/esolangs/languages/qrain/interpreter.py)
counts the control pair, addressed nonempty queues, pending output bits
and input cursor.

The larger-arity workspace minimum is open. At eight inputs constant one
uses 80 bits. XOR of the last two inputs uses just 53 on the all-zero row:
its lookup drains ignored bytes instead of accumulating them in scratch.

For all arities the minimum is $2\log_2 n+O(1)$ written bits.
Every run consumes $n$ input characters and exits at the end of a
source at least $n+8$ characters long. The input cursor and control
pair therefore charge at least $b(n)+b(n+8)$ bits, where $b$ is bit
length.

Use the last-input projection. For $n\ge2$ its tree reads the bytes
in physical order and only tests the last input, two cells left of
the result. Adding an ignored leading input adds one read, two moves
to reach the first byte's cell, two to return toward the second byte,
two between successive reads, and four on the guard's round trip to
cell zero. The two-input tree has 61 characters, giving $11n+39$.

The one-essential-input lookup marks cell one, returns to zero, and
drains each ignored byte with `,--------` before reading the last byte.
Its marker and decoder cost 80 characters, giving $9n+71$ in total.
Thus the lookup wins for $n\ge17$. During a drain the scratch queue
holds at most eight bits, then empties. The decoder starts in the same
queue state at every arity, and its pointer stays within cells zero
through six. Only the instruction and input cursors can grow with $n$.
They cost at most $b(9n+71)+b(n)$ bits plus the bounded pointer width,
which matches the lower bound to an additive constant.
