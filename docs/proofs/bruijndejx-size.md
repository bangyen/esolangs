# Bruijndejx worst-case source size

The generator builds the shorter of the shared and inline programs. The finite
proofs in `sharing_bound.py` and `test_size_proof.py`, together with the small
exhaustive cases, cover one through 138 inputs. The following argument proves
that the same shared-tree bound is attained for every larger arity.

## Node counts

For height $i$ let $c_i=\min(2^{2^i},2^{n-i})$ be the cap on distinct bodies.
Choose the largest $k$ with $2^k\le n-k-2$, and put
$L=2^k$, $C=2^L$, $P=2^{n-k-2}$. Then $L\ge128$ and $C\le P\le C^2$.
The witness uses every mask through height $k$, then $P$ distinct ordered
pairs, then a cycle of $P$ pairs of those parents. All higher nodes have
distinct positions. Its counts equal the caps everywhere except possibly at
$k+1$, where the cap is $\min(2P,C^2)$ and the count is $P$.

Here is why these counts maximize the upper bound in `size_terms`.
Across a link with $c$ children and $p$ parents, at most
$s=p-|p-c|$ children are named. Each name needs at least two references.
There are at most $2p-c+s$ named references. Equal child pairs lose one
reference each. The implementation also deducts the unavoidable uses of
short names. For a prefix of $a$ short names among $H=c_i$ possible children,
the complete set of $H^2$ pairs uses each name $2H-1$ times. Each omitted
pair removes at most two uses from that prefix. This leaves at least
$\max(0,2p-2H^2+a(2H-3))$ uses beyond the first two per name. Absent and
singly used children can fill any unused prefix slots in this inequality.

At each integer threshold $t$, encode a node count by one bit, set when the
count reaches $t$. Summing the bits recovers the count, and summing adjacent
bit differences in absolute value recovers the absolute count difference.
The upper bound maximizes each threshold independently. Write $w_i$ for
the maximum name width on link $i$, and $d_i$ for three times the average
width deficit in its name band. This deduction is valid even for a partially
used band, since names are issued shortest first. Set
$A_i=2(w_i+1)$ and $D_i=3w_i+4-d_i$.
The link scores for child and parent bits $00,01,10,11$ are respectively
$0,A_i,-D_i,D_i$. Each active height adds two for its operator. An active
parent also loses $F_i(t)$ on the incoming link for forced equal pairs and
extra short references. Use $A_0=F_0=D_n=0$ at the endpoints.

## Width inequalities

There are $B_w=51(64^w-1)/63$ names of width at most $w$. The average width
deficit is largest for the prefix ending at the first name of a new width.
Removing shorter initial names or adding more names of the final width
decreases it. Hence $0\le d_i<3\cdot64/63$ by summing the geometric series
of earlier thresholds. For width one the deficit is zero, so the cap
$2w_i+3$ in the implementation never binds.

The band sizes $m_i=\min(c_i,c_{i+1})$ are the full mask counts through $C$,
then $P,P/2,\ldots,1$. Hence $m_{i+1}\le m_i^2$ and
$w_i\le w_{i+1}\le2w_i$, since $B_w+B_w^2\le B_{2w}$.
If $d_i>3$, then $w_i\ge2$ and
$m_i<\sum_{j<w_i}B_j<2B_{w_i-1}$. The next cumulative count is then at most
$B_{w_i}+4B_{w_i-1}^2\le5B_{2w_i-2}<B_{2w_i-1}$.
In either case,
$2+2D_i-D_{i+1}\ge0$. For $d_i\le3$ use $w_{i+1}\le2w_i$. For $d_i>3$
use $w_{i+1}\le2w_i-1$.

On the decreasing side, $m_{i+1}\le m_i$ implies $D_{i+1}-D_i<5$.
Widths increase by at most one here. At equal widths the difference is at
most $d_i$. If the width increases and $d_i>0$, band $i$ began no later
than $B_{w_i-1}$, so $2m_i>B_{w_i}-B_{w_i-1}$. Consequently
$d_i\le3\sum_{j<w_i}B_j/m_i<1$, giving the claimed inequality.

## Maximizing each threshold

The eligible heights form one interval $[a,b]$, because the caps first
increase and then decrease. $F_i(t)=0$ whenever the child is eligible because the unequal-pair limit $H(H-1)$ is at least $H$ on these links, and every
short-prefix cutoff $2H^2-a'(2H-3)$ is at least $3H$ for $a'\le H$.
At any threshold,
$F_i\le w_i+1+2(w_i-w_{i-1})\le2w_i+1$, allowing one equal-pair charge
and two references per crossed width. The first band crosses no widths.

An active bit can be extended one eligible height downward with positive
gain. With an inactive left neighbor the gain is
$A_{i-1}+2-F_{i-1}+D_i-A_i>0$ by the preceding bounds.
An active left neighbor replaces $A_{i-1}$ in this gain by
$2D_{i-1}\ge A_{i-1}$. Thus any nonempty pattern can first fill down to $a$
from its rightmost bit. Extending that run upward adds
$2+2D_i-D_{i+1}\ge0$, since its child is eligible. A nonempty optimum can
therefore fill the whole interval.

If $t\le P$, the interval contains heights $k+1,k+2$, so $b\ge k+2$.
The last two bits alone score
$A_{b-2}+4-F_{b-2}+D_{b-1}-D_b>0$. The first three terms give at least five, and $b-1$ is on the decreasing
side (or $D_b=0$ at the root). Thus the full interval wins.
For $t>P$, only height $k+1$ can be eligible. Its score is at most
$A_k+2-D_{k+1}\le d_{k+1}-w_k<0$, since $w_k\ge4$.
The maximizing bits at every threshold are exactly realized by the
witness counts above, with ties harmless.

## Attaining the spelling and winning the race

Below the boundary, all ordered pairs occur and every child is shared.
Their equal-pair and short-prefix deductions are exact. At the boundary,
first spell the cycle $(i,i+1\bmod C)$ to introduce each name in order.
If $P=C^2$, use all remaining ordered pairs. Otherwise $P\le C^2/2$ since
$P$ is a power of two. More than $3C/4$ boundary names have the widest
width. Indeed $L\bmod6$ is two or four, so the last width threshold below $C$
is less than $C/4$ and the next exceeds $2C$. Earlier levels issued fewer
than $C$ names. Among the widest names there are at least $P-C$ unused
unequal ordered pairs even after reserving the cycle, since
$(3C/4)(3C/4-1)\ge C^2/2$. Fill from those pairs. Every shorter name
then occurs exactly twice. Above this layer, the outer cycle uses every
named parent twice and all higher bodies are inline. This realizes every
spelling charge. A band is fully named or has no names, and each shared
reference lost to an equal pair was deducted. In the partial boundary
case all short prefixes have size below $C/4$, so their extra-use cutoffs
exceed $2P$ and there is no equal-pair charge.

Finally the witness assigns expensive inline masks to their most frequent
slots, preserving the first-encounter order of the slots. Let $I_h$ be
the mean inline body length over all masks of height $h$. Then $I_0=3$ and
$I_h=2+(2-1/2^{2^{h-1}})I_{h-1}$. A body with $r$ rows has length at most
$5r-2\le2\cdot2^r$ for powers of two $r$. Hence $I_h\ge2I_{h-1}$ and
$I_k\ge3L$. There are at least $2P$ boundary-mask occurrences inline.
Ordering uses and costs together gives at least their mean product, so
the inline size is at least $6LP$.

The shared tree has fewer than $5P$ bodies, at most $3P$ declarations and
at most $10P$ references. Its names have width at most $3L/8$ since
$3P\le3C^2<B_{3L/8}$. Its size is at most
$46+10P+13P(3L/8+2)<6LP$ for $L\ge128$.
The generator therefore emits the shared witness at its proved ceiling.

## Best-case bounds

Either constant attains all three minima on every row. It emits $2n+16$
characters and takes $8n+3$ steps. Writing $b$ for bit length, its
workspace is $b(2n+10)+4b(2n+8)+b(n)+5$ bits.

Every layout spells at least one operator per input level, two
characters each, and a three-character leaf. The shorter reader header
is the thirteen-character I declaration. The constant uses it once,
then one leaf and $n$ copies of `I.`. Naming a residual still spells
its body in its declaration.

A fold applies I, resolves its name, binds one argument, peels three
applications, reads and resolves the selected index: eight steps.
A fork adds one application and one binding. A named child adds a
lookup. Every run crosses all $n$ levels, then peels the leaf
application, prints and halts.

The parser numbers terms from zero in postfix order. For the constant,
the header occupies terms 0 through 7, the leaf ends at 10, and each
fold adds a reader reference and an application. The entry term
$E=2n+10$ is the largest. The term component includes the done bit,
so its peak is $b(E)+1$. The first reader binds the child at $E-2$;
each subsequent child is smaller and every child starts in an empty
environment. The environment peak is thus $B=b(E-2)$. Immediately
before each read the argument list holds header indices at addresses
0, 1 and 2, each closing over that reader's environment. Their own
addresses cost four bits together; the argument peak is $4+3B$.
Earlier partial lists, the initial child argument and the leaf's halt
argument all fit. The cursor consumes $n$ digits.

For any nonconstant layout the entry $E'$ is again the last term.
It has at least $n$ reader references and $n$ applications across the
level bodies, both three-term leaves, and the nine-term Q header.
Thus $E'\ge E+4$, even with shared declarations. At the root an I
application binds its child at $E'-2$. A Q application binds both
children, including the last-spelled child at $E'-3$ (followed by
the Q reference and two applications). The first reader's environment
therefore costs at least $B$. At its read the same three index closures
copy that environment into the priced argument list. Their addresses
cost at least four bits in either header. Together with the entry term
and final cursor this gives the constant's workspace floor.
