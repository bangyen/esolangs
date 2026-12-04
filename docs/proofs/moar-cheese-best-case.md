# moar cheese :3 best-case bounds

Either constant attains all three minima on every row. For $n$ inputs
it uses $2n+3$ source characters, executes $n+2$ commands including
halt, and writes $9+b(n)$ bits, where $b$ is bit length.

Each embedded input is a separate top-level instruction. In a constant
program these are one-character calls to undefined names, each followed
by a space. The final three-character enqueue supplies the answer byte.
Both nonconstant layouts also have a separate literal enqueue after
the first essential input. The $n+1$ distinct instructions require at
least $n$ separators, $n$ input characters and three enqueue characters.

A successful run reaches the end of the top-level body: the only early
halt is a dequeue from an empty queue, which prints nothing. Each root
instruction therefore executes, and halting takes one further step.
Before the final root instruction the frame contains body number zero
and an index of at least $n$, costing at least $1+b(n)$ bits. The answer
requires eight queue bits. In a constant run the root index peaks at
$n$, no call pushes a frame or installs a definition, and the queue
holds only the answer byte.
