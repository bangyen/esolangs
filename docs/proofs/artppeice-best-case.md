# artppeice best-case bounds

Either constant attains all three minima on every row. Let
$c=\lceil n/4\rceil$, let $A$ be the total character length of the $n$
input queue names, and write $b$ for bit length. Name $i$ (zero-based)
has one letter, followed for $i\ge26$ by the decimal digits of
$\lfloor i/26\rfloor$.

| Inputs | Source characters | Steps | Written bits |
| --- | --- | --- | --- |
| 1–4 | $197+26n+A+113c$ | $2n+21$ | $8(A+n+10)+b(n+12)+b(2n)$ |
| 5 and up | $197+26n+A+113c$ | $n+14$ | $8(A+n+10)+b(n+13)+b(2n)$ |

**Source.** In the constant split layout each timestamped input join,
including its newline, costs 26 characters plus its name. Each six-line
entry copy costs 113 characters. The remaining lines and separators
cost 197. Counting the same blocks in the single-table constant layout
adds $94c-14$ characters. Within either layout a nonconstant table
retains all input joins and copies, adds two setup lines per weighted
input and lengthens the table queues. All table words have unit length.

**Execution.** The split constant puts one terminator in the counter.
The first entry prints the answer and the next counter route halts.
For $c\ge2$ that route is at zero-based line $n+13$. For $c=1$ the
first pass executes all $n+13$ lines, then the first $n+8$ lines again.
The largest line index reached is respectively $n+13$ or $n+12$.

A nonconstant split layout adds at least two setup lines before the
first printing quit, moving it from index $n+11$ to at least $n+13$.
The single-table layout saves one table join but adds a join and more
routes before that quit. This gives both the step and line-index floors
for $c\ge2$. With one copy, both layouts finish the first pass: no
second entry can try an empty counter yet. The weighted split pass
has at least $n+16$ lines (two setup lines and a refill beyond the
constant pass); the single-table pass is longer still. On the next
pass the sink rejoins and the refilled input queues and E can repeat
setup, so at least the three initial joins, $n$ input joins and two
weighted setup lines execute. Together these give at least $2n+21$.

**Workspace.** All runs read $n$ digit-and-newline pairs. In the split
constant, just after P joins, the input queues cost $A+n$ bytes. The
six other names are 0, 1, E, U, V and P. Four one-byte words occupy E,
the counter and the two table queues. Subsequent routes move or consume
one word at a time, the printing quit removes P, and the next P join
restores at most its name before the empty counter halts. On a second
pass the sink rejoins empty and the exhausted table queues persist.
Thus the queue peak is $A+n+10$ bytes.

At the same point in a nonconstant split program, every weighted input
queue has regained one zero from E and every ignored queue retains its
input. The six fixed names, E's remaining word, the counter terminator
and the two nonempty table queues again give at least ten bytes.
For a single table, inspect the first D join: the six fixed names are
0, 1, E, T, P and D. E retains at least one default D and its own name,
the counter holds the terminator, and T holds at least one word.
These floors add to the line and input cursor peaks under the declared
workspace measure.
