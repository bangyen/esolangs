# B-tapemark best-case bounds

For the default generator at $n\ge1$ inputs, minimum area and execution
are both $2n+2$ (cells and steps). Either constant attains both on every
row. Write $m=2n+1$ and $b(x)=\max(1,\operatorname{bitlength}(x))$.
The same runs attain the minimum written bits,

$$
\sum_{x=1}^{m}(9+b(x)) + \sum_{x=0}^{n-1}(9+b(x))
+ b(m)+b(n-1)+5+b(n).
$$

The one-row constant executes the start blank, $n$ reads separated by
$n-1$ pointer moves, the output digit and the halt. At halt its program
marks occupy columns 1 through $m$, and its input marks occupy columns
0 through $n-1$. Each costs eight symbol bits, one row bit and its column
bits. Both pointers reach their greatest columns at halt. Their two row
bits, the grid selector, direction and halt flag cost five more bits.
The input cursor peaks at $n$.

Every default nonconstant layout, wide or folded, copies the table and
then executes the climb of $2n$ pointer moves before any input stage.
The start, copy and halt alone add more than two steps. Each of the $n$
seven-row stages occupies distinct rows, so the area also exceeds $2n+2$.

For workspace, the first step changes the configuration, charging the
whole initial program grid. In stage $i$ (zero-based), the fourth row
contains at least seven distinct marks from the stage template. Its
rendered row index is at least $7i+4$, even before folded rows increase
it. Three of those marks cover the constant's program marks at columns
$2i+1,2i+2$ and its data mark at column $i$: each row coordinate alone
is at least the corresponding column, and every column costs at least
one bit. In the last stage the row index also exceeds $m$. One remaining
mark covers column $m$, and three more cost at least $3(9+b(m))$ bits,
exceeding the constant's pointer, control and cursor terms combined.
