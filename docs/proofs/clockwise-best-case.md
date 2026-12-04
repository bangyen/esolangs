# Clockwise best-case bounds

For the default generator put $A=2\lceil(7n+13)/2\rceil$. Constant zero
on row zero simultaneously minimizes grid area at $A$ cells, execution
at $A$ steps and workspace at $56n+52+\lceil\log_2 A\rceil$ bits.

The two-column constant-zero ring lays out seven reads per input,
ten digit commands and three right turns. Its height is $A/2$ and
one traversal visits every cell once. Constant one and both coordinate
rings have at least as many commands between turns, so neither their
perimeter nor their area can be smaller.

Every other default layout is a flat lookup (positional or counted)
or a diagram. Each path traverses the disjoint read runs in the
input heads and the trailing return rail, seven distinct read cells
per input. Both layouts also traverse the ten-cell digit prefix,
its east-end turn, the two bottom turns that feed the first head,
and the table's final print. These are separate from the reads.
Thus every such path visits at least $7n+14\ge A$ distinct cells,
bounding both executed steps and grid area.

The bounding rectangle of each path consequently contains at least
$A$ cells. Starting at the origin, both coordinates change. If their
peak bit lengths are $r,c$, the rectangle contains at most $2^{r+c}$
cells, so their combined charge is at least $\lceil\log_2 A\rceil$.
The two-column witness attains it. All layouts turn through heading
three and execute both increments in the digit prefix after clearing
the accumulator, costing two bits each. Six pending output bits cost
48 bits immediately before the seventh flushes the digit. Rotating
the seven-bit ASCII input for each of the $n$ digits changes the
queue on the first read, charging all $7n$ one-character entries at
eight bits each. The input cursor is already at the end at machine
creation. Constant zero reaches each floor and uses a peak accumulator
of two.
