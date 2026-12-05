# Kiss resource maxima

A symmetric truth table has one output per number of set inputs. From eight
inputs the generator stores this profile as a list, except where the shared
levels are shorter. The finite comparisons below use the
[native head reducer](../../src/esolangs/languages/kiss/tests/test_profile_list.py).

## Which program wins

Write $I=SKK$. A cell with output atom $b$ (K or S) and remaining list $d$
is $S(SI(Kb))(Kd)$: applying it to a selector supplies $b$ and $d$.
The last cell is $Kb$ since only its head is needed. Let
$H_0=K\,\mathrm{done}$ and $H_{i+1}=SIH_i$. The emitted program is
$H_n\,\mathrm{step}\,d$, where
$$\mathrm{step}\ f\ x=S(fx)(f(\mathrm{tail}\ x)),\quad
\mathrm{tail}\ x=x(KI),\quad \mathrm{done}\ x=xKK.$$
Every input one advances one cell. The final head outputs its bit and halts
on K. In source each additional reader costs eight characters and each
additional cell eighteen. The fixed terms give $26n+74$ characters.

A constant subtree of height $r\ge1$ costs $9r$ characters. A nonconstant
symmetric tree branches at the root and at least one child is nonconstant
from height two (the children are overlapping profile windows). Its source
costs at least $9+5(n-1)+9n(n-1)/2$, already greater than $26n+74$ at
eight and growing faster.

The shared-level construction binds the distinct length-$k$ windows in
first-occurrence order. Its body on each level starts with one closed
prefix $F$ applied to one node per window. Bracket abstraction keeps the
closed prefix once. The abstraction of its first two or three node
arguments remains a subterm when further arguments are appended: a
composite subterm containing the name retains its abstraction; one
without the name survives intact. Eta reduction can discard only a bare
variable. The order of names first encountered in the prefix is preserved.
Up to renaming, the first two distinct ordered child pairs admit 13
equality patterns, and the first three admit 162. Applying the generator's
abstraction and spelling rules gives minimum increments of 33 and 54
characters respectively. The first closed atom can save two parentheses.
The last length-two windows each add an eleven-character closed argument.

Every interior level of a nonconstant profile has at least two windows.
Thus the shared source costs at least $1-2+33(n-2)+22=33n-45$,
at least the list price from seventeen inputs. More strongly, if a profile
has only two distinct length-$k$ windows for $2\le k\le n-1$, their walk
either alternates (period two) or has a loop. A loop is a constant window.
Its distinct predecessor and successor would have their differing bit at
opposite ends, hence cannot be the same second window. The walk then
differs from a constant at just one endpoint. Otherwise there are at least
three windows at every such level; $1-2+33+54(n-3)+22$ exceeds the list
price throughout $n\ge8$. Only parity, AND, OR and their complements need
the old race at eight through sixteen. Nonsymmetric tables keep their trees.

## Longest execution

In three rewrites $H_{i+1}r$ reaches $r(H_i r)$. Write $F=H_i\,\mathrm{step}$.
In six more rewrites the emitted step reaches a read with zero branch $Fx$.
On one, five additional rewrites reach $F((K\,\mathrm{tail}\,F)x)$.
Thus $n$ reads with $j$ ones cost $10n+5j$, including the reads.
$H_0$ and done take five rewrites to place two copies of $(KK)x$ after
the list cursor. Each of its $j$ deferred tails takes four rewrites to
pass a selector $(K(KI))x'$ down to its preceding cursor $x'$.

A cell takes four rewrites to reach its selector with arguments $(Kb)a$
and $(Kd)a$, where $a$ is the selector. Choosing the tail and entering
$d$ takes five more. The final head selection, output and halt cost ten
on an ordinary cell or four on the shortened last cell. The complete
counts are $10n+18j+15$ for $j<n$ and $28n+9$ for $j=n$.
The profile repeating 001 has three distinct adjacent pairs, so all ones
attains $28n+9$ at every $n\ge8$. A tree costs at most $4n-1$ (four per
skip, then the final read, output and halt). The finite check covers every
retained shared-level program.

## Workspace

The expression costs eight bits per atom, counted with multiplicity.
Both input counters peak at $\operatorname{bl}(n)$ and exit code 0 costs
one bit. A full height-$n$ tree starts with $3T-1$ atoms. A root skip
over a full half of $3T/2-1$ atoms reaches $S\,x\,(Ix)$, or $3T+2$
atoms; the subsequent identity rewrite is smaller. Induction over either
child gives this upper bound on every tree. Repeating the parity table on
the lower $n-1$ inputs attains it for $n\ge2$; at one input all trees
have five atoms.

The list cursor starts with $8n+2$ atoms. Each one adds a wrapper of size
$10+|F|$, where $|H_i\,\mathrm{step}|=32+4i$. Therefore every cursor
has at most $U=2n^2+48n+2$ atoms. During a read the step and its one
branch have at most three copies each of $F$ and the cursor plus 22
literal atoms. Done has at most four copies of the cursor plus nine atoms.
In the traversal at most $n$ deferred selectors of size $U+5$ and two
head selectors of size $U+2$ are pending. Opening a tail needs at most
three copies of the preceding cursor, one $F$ and ten atoms. Opening a
cell uses at most four copies of its selector and one remaining list;
the tail choice can copy the remaining list once. These follow directly
from $Sxyz\to xz(yz)$ and $Kxy\to x$. Together they fit
$(n+8)(U+4n+48)$ atoms. At twelve inputs this is 19,240, below the
shared-level maximum of 21,754. At thirteen it is below $3T+2$ and
stays below: the positive cubic grows by at most $(14/13)^3$ per input.

Through seven inputs the finite check visits every symmetric profile.
At eight through eleven it visits every read edge of one list: literal
output atoms first reach the head with one argument, so their values
change only the emitted bit. At eight through sixteen it also visits
both edges of every surviving shared-level program. The list on all ones
peaks at 3,792, 4,727 and 5,796 atoms at eight, nine and ten inputs.
At eleven through thirteen OR peaks at $85T/16-6$ atoms; at fourteen
and fifteen parity peaks at $5T-5$. From sixteen the tree's $3T+2$
wins. Adding both input counters and the exit bit gives the
[ledger](index.md#generator-ledger) values.

## Best-case bounds

At $n\ge1$ the minima are $9n$ characters, $n+2$ steps and
$8A+2\operatorname{bl}(n)+1$ written bits, with $A=5$ at one input
and $A=10n-9$ thereafter.

A height-one tree has nine characters and five atoms. A skip adds nine
characters and five atoms to its child. A branch adds five characters
and one atom to its two children. Induction gives floors of $9n$
characters and $5n$ initial atoms, both attained by constants. For
$n\ge2$ a root branch therefore starts with at least $10(n-1)+1$
atoms. A root skip rewrites to $S x (I x)$, already two copies of its
child plus four atoms. The first-input projection attains the branch
floor: its children are opposite constants of height $n-1$. Each
subsequent skip duplicates a strictly smaller child, and the identity
rewrite only shrinks it. The two input counters and exit code contribute
the remaining bits as above.

For the symmetric race through seven inputs, enumerate the nonconstant
binary profiles of length $n+1$, emit each with the default generator,
and count characters and occurrences of K or S. The minimum character
counts in input-count order are 9, 23, 46, 78, 119, 153 and 186;
the minimum initial atom counts are 5, 11, 22, 38, 53, 67 and 81.
From eight inputs the list has $26n+74$ characters; its reader and
data alone contain at least $4n+8n$ atoms. A shared form has at least
$33n-45$ characters by the level bound above. An expression with $a$
atoms has at most $a-1$ parenthesized arguments, so this also exceeds
the required atom floor after dividing by three.

The composed-vector candidate for arbitrary tables costs at least
75 characters per input: each level adds 55 plus two nonempty vectors,
each at least ten characters. Its initial atom count therefore exceeds
$25n$ by the same parenthesis bound. This preserves both floors and
leaves the constant and first-input trees shorter than the new candidate.

A read, output and halt each take separate steps. Let
$Q(r)=9+5(r-1)+9r(r-1)/2$ be the tree length for a single one among
$r$ inputs. At each branch the all-zero sibling of height $i$ costs
$9i$. Through fifteen inputs put the one at row 1 and read that row.
The tree wins since $Q(n)<75n$; at $n\ge2$ the table is nonsymmetric.
At one input the single branch is emitted directly.

For $n\ge16$ split the inputs into unsigned integers $x,y$ of widths
$k=\lfloor n/2\rfloor$ and $r=n-k$, and output one exactly when $x=y$.
The table is nonsymmetric: setting the low bit of each integer gives
one, while setting two bits of $y$ alone gives zero. After reading $x$
there are $w=2^k$ distinct one-hot subtables. The tree costs
$wQ(r)+5(w-1)$. At the preceding vector level every one of the $w$
child selectors must occur. Each selector has at least $3w-7$ characters
by the selector spelling (the penultimate argument is shortest).
Already $3w-7>Q(r)+5$: at $k=8$ the two sides are 761 and at most 378,
and $Q(k+2)+5<2(Q(k+1)+5)$ thereafter. Thus the generator emits the
tree. On the all-zero input every branch distinguishes its children,
so the interpreter reads once per level, prints one and halts in $n+2$
steps. At 16 and 17 inputs the emitted trees measure 77,051 and 96,763
characters and take 18 and 19 steps respectively.
