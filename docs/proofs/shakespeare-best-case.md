# Shakespeare best-case bounds

Constant one minimizes source length at $29n+151$ characters. Either
constant minimizes execution at $n+3$ steps. Constant zero on the
all-zero row minimizes workspace at $b(n+3)+b(2n-1)+2$ bits, where $b$
is bit length.

Each constant play has the same header, a joint entrance, $n$ reads,
an assignment to Juliet and a numeric print. Each read with its
separating space costs 29 characters. The other text costs 151
characters with `joy` for one and four more with `nothing` for zero.
Both nonconstant constructions retain the header, reads and print.
Parity retains the same entrance and adds initialization, at least
one sum and a longer final assignment. The packed play has the same
length initial entrance (Hamlet replaces Juliet), followed by a
packing assignment, an exit, another entrance, initialization and
multiplication before its longer final assignment.

All three constructions run straight through. The entrance, $n$ reads,
final assignment and print each take one step, so the instruction
counter reaches at least $n+3$. Reading the numeric records advances
the input cursor past $n$ digits and $n-1$ separators to $2n-1$. The stage holds two character indices, at
least one bit each. On the constant-zero witness the stage holds
Romeo and Juliet (indices zero and one), and the reads and assignment
leave every character value at its initial zero. Only the two counters
and stage contribute written bits.
