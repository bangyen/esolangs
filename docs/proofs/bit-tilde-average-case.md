# bit~ average-case formulas

Write $b(z)=\max(1,\mathrm{bitlength}(z))$ for nonnegative $z$.
A constant answer $a$ executes $L=n+17+9a$ steps and writes
$23+4a+b(L)+b(n)$ bits on every row. Its farthest pointer is
$11+4a$, which costs four bits and extends the initial
eight-cell window by that distance.

For the affine layout, let $k$ be the number of retained inputs.
Let $F$ contain cells 2 and 3 when $k$ is even, and cell 7 when
the affine bias is one. Set $u=\max(F\cup\{0\})$ and let $p$ be
the maximum of $u$ and the scratch-window offset, eight if an
input is ignored and zero otherwise. The exact mean steps are
$$L=n+16(n-k)+2u+|F|+1.$$
Each ignored input needs a trip to the scratch window and back.
The final correction walks to $u$ and back, making $|F|$ flips
before printing. The tape length peaks at $8+p$, the instruction
cursor at $L$ and the input cursor at $n$. The mean workspace
is $8+p+b(L)+b(n)$ plus $b(p)$ if $p>0$.

For the lookup layouts, keep the instruction index, pointer and
allocated bit pool along a path. Represent each cell as an affine
XOR of input variables and a constant. A flip toggles the
constant. Each read toggles offsets 2 and 3 of the current
window and XORs the fresh input variable into offset 7, from
the MSB-first spelling of ASCII 48 or 49. Pointer moves extend
the pool with zeros if needed. A left extension prepends a
zero and leaves the pointer index at zero. Printing does not
change the pool.

At a bracket reduce the current bit against the path's system of
linear equations over $\mathbb F_2$. For a determined value,
take its prescribed successor. Otherwise split into equal
weights and append the equation fixing that value in each child.
The tested linear form is balanced on the current solution
space when it is undetermined. An opener skips to after its
match on zero. A closer returns to after its match on one.
Count one step per executed command.

At source exit let $s$ be the path's command count, $H$ its
final pool length and $P$ its largest pointer index. The pool
only grows and all cells cost one bit. The pool is written on
every row because each layout reads at least one ASCII digit.
The cursor reaches $L$, the emitted length. The path contributes
$s$ steps and $H+b(L)+b(n)$ written bits plus $b(P)$ if $P>0$.
Weight these totals by $2^{-r}$ for a terminal system of rank
$r$ and sum for the exact means. This includes the unsplit
one-input lookup and both print-window polarities of the split
lookup.
