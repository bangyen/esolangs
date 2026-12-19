# Painfuck worst-case source size

The maximum is five characters at one input and $7T/2-4$ at every
$n\ge2$, where $T=2^n$. Encoding the commands rotates their spelling
without changing their length.

A streaming split emits a read and an opening loop, its one arm, an
explicit halt and closing bracket, then its zero arm. Equal arms cost
only an extra read. The one arm always prints and halts before the loop
can repeat. Two remaining inputs cost at most ten characters by direct
evaluation of the sixteen functions in `_last_two`. Its six longest
tables are XOR, XNOR, OR, NOR and the two implications. A complete tree
has $T/4$ tails and $T/4-1$ splits of four characters each. Direct
constants cost at most $n+4$, which fits from two inputs. The constant
one attains five at one input.

## A family attaining the bound

Number the six longest tails in binary table order. Form sixteen octets
by pairing tail $i$ with $i+s$ modulo six: use all six starts at shifts
one and two, and the first four at shift three. Each tail occurs at most
six times among the 32 slots. For height $h=3$ use the first
$\min(16,2^{n-3})$ octets. At each greater height, with $c$ child types,
use $p=\min(c^2/2,2^{n-h})$ parents. If $c=2p$, pair successive children.
Otherwise $p$ is a multiple of $c$. For each complete pass over left
children use a new odd cyclic shift on the right. These unequal ordered
pairs are distinct and use each child equally often. Inducting down
from the root gives every type at a height the same multiplicity.
All splits above four rows have unequal children. The first octet has
five ones, excluding both an affine function and a direct OR/NOR for
every witness containing it.

Native tests cover the small arities. From seven inputs all sixteen
octets occur. Write $M=T/8$. At height $h\ge3$ the number of types is
$\min(C_h,2^{n-h})$, with $C_3=16$ and $C_{h+1}=C_h^2/2$. A shared
flag bank selects at most $h$ types at height $h$: each needs a distinct
flag among the final $h$ levels. Types occurring once cannot be shared.
Thus all selected blocks of height four and above cover less than $M/16$
octets: the first fraction is $4/128$, and successive $h/C_h$ terms
decrease by more than a factor of two. Height three covers at most
another $3M/16$. These bounds apply also after complementing the table.

Count just the inline part of either flag tree. Of the $M-1$ nodes
strictly above octets, fewer than $M/16$ disappear, since a removed
subtree has fewer such nodes than octets. At least $3M/4$ octets remain.
Each of these nodes has two distinct, nonconstant children. Its two
guards cost at least 14 characters: raising the flag costs two, moving
back to the bit one, opening and clearing the bit two, moving to and
clearing the flag three, closing the one arm one, moving back to the
flag two, and opening, clearing and closing the zero arm three.
This excludes all child code and return moves.

Among the two quarters of each surviving octet, at most $12M/16$
quarter slots across the whole table name either of two selected tails.
At least $3M/4$ quarters therefore remain inline. Each has unequal
halves and at least one nonconstant binary leaf. Even a single guarded
arm costs three characters. The leaf costs at least seven for its open,
clear, move right, result update, two moves left and close.
The flag tree thus costs at least $14(15M/16-1+3M/4)+10(3M/4)$,
above the streaming size $28M-4$ for $M\ge16$. The plain tree is the
same calculation with no shared blocks. This proves attainment for
every larger arity.

## Commands

The two-input suffix takes at most nine commands over every table and
row. A preceding split adds at most two and an early halt adds at most
one over the whole path. Through four inputs all nonconstant tables use the stream directly. The
maxima are 5, 9, 12 and 14. For two through four inputs put the
four-row table 1000 last after zeros and enter it on row 00.

From five inputs the worst table is symmetric with count profile
$110101\ldots$. Its program sums the bits, then runs one nested level for
each one: five commands more for a rising output, four for a falling
one. An alternating profile would change at every level but is affine, and
ships the shorter parity sum, so one output repeats; repeating the first
keeps the preset and the most levels. On row $1\ldots1$ it takes
$4n^2+8n+\lfloor(n+1)/2\rfloor$ commands, the maximum over every
profile through nine inputs and over those with at most two repeats
through thirteen. The affine maximum $4n^2+8n+5-6\lfloor n/2\rfloor$ and
the streaming bound $2n+6$ lie below it.
