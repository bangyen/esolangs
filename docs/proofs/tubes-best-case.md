# Tubes best-case bounds

The minimum grid area is $\min(3n+15,6n+6)$ cells and the minimum
execution is $\min(n+8,3n+2)$ steps. The last-input projection on row
zero attains both through two inputs. From three inputs use constant
zero on row zero. Minimum workspace is seven bits at one input and
$b(n+4)+b(2n-1)+5$ bits thereafter, with $b$ denoting bit length.
Constant zero on row zero attains it at every arity.

A lookup draws three rows. Its middle route needs one read per input,
the right turn and four exit cells, hence at least $n+5$ columns.
Execution enters the top turn, descends to the middle row, crosses
the $n$ input cells and four exit columns, and takes two extra steps
around the bottom exit bend. In particular the shortest lookup takes
$n+8$ steps (one step into the top turn, one down, $n+4$ west and
two vertical steps). Weight-zero inputs add only their reads. Constant
zero uses exactly this lookup whenever $n\ge2$.

A diagram has at least two rows at the final split. Its first dispatcher
is in column one. Each nonterminal level needs a dispatcher, read and
branch before the next dispatcher. Even a flat level uses all three.
The last read, branch, print and halt reach at least column $3n+2$,
so the diagram costs at least $6n+6$ cells and $3n+2$ steps from
column zero. For the last-input projection the preceding flat levels
are three columns each, and row zero goes straight east to the print.
The emitted diagrams at one and two inputs have widths six and nine.
At three inputs constant zero's lookup beats its diagram (24 versus
30 cells); for $n>3$ the lookup beats the diagram area floor.
At two inputs constant zero also selects the lookup (21 versus 24).

Every lookup reaches its right turn at column $n+4$ or beyond. The
program pointer therefore costs at least $b(n+4)+1$ bits. Going west
charges two heading bits, and the double turn into memory row one
charges at least two memory-pointer bits. Reading $n$ digits consumes
$2n-1$ characters including separators. On the zero witness memory
stays empty, the memory pointer uses only rows zero and one at column
zero, and the bottom bend in columns two and three fits the program
pointer budget. This attains the stated sum for $n\ge2$.

In a diagram the initial double east dispatcher moves the memory
pointer, costing at least two bits. The program pointer reaches
column $3n+2$. If the first level with distinct children is before
the last, its two edges must merge. Both paths turn south (one on
the branch, the other on the bus) or otherwise change heading. This
charges at least one heading bit. The two distinct child ids also
require at least one adjustment column and a bus column beyond the
flat level's width. Thus the final column is at least $3n+4$, whose
bit length exceeds $b(n+4)$ for $n\ge2$ (check two and three directly).
These two bits cover the lookup's heading cost.

Otherwise every nonterminal level is flat. Its sole child uses the
fresh-cell merge: the branch becomes a double east move, and the next
dispatcher moves east again. After two flat levels the memory pointer
has reached column five, charging two extra bits. After just one
($n=2$) it reaches column three, charging one extra bit, and the final
program column is at least eight, charging the other. The remaining
one-input case is finite: generating all four tables and running both
rows gives minima of 12 cells, five steps and seven bits.
