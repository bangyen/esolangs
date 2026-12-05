# Lorry average-case formulas

Use the generator's projected table $t$, with $N=2^e$ rows for
$e$ essential inputs. The index $X$ is uniform on $0,\ldots,N-1$.
Let $m$ be the number of leading inputs selected for Horner
construction and $s=n+1$ the scratch depot. Add these prefix costs
for the modules present in the emitted plan.

| Module | Mean steps |
| --- | ---: |
| Drain an ignored depot $k$ among depots 1 and 2 | $4k+2+1/2$ |
| Add a unary weight $w$ from depot $k$ | $4k+2+(2w+5)/2$ |
| Add a Horner bit from depot $k\ne1$ | $4k+2+7/2$ |
| Scale the current index by $w$ | $4s+8+[(4s+2w+6)+w(4s+8)]\mathbb E[X_{\rm in}]$ |

A test with its opener costs $4k+2$. A set bit executes the
body once, including the closer. A scale uses a six-command
initial test and a $4s+2$-command scratch test. The outward
transfer spends $4s+2w+6$ commands per old index unit. Returning
its $w$ scratch units spends $4s+8$ per unit. After $j$ leading
bits, the mean incoming index is $(2^j-1)/2$. Scale by two
between Horner bits and by $2^{e-m}$ before the trailing unary
weights if that scaling is emitted. A sole essential bit at
depot 1 supplies the index directly, with no add.

Let $J$ be the last index where $t$ changes, or zero for a
constant. Add $10t[0]$ for the initial answer and
$$\sum_{j=1}^J\left[
6\Pr(X\ge j-1)+(1+10[t[j]\ne t[j-1]])\Pr(X\ge j)
\right]$$
for the nested chain. Link $j$ tests when $X\ge j-1$ and
executes its body and closer when $X\ge j$. Each probability
is a uniform tail. If the drain is emitted ($J<N-1$), add
$8+6\mathbb E[(X-J)_+]$, where
$\mathbb E[(X-J)_+]=(N-J-1)(N-J)/(2N)$. This includes the
drain's final unsuccessful withdrawal. The final transfer and
dump add $11+7\Pr(t[X]=1)$. The sum gives the exact mean steps.

For workspace, write $b(z)=\max(1,\mathrm{bitlength}(z))$.
For each projected index initialize only its essential depots
with its bits, setting ignored depots to zero. Compute three
peaks $P,A,H$ for the head index, fuel in the tank and sum of
allocated depot widths. Initialize the depot sum to $n+1$.
During the emitted route, a move with fuel uses one unit and
extends right with zero if needed. A deposit with fuel uses
one unit and increases the destination except at depot zero.
A withdrawal at home always adds one fuel. Elsewhere it
transfers a unit only from a positive depot. An opener with
an empty tank skips its body. A closer with fuel repeats its
body. Either bracket consumes one fuel when positive. Update
the depot sum by replacing the old width on a write, or by
adding one on extension.

Let $W$ indicate a depot change or extension on this route.
Let $g$ count ignored depots among existing depots 1 and 2.
Other ignored depots stay at input bit width and are never
tested. The preliminary drains of depots 1 and 2 have the
same head and tank peaks for either bit: the largest tank
holds $2k$ at home before the outward move. Testing a set bit
changes a one to a zero of the same width, and the paths
rejoin with identical tank and index. Thus the conditional
mean width of written depots is $H$ if $W$ is true, and
$H(1-2^{-g})$ otherwise.

Average
$$b(L)+b(P)+b(A)+1+H\bigl(1-(1-W)2^{-g}\bigr)$$
over the $N$ projected indices for exact mean written workspace.
Here $L$ is the command count, reached at exit. The head and
tank change on every row and the dump writes one flag. The
input is loaded at entry and has no runtime cursor component.
