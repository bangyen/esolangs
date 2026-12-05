# Caballo best-case bounds

Constant zero on the all-zero row attains all three minima for $n\ge1$:
$n$ characters, $n+1$ steps and $26+b(n)$ written bits, where $b$ is
bit length.

Every emitted source contains a sequence of $n$ consecutive pops.
For constant zero this is the entire program. Constant one appends an
increment. Every nonconstant program includes the pops in the second
branch of its outer sum. The initial distribution has one stack of
weight one, so the sum is entered on every row. On finishing its first
branch the interpreter restores that initial distribution for the second.
Thus all $n$ pops execute, and finishing the sequence takes another
step. For constant zero this last step prints the empty stack and halts.

Immediately after the last pop its sequence frame still holds the
three-character tag `seq`, a sequence number costing at least one bit,
and a position costing at least $b(n)$ bits. The frames change during
the run, and the stop flag adds one bit. On the witness the sole frame
has sequence number zero and its position advances from zero to $n$.
Input is loaded before the first snapshot, and trailing zeros are
removed from the initial stack. Popping that empty stack leaves the
distribution unchanged, so only the frame and stop flag contribute.
