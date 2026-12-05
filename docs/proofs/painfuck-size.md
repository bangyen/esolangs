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

From five inputs the existing complemented parity witness keeps its
affine program. At odd arities its streaming tails compute XOR or XNOR.
At even arities they copy or invert the penultimate input. In both cases
every upper node splits and every tail costs at least five. The resulting
$9T/4-4$ lower bound exceeds the affine witness length ($13n+4$ at odd
arities, $13n+5$ at even arities) from six inputs. At five inputs the
ten-character XOR tails give 108 against 69. The streaming command bound
$2n+6$ lies below the attained affine maximum.

## Best-case bounds

Let $n=\sum_j d_j7^j$ and let $b$ denote bit length. Through six inputs
the minimum source length $L$ and command count are both $n+1$. From
seven inputs they are respectively $L=2+\sum_j(j+1)d_j$ characters and
$2+\sum_j d_j$ commands. At every arity the minimum workspace is
$b(L)+b(2n-1)+b(n)$ bits.

Every nonconstant construction reads all physical inputs individually
and prints once. The stream consumes one bit per level on either branch;
the other forms read every bit in their header or accumulation loop.
None uses a repeat prefix on a read. This costs at least $n+1$ commands
and characters: the stream spells each read on a root-to-leaf path
separately, and the other forms spell one read per input. The projection
onto the last input attains both floors with $n$ reads followed by print.

The constant-zero construction spells each group of $7^j$ reads with
$j$ repeat prefixes and one read, executed together as one command.
It then clears and prints. Constant one adds two commands. Below seven
inputs every group is a single read. From seven inputs at least one
group saves at least five characters and six commands over individual
reads, more than paying for the clear.

Every complete run ends with the instruction cursor at its source length,
the input cursor at $2n-1$ and the read count at $n$. These three written
fields give the workspace floor. On the all-zero row the shorter witness
only overwrites its initial zero cell with zero. It never moves or enters
a loop, and every repeat finishes within its read step, leaving the
repeat field at one at each sample. Only the three cursors and counters
contribute.
