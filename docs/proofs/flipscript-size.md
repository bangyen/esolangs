# Flipscript's worst-case source size

Let $W(n)$ be the maximum number of emitted characters and $T=2^n$.
The finite maxima are exact through 20 inputs. For every larger $n$ the
ledger ceiling $F(n)$ satisfies $0\le F(n)-W(n)=O(T/n)$. The worst size
per truth-table row has lower limit $\tfrac32\log_{10}2$ and upper limit
$\tfrac52\log_{10}2$ (about 0.452 and 0.753 characters).

## Counting the emitted jumps

At height $j$ there are at most $a_j=\min(2^{n-j},2^{2^j}-2)$ distinct
nonconstant nodes. Write $a_0=0$. The constant read runs and outputs use
at most $s_0=2n+1$ lines. Put $s_j=s_{j-1}+2a_j$ and let $d_j$ be the
decimal width of $s_j$. The initial line, terminal reads, two outputs and
stop cost at most $28(n-1)+37$ characters, including separators. A
constant table also fits this allowance for $n\ge2$.

Each node emits a read and a jump. When both children are newly encountered
internal nodes, they occupy consecutive entries in zero/one order, and the
jump is `jump X*2+z`. This costs 24 characters including the read and
both newlines, plus the digits of $z$. A different jump can cost at most
$d_{j-1}+1$ extra: both target lines are in the lower suffix, and reversed
targets add two characters. For actual counts $P,C$ on consecutive layers,
at most $\min(P,2P-C)$ parents need this allowance. Each internal child
first occurs under a first occurrence of its parent. All $C$ first visits
are therefore represented by the $2P$ emitted child slots.

Count the zero offsets backwards within a layer. The $k$th parent from its
end has $z\le s_{j-1}+2k$. At full capacity, summing these decimal widths
over all layers counts each odd number from $s_0+2$ to $s_n$ once.
At partial occupancy, the mean over the first $P$ offsets is at most
the full mean $b_j$. Thus charge $(24+b_j)P$ and the revisit allowance
above. Increasing $P$ by one can lose at most $d_j+1$ in the parent
layer. It gains more than that locally: $b_j>d_j-2$. Indeed the fraction
of offsets below any decimal cut $10^i$ is at most $10^i/s_j$, since
$s_{j-1}+2k\ge k s_j/a_j$. Summing over the cuts below or equal to $s_j$
loses fewer than $10/9$ digits on average. With the revisit count clipped
at zero outside feasible profiles, the total charge is nondecreasing
in every count. Substituting all $a_j$ gives `_jump_ceiling`.

## Tables approaching the ceiling

Choose the largest height $h$ where all $c=2^L-2$ nonconstant masks fit,
with $L=2^h$ and $p=2^{n-h-1}$ parent positions. Then $c\le2p$ and
$p<(c+2)^2-2$. Since $p$ and $(c+2)^2$ are powers of two,
$p\le(c+2)^2/2$. Hence $L=\Theta(n)$ and $p=T/(2L)=\Theta(T/n)$.

List the masks in numerical order. If $c>p$, make $c-p$ consecutive
pairs of fresh masks, then pair each remaining fresh mask with rank zero.
Here $c=2p-2$, so only two jumps need wide differences. If $c\le p$,
start with $(0,1)$ followed by $(i,0)$ for $2\le i<c$. Fill the
remaining positions with pairs of positive ranks in decreasing order of
their absolute difference, taking both orientations. There are enough
pairs at distance at least $\lfloor c/8\rfloor$: the positive ranks alone
supply $(c-1-g)(c-g)$ ordered pairs at distance at least $g$, which exceeds
$(c+2)^2/2$ for $g=\lfloor c/8\rfloor$ and $c\ge254$. Concatenate the
paired masks. All $p$ pairs are distinct, so every higher position is
distinct. Every mask is present, so every lower layer is complete.

For any layer of $P$ parents, the zero offsets from its end are at least
$2k-1$, $1\le k\le P$. Their total digit count is at least
$P\log_{10}P-O(P)$ by summing $\log_{10}k$. From the root through the
$p$ pairs the layer sizes are $1,2,4,\ldots,p$ and the whole diagram has
$O(p)$ lines. Summing either the lower or upper digit charges gives
$2p\log_{10}p+O(p)$, since $\sum_{i\ge0}(i+1)/2^i$ converges.

Above the $p$ pairs both children are fresh. At the pairs themselves the
long differences contribute $\min(p,2p-c)\log_{10}c+O(p)$ digits in both
the ceiling and the witness. For $c\le p$ the initial rank differences
$1,2,\ldots,c-1$ lose only $O(c)$ against their widest spelling, and the
remaining differences are at least $\lfloor c/8\rfloor$. At height $h$,
zero offsets contribute $c\log_{10}c+O(c)$. Put $m=2^{L/2}-2$.
The complete layer contains every ordered pair of the $m$ internal
children. At each positive rank distance $i$ there are $2(m-i)$ pairs.
Their differences of $2i$ collectively lose only $O(m^2)$ digits against
width $\log_{10}m$, because $\sum_{i=1}^m\log(m/i)=O(m)$. The $O(m)$
diagonals and terminal pairs also fit this error. Thus the layer adds
another $\tfrac12 c\log_{10}c+O(c)$ difference digits. All lower layers
together use $O(m)$ nodes and $O(m\log c)=O(p)$ characters. Fixed syntax
and terminal reads cost $O(p)$. These estimates apply to the witness and
the ceiling, proving the additive gap.

Writing $r=c/p$ and $u=(\log_2 p)/L$ gives the normalized result

$$
\frac{W(n)}{T}=\log_{10}2\left(u+\tfrac12\min(1,2-r)+\tfrac34r\right)+O(1/n).
$$

Along any subsequence where $r$ tends to a positive limit, $u\to1$.
When $r\to0$, every limit of $u$ lies in $[1,2]$. The lower endpoint
for $W/T$ is attained in the limit with $p=2^{L+\lfloor\sqrt L\rfloor}$,
and the upper with $p=2^{L-1}$. The exact finite maximum above 20
inputs remains open. At 21 inputs the emitted witness has 6,370,395
characters against a ceiling of 6,573,083. At 22 the figures are
10,668,282 and 10,964,027.
