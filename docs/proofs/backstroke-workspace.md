# Backstroke workspace

The tape stores instruction IDs assigned in source order. Permutations
reorder the tape without copying entries. The pointer stays within
the original tape, and the workspace model also charges the halt
and output flags.

From seven inputs the bound is the source's cell count $C$ times
$\lceil\log_2(C+1)\rceil$: an ID never exceeds the number of distinct
instructions. The block route over $2^H$ blocks of $L=2^w$ rows has
$C=3(n+L)+2^{H+1}+2$ cells, with $T=2^{H+k}wL$ for $k=\log_2 w$.
Charge each cell group $\log_2$ of the largest group plus two bits.
The $2^{H+1}$ block cells cost $O(2^H(H+w))$: the depth-zero block
routers list all of them, so $2^H H=O(S)$, and $2^H w\le T/L$. The $3L$
region cells cost $O(L(w+H))$: each $J$ router lists all of them, so
$Lw=O(S)$, and $LH\le L\log_2(T/L)\le T$. A linear source $S$ makes
both $O(T)$. Smaller positional and counted tables have at most
$4n+1$ cells total.

A shared diagram has one pair of router cells per distinct subtable.
At remaining height $h$, there are at most
$\min(T/2^h,2^{2^h})$ distinct subtables. Let
$k=\lfloor\log_2 n\rfloor$. The sum over $h\ge k$ is bounded by
$2T/2^k=O(T/n)$ by the geometric series. For $h<k$, each level
has at most $2^{n/2}$ subtables, giving another
$O(\log(n+1)\sqrt T)=O(T/n)$. The diagram therefore has
$O(T/n+n)$ cells with IDs of at most $O(n)$ bits each.

All layouts use $O(T)$ workspace, including the pointer and flags.

The source is linear too. Take the least power of two $w$ with
$2^w w\ge n$, so $L\le n^2$. A block's two instructions list $5L$
indices below $5L+3n$, $O(\log L)$ digits each, for $wL$ table bits:
$O(T\log L/w)=O(T)$ over all blocks. The block routers list under
$2^{H+3}$ indices in all, about $\log_{10}T$ digits each:
$O(2^H n)=O(Tn/(wL))=O(T)$, and the $k+w$ stage routers list $3L$
indices each, $O(L\log^2 L)=o(T)$. The shipped route is no longer.
