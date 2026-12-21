# Painfuck worst-case source size and commands

Write $T=2^n$. The maximum size is five characters at one input and
$7T/2-4$ at two to four; from five it is at most $T+5n+30$. Encoding the
commands rotates their spelling without changing their length.

## Through four inputs

A streaming split emits a read and an opening loop, its one arm, an
explicit halt and closing bracket, then its zero arm. Equal arms cost
only an extra read. The one arm always prints and halts before the loop
can repeat. Two remaining inputs cost at most ten characters by direct
evaluation of the sixteen functions in `_last_two`. Its six longest
tables are XOR, XNOR, OR, NOR and the two implications. A complete tree
has $T/4$ tails and $T/4-1$ splits of four characters each, and four
distinct tails attain it. Direct constants cost at most $n+4$, which fits
from two inputs. The constant one attains five at one input.

The two-input suffix takes at most nine commands over every table and
row. A preceding split adds at most two and an early halt adds at most
one over the whole path. The maxima are 5, 9, 12 and 14. For two through
four inputs put the four-row table 1000 last after zeros and enter it on
row 00.

## The word lookup, from five inputs

A word holds $2^w$ rows, the greatest power of two that is at most $T$ and
$4n^2$, four rows a cell. The shipped form is the shortest of four
settings, two polarities and two offsets, so it is at most their mean.
For each value the four texts total at most eleven characters, and
stepping to a cell costs at most one, so the values cost at most
$15/4$ characters a cell and $15T/16$ in all. Copying a neighbour
only shortens them.

The $2^{n-w}-1$ forks cost at most thirteen characters each, with three
more to mark the first. The rest of the program depends on $w$ alone: 56,
63, 73, 84, 96 and 107 characters at $w=5,\ldots,10$. The sum is within
$T+5n+30$, with equality of the two bounds at $n=7$. From twelve inputs
$2^w>2n^2$ leaves $T/16$ above the forks, and the rest grows
as $\log^2 n$. An ignored input halves $T$ and costs one character. Tables
of fewer than two essential inputs stream in at most $2n+7$.

A selected word may be dearer than the mean. A value takes at most four
characters, only one does at either offset, and a repeated one is copied
for one, so a pair takes at most nine with its moves and the word
$\tfrac92\cdot2^{w-2}\le\tfrac92n^2$ commands. Each fork adds at most twelve.
The closing loop takes seven commands for each unit of half the lifted
value, which is at most 24. Together with the fixed text this stays within
$5n^2+9n+60$.

The other routes ship only when shorter and run below it: a symmetric
table with count profile $110101\ldots$ takes
$4n^2+8n+\lfloor(n+1)/2\rfloor$ commands on row $1\ldots1$, and a flag bank
is admitted under $\lfloor(3n^2+3)/4\rfloor+20n+4$.
