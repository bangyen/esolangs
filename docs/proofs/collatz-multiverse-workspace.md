# Collatz Multiverse workspace

Write $T=2^n$ for the full table and $U=2^m$ for the table projected
onto its essential inputs. For $m\ge16$, a cell packs $q$ rows, where
$q$ is the greatest power of two at most $m/2$. The main array writes
at most $U/q$ cells, and its decoder at most $q2^q$. The code and
weight constants begin with at most $2^q+2m+3$ requested integers.
Each number's halving chain contains at most $m+1$ constants.
Narrow layouts capture the requested constants by line number
instead of writing their halving chains. Their pad lines write
only the same zero register.

Names, addresses and values have $O(n)$ bits, and input registers
take $O(n^2)$ bits. The packed route therefore uses
$O(n^2\sqrt{U}+nU/m+n^2)$ workspace. This is $O(T)$: when $m\ge n/2$,
$n/m$ is bounded, and otherwise $U\le\sqrt{T}$. A projection with
$m<16$ has bounded array and constant counts. Affine and constant
routes only use their small register sets.

The shared route's total distinct subtable count is $O(T/n)$.
At remaining height $h$, bound the count by
$\min(T/2^h,2^{2^h})$ and split at $h=\lfloor\log_2 n\rfloor$.
The upper heights sum geometrically to $O(T/n)$. The lower heights
contribute $O(\log(n+1)\sqrt T)$. The child target constants lie
within a constant multiple of the greatest level width, as do their
halving chains. Dispatch line constants add $O(n^2)$ registers.
With $O(n)$-bit names and values the shared workspace is also $O(T)$.

In the executable bound, $b=\max(n,\operatorname{bitlength}(L))+8$
for $L$ source lines bounds signed values and subscripts. Weight
and cell-code values are at most $2T$, addresses are at most
$2T+2L$, and shared dispatch adds at most one source span to the
current line. A generated array write is visited at most once.
The bound charges every distinct register name, and one cell per
array-writing line, plus four $b$-bit cursor and buffer allowances.

The packed source has at most $U/q$ value lines of length at most
$64+m$, $q2^q$ decoder lines of length at most 64, and two constant
lines per chain member of length at most $64+3m$ each. These terms
and the at most $64n(n+1)$ input and output characters fit below
$256T$ for $n\ge16$; the polynomial times $\sqrt U$ terms decrease
relative to $U$ from $m=16$. Smaller projections use the existing
four- or eight-row construction. Shared code wins only with fewer
source characters. All routes either fall through, jump forward or
exit, so their executed lines are bounded by $L$.
