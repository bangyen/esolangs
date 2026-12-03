# Bitdeque command count and workspace

Consider the default truth-table template with its two-command
input setters. For $n\ge3$ the maximum filled program length is
$K=4n+21+2S$ commands. The terminal cursor equals the program length on every
row. The load reaches $n$ deque bits, the register reaches one bit, and
post-halt rendering adds one bit. Thus the arity-wide workspace maximum is
$n+2+\operatorname{bl}(K)$. Exhaustive generation gives command maxima
15 and 25 at one and two inputs, hence 7 and 9 workspace bits.

At height $h$ there are at most $C_h=\min(2^{n-h},2^{2^h}-2)$ nonconstant
nodes. A layer of $p$ parents and $c$ nonconstant children can use at most
$J(p,c)=\min(p,2p-c)$ repeated zero-edge pointers because each child needs at least
one fresh edge. Above the last input, a parent costs at most two commands
and a repeated zero costs two. Let $N$ sum the caps above the last input and
$S$ sum $p+J(p,c)$ over the same layers at their caps. These are the counts
in `proof_formulas.py`.

For positive body and pointer prices $u,v$, the sum of $up+vJ(p,c)$ is
maximized at the caps. Removing a parent loses at least $u+v$ on its own
layer and can recover at most $v$ on the layer above it. Formally, for
parent deficit $x$ and child deficit $y$ the loss is at least
$(u+v)x-vy$ since $J(p,c)=2p-\max(0,c-p)$. At height two use $J\le p$,
attained at the caps because $C_2\ge C_1=2$. Summing cancels the interior
deficits and leaves no term for missing last-level nodes.

With both constants present above the last input, the two bottom nodes
cost at most eight commands including their repeated zero edges. The
prelude, load and tail cost $7+2n$, and the two literal leaves cost $2(n+4)$.
The first literal leaf is reached on a fresh zero edge because the walk always
visits zero first. At that parent a pointer is lost even after allowing
for all $c$ nonconstant children, since one fresh slot holds a constant.
The total is at most $7+2n+2(n+4)+8+2S-2=K$.
With direct last-input forms, the two bottom bodies cost at most eleven
commands together and at most one literal leaf costs $n+4$. This also fits
$K$. A constant table emits at most $3n+3$ commands.

The witness `_pointer_table` constructs the saturated layers bottom up.
When $c>p$, start with $c-p$ disjoint pairs, then introduce each remaining
child on a one edge with the preceding child on zero. When $c\le p$, seed
the first pair with the zero literal and introduce each child on one.
Fill unused parent slots with distinct pairs. A distinct pair of child
tables determines a distinct parent. Each level is discovered in list
order, and equal pairs are used only after both child names have appeared.
At height two ($n\ge4$) a spare pair introduces the one literal above the
last input. The first bottom node is 01. Its zero literal is already placed
and its one edge places the other literal. Exactly one fresh zero literal
costs a pointer across the whole walk. The construction attains $K$.
At three inputs `01001011` attains 43 commands.

## Source characters

Put $d=\operatorname{digits}(K-1)$ since the end trampoline targets the
first of two final commands. Including separators, each general body costs
at most $12+d$ characters and each zero pointer $13+d$. The layer sum is
therefore at most $(13+d)S-N$. With both literals, add $47+d+12n$ for
setup, load and tail, $2(4n+23)$ for the literal leaves, and $46+4d$ for
the bottom bodies. Deduct $13+d$ for the fresh zero literal. This gives
$126+20n+4d+(13+d)S-N$. Direct bottom forms cost 67 characters together
and use at most one literal, yielding a smaller bound for $n\ge3$.
At five inputs the witness emits 564 characters and attains the bound.

### Short literal addresses

In the general form the first literal starts by address $4n+6$. The tree
starts at $2n+6$ and its first descent costs at most two commands per input.
Before the other literal appears, no nonconstant subtree has finished.
Every such subtree reaches both outputs. Only the active path, the first
literal body and repeated zero pointers to it can precede the second
literal. Charging four commands per active node plus $n+4$ for the first
literal gives address $7n+10$.

At the caps, each literal occurs on $R$ edges counted as follows. Start
with the two bottom masks. For each fully saturated parent layer with
$C$ internal children, add $2C+2$. Either side may contain the literal,
paired with any internal child or the other literal. A missing parent
can remove at most one of these edges per literal. The same holds for
a missing bottom mask. Other layers need contribute no edges to this count.

Let $a$ and $b$ be the nonnegative digit savings for the first and second
literal relative to $d$, capped so $a+b\le12+d$ by reducing $b$.
Deduct $D=(R-1)a+Rb$ from the character bound. The first literal falls
through once. If the second also falls through, the extra missing pointer
saves $13+d$, covering its lost digit saving. Reducing a general layer's
population saves at least $12+d$ per missing body after the neighboring
pointer allowances are combined. Each absent bottom mask saves its body
allowance of $23+2d$. Either saving covers both lost digit deductions.

In direct form at least one literal is absent above the bottom, forcing at
least $R-2$ missing general bodies. Before these missing bodies are counted,
its bound is already $4n-11+3d$ below the general bound. This difference
and the saved bodies cover $D$ since $a+2b\le3d$ and $a+b\le12+d$.
