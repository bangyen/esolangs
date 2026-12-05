# Sonata average-case formulas

Choose the input row uniformly. Write $n$ for the input count and
$m$ for the essential count. If the mean peak text length is $P$,
mean peak written workspace is $8P+2$ bits. All reachable text is
ASCII, the text changes, and the stop and render flags each add
one bit.

Direct row rules, including unmasked constants, take two steps
and have $P=\max(n,2)$. The symmetric count layout takes
$3+3m/2$ steps on average and has $P=\max(n,2m+3)$.
Setup stores $m$ bits, two separators and $m+1$ table digits.
Counting transfers a one to the index or removes a zero, so the
text never grows. The mean strip count is $m/2$.

For a binary index let $k=m$ and $c=2+2^k$. For the pair-table
layout use $k=m-1$ and $c=3+2^k$, including the retained last bit.
In either case put $N=2^k$, $A=\max(n,c+k)$ and
$D=\max(0,N-1-(A-c))$. Then
$$
\mathbb E[S]=k+3+\frac{N-1}{2},\qquad
P=A+\frac{D(D+1)}{2N}.
$$
The projected index $R$ is uniform from zero through $N-1$.
Setup, answer selection and halt cost three steps. The $k$
doublings cost one each and $R$ table entries are stripped.
After a doubling, text length changes by the previous index
plus the next bit minus one. It can decrease only until the
index first becomes positive. The peak is therefore the largest
of the initial length $n$, setup length $c+k$ and fully indexed
length $c+R$. Summing the excess above $A$ gives the triangle.

For a masked layout let $p_j$ be the one-based position of
essential input $j$, and let $g_i$ range over the lengths of
the ignored runs before, between and after these positions.
With $N=2^m$ the exact mean steps are
$$
4+m+\sum_i(\lfloor g_i/512\rfloor+g_i\bmod512)+(N-1)/2.
$$
The mask consumes each ignored run in blocks of 512, followed
by single digits. If the block rule is absent, every run is
shorter than 512. Marking, setup, answer selection and halt
take four steps. Each retained digit takes one doubling and
the uniform row index $R$ gives the number of strips.

Setup has $2n+4+N$ characters. Between retained digits the text
only shrinks. Immediately after digit $j$ it has
$4+N+2(n-p_j)+\lfloor R/2^{m-j}\rfloor$ characters.
Put $U=\max(2n,\max_j[2(n-p_j)+2^j-1])$. The mean peak is
$$
P=4+N+2n+\frac1N\sum_{t=2n+1}^{U}
\max\left(0,N-\min_j[2^{m-j}(t-2(n-p_j))]\right).
$$
An empty set of positions gives $U=2n$ and an empty sum.
For each threshold $t$ above setup, its first attaining index
is the smallest over the retained boundaries, since every
boundary length is nondecreasing in $R$. This counts all
indices reaching $t$ without expanding their rows.
