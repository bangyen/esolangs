# Smallfuck average-case formulas

Choose the input row uniformly. Let $L$ be the filled command
count, $a$ the length of the fixed prefix before the input
setters (zero or five), and $b(x)$ the bit length of positive
$x$. All setters cost four commands and leave the head at $3n$.
Both wrapping layouts have the same filled commands apart
from whitespace.

After the setters use the state $(i,p,O,U)$ from the
[worst-case graph](../../src/esolangs/languages/smallfuck/proof_formulas.py).
Here $i$ is the command index, $p$ the head, $O$ the known
ones, and $U$ the cells holding untested independent fair bits.
Initially $i=a+4n$, $p=3n$, $U=\{0,3,\ldots,3n-3\}$, and
$O=\{2\}$ if the prefix is present, empty otherwise.

Associate to each state a pair $(E,D)$, the expected remaining
commands and the distribution of the largest head position
through exit. At exit take $E=0$ and give $D$ unit mass at $p$.
At a deterministic command, take the successor's $E$ plus one
and map each successor maximum $x$ to $\max(p,x)$.
A test of an unknown cell has two successors of weight one half.
Remove that cell from $U$ and record its tested value in $O$.
Average the successor costs, add one, and mix their distributions
after the same maximum map. Flipping an unknown cell preserves its
independent fair distribution. A known flip toggles membership
in $O$. Reuse the result when two paths reach the same state.

At the initial state, the exact mean steps including dump are
$$a+4n+E+1.$$
The mean peak written bits are
$$
b(L)+1+\sum_x D(x)b(\max(3n,x))+L(1-z2^{-n}).
$$
The cursor reaches $L$ and the dump flag writes one bit. The
head always changes and already reaches $3n$ in the setters.
The tape is fixed at $L$ one-bit cells. It is written on every
row other than possibly the all-zero row. Define $z=1$ if
there is no fixed prefix and the all-zero row executes no flip
after the setters, and zero otherwise. Obtain this flag by
following the same graph with $U$ empty and all input cells
zero, stopping at the first flip or exit. This accounts for the
probability that the entire tape is charged.

The recurrences apply directly to the emitted graph, including
affine chains, deferred and paired tree branches and packed
lookups. They resolve inputs as needed and may merge states
whose remaining execution and head distribution agree.
