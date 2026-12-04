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
