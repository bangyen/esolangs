# SendStuff best-case bounds

Returning the last input attains all three minima on every row.
For $n\ge1$ it costs $8n+9$ characters, $n+1$ sends and
$10+2b(n)$ written bits, where $b$ is bit length.

The unary reader has an initial `>`, eight characters per nested
`(Input>...)` and the eight-character tail `(Output)`. Constants and
negation add a node before output. In the general diagram at least
one node is spelled per input depth. Even an equal-child node needs
`Input>`, a child name and parentheses; a split needs both child names
and its two macro calls. Each thus contributes at least eight characters
before counting the fixed macro header and output leaves, which together
exceed nine.

Every run delivers a send to each of its $n$ input nodes and a separate
send to output. The unary reader follows exactly this chain. After a read
its only frame holds the sending node index, the six-bit ASCII value,
stride zero, count one and two zero indices. Those last four integers
cost one bit apiece. The input nodes are numbered 1 through $n$, so the
peak frame costs $10+b(n)$ bits. The input cursor adds $b(n)$.

In every layout the $n$ reads along a path also have distinct positive
node indices: unary readers are nested, and diagram edges advance a depth.
Some read therefore has index at least $n$. Its frame holds the same
six-bit byte and four one-bit fields immediately after receipt. Together
with the cursor this gives the workspace floor even when other sends
are pending.
