# Minsky Swap average-case formulas

Choose the template's input row uniformly. Count the final
register dump as one step. Parse the filled command image,
keeping one-based jump destinations. Its length $L$ is common
to both fills of each slot and the instruction cursor reaches
$L$ on every generated path. Write $b(x)$ for bit length with
a minimum of one.

Start at $(i,p,a,b)=(0,0,0,0)$ for the zero-based cursor,
selected register and two register values. A fixed command
has one successor. Increment adds one to the selected
register, swap changes the selection and decrement subtracts
one when positive. At zero, decrement jumps to its destination
minus one, or falls through if the destination is zero.
Every reached input slot has two equally weighted successors.
Compose the commands of each fill and record its command count
and the maximum combined register width at its intermediate
boundaries. The compact and RMSN loaders advance past a slot
after choosing its fill. The diagrams advance through input
depths even when they jump back to a print leaf.

Track two flags recording whether the registers or the selection
have left their initial values. A terminal state has remaining
step cost one, the dump. In a nonterminal state average the
successor costs plus the corresponding command counts. To
compute the distribution of the register peak $H$, take the
maximum with each transition's local register peak before
mixing. Cache by cursor, selection, registers and the two
flags. If $W$ and $J$ are the final register and selection
flags, the exact mean written workspace is
$$b(L)+1+\mathbb E[WH]+\Pr[J=1].$$
An untouched register pair costs no bits even though its
initial width is two. The cursor and dump contribute the
first two terms. The input is substituted into the source,
so there is no runtime input cursor.

For a constant zero this gives two steps and $b(2n+1)+1$
bits. For constant one it gives five steps and
$b(2n+4)+4$ bits, including its register and selection writes.

The symmetric cascade also has a closed step formula. With
$m$ retained inputs and fraction $p_1$ of one outputs, its mean is
$$5+7n/2+2m+2p_1.$$
An ignored slot takes three or four commands, and a retained
slot takes three or seven. The dispatch costs one more per
set retained input, averaging $m/2$ extra. The fixed five
commands include entry, the final swap, the first dispatch
command, the zero leaf and the dump. The one leaf adds two.
