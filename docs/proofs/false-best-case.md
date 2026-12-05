# FALSE best-case bounds

Either constant costs $n+2$ characters and $n+2$ commands. Its program
reads all $n$ digits, pushes the answer literal and prints it. Write
$b$ for bit length. Minimum workspace is 12 bits at one input and
$8+2b(2n+6)+b(n)$ bits thereafter.

Every nonconstant expression or lookup spends at least two characters
and commands per input: ignored reads are dropped, and essential reads
are masked and stored. At least one store costs five characters instead
of two. The expression then needs at least a variable fetch and print
(or a longer computed result); the lookup's decoder is longer still.
Thus the source length $L$ is at least $2n+6$.

In the shared diagram, follow any root-to-leaf path, counting a named
body in its declaration. Depth strictly increases, so no body on the
path is counted twice. Folds and the leaf's remaining reads cost two
characters per input. At least one split occurs before the leaf: its
read, mask, duplicate and two conditional tests alone cost eight
characters. The leaf adds a literal and print. On execution the path
reads every input and executes at least one command besides the reads
and print. This gives the constant's size and command floors on all routes.

Every run consumes $n$ characters and reaches the end of its outer
frame, whose cursor and end then both cost $b(L)$ bits. A constant
stacks $n$ six-bit ASCII digits and its one-bit literal, for
$6n+1+2b(n+2)+b(n)$ bits. A nonconstant pushes a one-bit mask above
a six-bit input at its first tested read. Any store also writes at
least one variable bit. Without stores the diagram pushes its first
literal lambda after duplicating the masked input. The two flags cost
two bits and both span offsets are at least four, costing six more.
Thus stack and variable peaks together cost at least eight bits.

Project onto the first input. The expression stores its masked bit in
`a`, drops all later reads and ends with `a;.`, costing exactly
$2n+6$ characters. The split diagram duplicates the drains in its two
leaves and the lookup adds a decoder, so the expression wins. On the
all-zero row its stack peaks at seven bits, the sole stored bit costs
one, and there is only the outer frame. At one input the constant wins;
from two inputs its extra stacked digits exceed any frame savings,
since $2n+6\le4(n+2)$.
