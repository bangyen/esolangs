# Super SNUSP average-case formulas

The generated grid has a fixed route. On the padded rectangle,
start at the quote marker or, in the unmarked vertical layout,
the last occupied cell of the bottom row. Head east. Follow the
mirrors until the next position exits the grid, counting every
visited cell including padding and the last in-bounds cell.
This count is the exact mean steps. It equals the number of
cells on the line for flat and vertical layouts. Folded layouts
also count intervening padding and both mirrors at each turn.

Let $b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
Take the maximum of $b(z)$ over all boundaries of this route
for each of row, column, heading and tape pointer separately.
Include the initial and exit boundaries, and charge zero for
an unchanged component. Let their sum be $G$. Tape moves are
fixed instructions, so $G$ is independent of input. The decimal
state and stop flag contribute one bit each, and $n$ input
bytes contribute $b(n)$ for the input cursor.

The tape and operand peaks can be computed with ordered
decision diagrams whose leaves are integers. Start with zero
cells and an empty stack. At read $i$, write the diagram with
leaves 48 and 49 on the independent fair bit $i$. Apply the
emitted arithmetic pointwise, using the current cell as left
operand and the stack top as right operand. Push the cell
at a push and remove the top at a pop. A decimal digit writes
its value at the start of a run and otherwise multiplies the
current value by ten and adds the digit. In pointwise operations,
split at the earliest input in either operand, duplicate an
operand independent of that input, and merge equal children.

After each command form the tape-width diagram by adding
$b(j)+b(v)$ for each address $j$ with nonzero value $v$ and zero
for an empty cell. Form the stack-width diagram by adding
$b(v)$ for each operand, including zero-valued ones. Keep each
diagram's pointwise running maximum, $H$ for tape and $A$ for
stack. Both components start empty, so an untouched component
contributes zero automatically. The exact mean workspace is
$$G+2+b(n)+\mathbb E[H]+\mathbb E[A].$$
To evaluate an expectation, average the two child expectations
at each decision node. This recurrence covers native short forms,
packed decimal lookups and balanced Horner chunks.

For a flat constant the formulas reduce to $n+4$ steps and
$9+b(n+4)+b(n)$ bits. The sole tape cell fits in six value bits
both during reading and at output, its address costs one bit,
and the value stack stays empty.
