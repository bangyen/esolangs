# Unlambda best-case bounds

Either constant attains the minimum source length $4n+2$ and the minimum
written workspace $32n+17+b(n)$ bits, where $b$ is bit length. The
constant prefixes the two-character printer with $n$ copies of READ
(the four-character read-and-delay fragment).

To bound a nonconstant program, follow a path from the root to a leaf
in the emitted tree, following a bound promise to its supplied body
when necessary. Each nonconstant level has its own OPEN containing the
three atoms @, d and k. Each unread level in a collapsed leaf has a
separate SKIP containing k, @ and i. Binding a share stores its body
once; following it advances to a deeper level, so these charges are
to distinct source occurrences. The terminal output contributes at
least one further atom. With $a\ge3n+1$ atoms, the binary application
tree requires $a-1$ backticks, so its length exceeds the constant's.

Every source atom initially charges eight bits in the task. A nonconstant
root applies its read node to a share or v. On the descent to the first
@, the continuation holds both the outer argument and the read's
argument, together containing every source atom except @. Task and
continuation peaks thus total at least $8(2a-1)$ bits. All runs also
write the character, halt flag and input cursor, costing $9+b(n)$.

For a constant the initial task holds $2n+1$ atoms and the first
argument frame holds $2n$. At each read the evaluator replaces the
promise by its suffix applied to the one-atom success flag. Descending
to the next read removes two source atoms and leaves one flag pending.
Thus neither peak grows on the descent. Unwinding applies the printer
and the identity flags, charging at most one atom per pending argument.
The two initial peaks and the common character, halt and cursor costs
give the stated workspace.

Best-case execution lies between $13n$ and $14n+2$ steps. In a nonconstant
node, starting with evaluation of OPEN, ten transitions reach the delayed
body applied to its success flag and enter the body. Three more enter
k's operand. A collapsed-leaf SKIP takes fourteen transitions to enter
its suffix. These prefixes complete before the next read on the path.
For a constant, each READ takes ten transitions to enter its suffix and
four to apply the returned function to the pending flag. Evaluating the
printer atom and halting take two more. Generating every table and
executing every row through three inputs gives exact minima of 16, 30
and 44 steps. The exact execution minimum above three inputs remains open.
