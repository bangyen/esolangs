# Boolfuck's worst emitted length

With $n$ inputs and $T=2^n$ rows, the maxima are 38 and 79 for one and
two inputs, then $61T/4+2n^2+12n-14$ through eight inputs. From nine
inputs the tree and normalized gates attain their integer crossing.

## Prices of eight-row blocks

First take a table using every input. At a prefix node testing cell
$2i$, measure its body from cell $2i-1$, including the distance back
to that cell. Both children of a two-sided fork start at its flag
$2i+1$. The one arm returns one cell farther, to $2i$. Counting the
moves, brackets and flips gives 16 characters plus the two normalized
child prices, for either emitter.

Splitting every prefix down to octets therefore gives an upper bound.
An equal-halves tree skips the test and pays at most four extra moves
around one child. The gate tree clears its bit and pays seven extra
characters. Expanding a constant adds two child bodies while its actual
normalized price grows by at most four per level. A tree with a zero
left child can use one guard. Giving it the full fork pays for that
guard, its moves and the two-character difference in root return cost
when it exits on the bit instead of the flag.

The input header costs $2n^2+8n-1$. On a split root the normalized
price includes a two-cell return from flag 1. Remove that return and
charge the printer or the two gate tails from cell 1. For $m=T/8$
octets with normalized tree and gate prices $(t_i,g_i)$, this gives

$$
L_t=2n^2+12n-11+16m+\sum t_i,\qquad
L_g=2n^2+10n+63+16m+\sum g_i .
$$

The gate price uses both AND and XOR flags. With only AND, dispatch
saves 47 characters. With only XOR, it saves 45. Moving XOR's flag
two cells left cannot increase the normalized leaf price: the final
move to that flag and the return together visit a shorter interval.
Full support requires at least one nonconstant four-row cofactor.

The command test always admits gates from nine inputs. With the same
return-distance convention, a fork charges at most 15 commands on its
one arm or 12 on its zero arm, including the bracket rechecks. An
equal-halves clear costs at most eight around its child. A constant
exit grows by four per omitted level. At the last two inputs, price
the 16 four-row leaves with their selected dispatch continuation. Their
largest normalized charge including the tails from cell 1 is $2n+59$
with both flags, $2n+53$ with AND alone and $2n+52$ with XOR alone.
All dependence on $n$ here is the move to the first flag. Adding the
header and $15(n-2)$, and removing the root return, gives at most
$2n^2+25n+26\le2n^2+27n+8$.

## Through eight inputs

Of the 256 octets only parity and its complement have tree price
106. The others cost at most 103. Equality at every octet and fork
forces global parity or its complement: two distinct parity halves
must have opposite biases. An equal-halves fold above an octet saves
more than three characters. The affine stream undercuts the parity
tree. Thus for $n\ge3$ the public size is at most $L_t$ at $t_i=106$,
less three. Replacing the first parity octet by `01101011` attains
this at three through seven inputs. At eight replace the last by
`10111001`. The gate command check rejects these witnesses (or the
route is unavailable). Exhaustive generation handles one and two inputs.

## The integer crossing

With both flags, every octet has $13t+42g\le3249$. Exactly seven
octets lie within 57 of that ceiling. The table gives their prices
and deficits, measured by emitting each normalized body.

| Octet | Tree | Gates | Deficit |
| --- | ---: | ---: | ---: |
| `11110000` | 27 | 69 | 0 |
| `10111111`, `11111011` | 69 | 56 | 0 |
| `10011111`, `11111001` | 72 | 55 | 3 |
| `11101111`, `11111110` | 69 | 55 | 42 |

Only the third row uses XOR. The fourth is dominated by the second.
Let $t=85m+2n^2+12n-11$ and $g=72m+2n^2+10n+63$, the prices from
filling every octet with the second row. With $c$ first-row octets
and $x$ third-row octets the two prices become
$t-42c+3x$ and $g+13c-x$. Maximize their minimum for $1\le x\le14$,
taking the floor and ceiling of $(t-g+4x)/55$ for $c$ (either neighbor
above a tie also works). These choices have $0\le c\le m/2$ and
$c+x<m$ since $m\ge64$ and $t-g=13m+2n-74$.

To see that this suffices, set $S=13t+42g$. Any two-gate table has
an XOR octet, costing at least three, so its size is at most
$U=\lfloor(S-3)/55\rfloor$. The fourteen choices of $x$ advance by
four modulo 55, leaving a gap of at most four. One has
$0\le t-g+4x-55c\le3$, giving a minimum of at least
$(S-3x-39)/55>U-2$. Thus only a table reaching $U$ could improve
the construction. Its octets lose at most $S-55U\le57$ in total and
must belong to the displayed rows. Replacing fourth-row octets by
second-row octets only raises the gate allowance. In the unrestricted
integer upper bound $x\ge15$ can be reduced by fourteen while reducing
$c$ by one: this keeps the tree price and raises the gate price. The
two nearest integer counts therefore cover every contender. A single
gate tail already loses at least $42\cdot45$ from $S$.

For attainment put the $c$ first-row octets in the first $c$ odd
positions, then fill the first $x$ available positions from the XOR
row and the rest from the second row. Choose the orientation of each
two-word choice by the parity of its position's popcount. At any
aligned split above the octets the first positions in its two halves
differ: for a one-octet half the even position has two orientations,
and for larger halves both first positions are even. Different types
give different words and equal types have opposite orientations.
Hence every upper fork has both arms. A second-row octet uses every
low input and is nonaffine. A first-row octet distinguishes low
inputs of equal weight, ruling out population counting. Both gates
are present, so the public generator attains the two-price minimum.

## Projections

For $k<n$ essential inputs the read header adds $8(n-k)$ characters
and at most two moves for leading ignored inputs. The gate command
budget increases by more than this overhead per discarded input.
The same tree and gate bounds therefore apply at $k$, plus the read
overhead. The exceptional affine parity tables have a stream of at
most $17n+19$ characters. Constants use the direct reader. For
$k=1,2$ the finite tree bound also follows by checking the projected
tables (affine ones can stream). The small maxima grow by over ten
characters per input, the nine-input maximum is 5,105, and thereafter
the integer upper bound $U$ increases by more than ten plus the
one-character rounding allowance at each step. Every projection
therefore fits the full-support bound.

## Best-case bounds

At one and two inputs, constant zero minimizes all three resources,
with 18 and 26 characters, 18 and 26 commands, and 19 and 20 written
bits, respectively. For $n\ge3$ constant zero minimizes size at
$3n+21$ characters. Returning the first input minimizes execution at
$8n+16$ commands on the all-zero row.

The long constant reader writes $n$ unary marks, walks back and runs
the eleven-character byte-reading loop once per mark. Its source costs
$3n+11$ before the ten-character zero printer. Constant one adds two
flips. Every nonconstant source spells out all $8n$ reads and the
eight output bits, including two flips to supply the middle ones.
This already exceeds the constant length from three inputs.

For execution the long zero constant costs $14n+11$. In a tree or
gate program with at least two retained bits, the first two low bits
are stored at cells 0 and 2, each followed by seven reads at cell
$-1$. Reaching scratch from 0, visiting 2 and returning to scratch
takes at least seven moves. The ten printer commands alone then put
the run above $8n+16$. Affine and popcount readers each spend at
least two moves per byte in addition to the reads and ten printer
commands, enough for $n\ge3$.

With one retained bit only the tree and affine routes compete from
three inputs. In the positive tree, after the reads finish at scratch
the suffix is `>[+>>+<<]>>;<;;;+;;+;;`. A zero skips the loop,
taking 15 suffix commands, and the reader made at least one move.
The negated tree instead begins its suffix with `>>+<`, tests two
loops, and still moves to the output cells and executes the printer.
The first-input projection needs exactly one reader move, and its
$8n+23$ tree beats its $10n+21$ affine source.

For workspace, exhaustive native runs over all tables and rows through
three inputs give minima of 19, 20 and 22 bits. At three inputs
`00000011` on row `000` attains 22. For every $n\ge3$ the exact minimum is
$14+b(8n+22)+b(n)$, where $b$ denotes bit length. Return the first
input on row zero. The source has $8n+23$ characters. Its tape peaks
at two bits when the ASCII padding sets scratch at $-1$. By printing
time scratch is clear. The seven pending output bits cost eleven
buffer bits, the carrier at 1 costs one, and the PC costs $b(8n+22)$.
During reading the buffers need at most ten bits and the pointer at
most two. The halted PC has the same width. The cursor costs $b(n)$.

For $n\ge4$ every tree, gate or affine reader writes scratch at $-1$,
forcing two tape bits. Before the eighth output each has consumed all
inputs and executed seven outputs; its four buffer fields cost eleven
bits (including the six-bit partial byte and three-bit occupancy).
It suffices to place this last output at PC at least $8n+22$.

With one retained input the positive tree has the first projection's
suffix, and moving the retained read later only adds reader moves.
Negation lengthens the suffix. With two or more, the reader already
has seven moves, the printer ten commands plus at least three moves
from the result to the carrier. The nonconstant flag-tree body has
a bracket pair and a flip to write the fresh result for a one row.
These give at least 23 characters beyond the reads, and the last
output ends the tree. A gate reader has at least four retained bits,
so its moves alone exceed 23 before any output. The affine layout
uses two moves per byte, at least one six-character coefficient loop,
and its final clear and printer, again giving the required PC.

The popcount tape can cost only one bit on row zero, but its last
output is at PC at least $2(8n+22)$. The $25n$ read commands, count
walk of at least $2n$ moves and final printer suffice from four
inputs. The extra PC bit pays for the smaller tape. A long constant
sets $n$ distinct cells, prints at pointer $n$ and has its final
output at PC at least $3n+20$. Here $b(8n+22)\le b(3n+20)+2$, and
$n+b(n)\ge7$ covers the pointer and tape terms.
