# REFRACTRAN's worst emitted length

The default generator's maximum is 65, 179, 445 and 907 characters at one
through four inputs, by exhaustive generation. Above four, the ledger gives
an integer ceiling within $O(T/n)$ characters of the maximum, where $T=2^n$.
The maximum number of emitted fractions is exact at every arity.

## Counting swaps

Let $h$ be the largest height with $h+2^h\le n$ (zero for one input),
$c=2^{2^h}$ and $q=T/2^{h+1}$. Above height $h+1$ there are at most
$q-1$ decision nodes. Each has at most one swap controlled by a child
rail and two by an input times a child rail. At each remaining height
$r$, put $b=2^{2^{r-1}}$ and $u=b-2$. At most $2^{n-r}$ positions
can name distinct ordered pairs of unequal child functions.

| Zero arm | One arm | Distinct pairs | Swap controls |
| --- | --- | ---: | --- |
| nonconstant | nonconstant | $u(u-1)$ | $Z,XZ,XZ$ |
| nonconstant | one | $u$ | $Z,XZ,X$ |
| nonconstant | zero | $u$ | $Z,XZ$ |
| one | nonconstant | $u$ | $XZ,X$ |
| zero | nonconstant | $u$ | $XZ$ |
| literal | opposite literal | 2 | $X$ |

Here $X$ and $Z$ bound the input and rail primes, with $Z\ge X$.
In each row every swap from the next row fits a distinct control at
least as large. Fill positions from the top down. The signed parity
chain uses one node per height and fits the same slots (at the leaf its
arms are literals). Constants emit no fractions. Each swap prints four
fractions, including one final output swap. The first five maxima in
fractions are 8, 20, 48, 96 and 176, by census through four and the
eight four-bit blocks of `paired_rails(5)` at five.

For $n\ge6$, $c\ge16$ and $c/2\le q\le c^2/2\le(c-2)(c-3)$.
Thus all $q$ positions at height $h+1$ can take the first row.
Order the $m=c-2$ nonconstant words by the larger numerical rank of
their two halves, breaking ties by word value. If $q=c/2$, pair consecutive
ranks and append the last pair reversed. Otherwise cycle through offsets
$1,\ldots,\lfloor q/m\rfloor$ modulo $m$ from every rank and take the
next offset from the first $q\bmod m$ ranks. Visit pairs by increasing
larger rank. All $q$ pairs are distinct, unequal and cover all words.
Every upper node therefore has two distinct nonconstant children.
Every smaller word occurs as a half of a nonconstant word, so all
unequal pairs at heights $1$ through $h$ occur. This reaches every
counted swap and all $C=2q+c-3$ nodes.

## Counting characters

For target rails $a,b$ and control product $z$, a swap uses
$20+2d(11z)+d(az)+d(bz)$ characters, with $d$ counting decimal digits.
Use $a=2,b=3$ for the output swap. Input primes have rank at most $n+5$.
Target $i$ in allocation order has both ranks at most $n+5+2i$.
For $6\le k\le R$, $p_k<k(\ln k+\ln\ln k)$ gives
$p_k\le kf(R)/10$, with $f(R)=7(\mathrm{bl}(R)+\mathrm{bl}(\mathrm{bl}(R)))$.
The same bound covers the smaller ranks used here by inspection.
[Prime-width estimates](fractran-size.md#counting-the-fraction-text)

Use these bounds for $X,Z$. In each control class sum one digit per target
operand plus one for each power of ten it can reach. At threshold $t$,
only slots whose target $i$ satisfies $(n+5+2i)f(n+5+2C)z\ge10t$ can
contribute. Each target has at most one slot for $Z$, two for $XZ$ and
one for $X$ after mapping its swaps into the chosen row. The header uses
one initial digit, an input exponent per input, and one initial rail per
node. Pricing its rails by the same rank thresholds gives the ledger's $S$.

Write $D=\log_{10}Z=n\log_{10}2+O(1)$ and
$J=\log_{10}X=\log_{10}(n\log n)+O(1)$. At full widths, the header
rail and three swaps of a two-nonconstant-arm node cost $19D+8J+O(1)$.
Only $O(\sqrt c)$ nodes have literal arms or lie below the word layer.
Their full-width charge is $O(n\sqrt c)=O(q)$.

In left-first postorder the total width deficit of target primes is $O(C)$:
prime rank $k$ loses $O(1+\log((n+5+2C)/k))$ digits, each target occurs
a bounded number of times, and $\sum_{i=1}^b\log(b/i)=O(b)$. Upper
children also have bounded multiplicity. Before word rank $j\ge2$ is
first visited, $\Omega(q(j/m)^2)$ pairs have been allocated. Consecutive
pairs give this directly. For cyclic offsets with $s=\lfloor q/m\rfloor$,
at least $\sum_{d=1}^{\min(s,j-1)}(j-d)$ pairs stay within the first
$j$ ranks. Each word occurs $O(1+q/m)$ times, so the log sum costs $O(q)$.
A half-word of rank $k\ge2$ first appears at word rank at least $k^2-1$
and has at most $2\sqrt c$ word parents. The same log sum with the
fourth-power rank bound costs $O(c)$. Equal-half words can skip down to
an earlier prime. Charging those and the first two ranks their full
width costs $O(n(q/\sqrt c+c^{3/4}))=O(q)$. Inputs at depths at least
$n/2$ lose $O(1)$ digits each, and the earlier $O(2^{n/2})$ positions
lose $O(J)$ each. The header inputs and final swap also fit $O(q)$.
Thus both the witness and the ceiling equal $C(19D+8J)+O(T/n)$.
