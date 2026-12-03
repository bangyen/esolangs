# FRACTRAN's worst emitted length

Let $T=2^n$ and let $C$ count the maximum number of internal states. The
worst source length in characters satisfies

$$
W(n)=C\bigl(4n\log_{10}2+\log_{10}(n\log n)\bigr)+O(T/n).
$$

The ledger gives an integer ceiling $F$ with $0\le F-W=O(T/n)$.
Exhaustive generation gives 14, 40, 74 and 138 characters at one
through four inputs. The exact maximum above four remains open.

## Counting the fraction text

Let $h$ be the largest height with $h+2^h\le n$, using zero for one
input. Write $L=2^h$, $B=2^L$ and $P=T/(2L)$. Each depth has at most
one state per prefix and one per distinct subtable with unequal halves.
The position caps above height $h$ sum to $2P-1$. Below and including
$h$, the unequal-half counts telescope to $B-2$. Thus $C=2P+B-3$.
For large $n$, $B/2\le P\le B^2/2$, $L=\Theta(n)$ and $C=\Theta(T/n)$.

Prime number $k$ has at most $d(k)=\operatorname{digits}(2k\,\mathrm{bl}(k))$
digits. Put $D=d(1+n+C)$ and $I=d(1+n)$. The starting product costs at
most $D+n(I+3)$, and clearing all unread inputs costs at most $n(I+3)$.
The two fractions per state name that state twice, name both children,
and use an input prime, two spaces, two slashes and a multiplication
sign. Printing a small product directly only shortens the guard. The
constant routes also fit the starting-product and cleanup allowances.
Hence $F=D+2n(I+3)+C(4D+I+5)$ is an upper bound. The prime-width
estimate follows from (3.13) and direct inspection for $k<6$.
[Rosser and Schoenfeld, p. 69](https://projecteuclid.org/journals/illinois-journal-of-mathematics/volume-6/issue-1/Approximate-formulas-for-some-functions-of-prime-numbers/10.1215/ijm/1255631807.pdf#page=6)

## Delaying the short state names

For $n\ge3$, take the $H=\sqrt B$ half-words in numerical order. Rank
all $B$ words by the larger of their two half-word ranks, breaking ties
as in `paired_words`. The first $j^2$ words contain exactly the ordered
pairs of the first $j$ half-words. When $P=B/2$, concatenate the words
in rank order, paired consecutively. Otherwise put $s=P/B$ and emit
all ordered pairs $(x,x\mathbin{\mathrm{xor}}a)$ for $1\le a\le s$,
in increasing order of the larger word rank. Every pair is distinct,
and every word occurs $2P/B$ times. All pairs and all their ancestors
have unequal halves and are distinct at their depth. All smaller words
appear, so every unequal-half state is reachable, attaining $C$.

The generator assigns primes in left-first postorder. Before it visits
a word of rank $r\ge2$, every pair confined to the first $m$ words has
its own state, where $m$ is the largest power of two at most $r$. There
are $m/2$ such pairs in the consecutive case and
$m\min(s,m-1)$ in the XOR case. Both are $\Omega(P(r/B)^2)$.
Before a half-word of rank $j$ appears, only words of rank at least
$j^2$ can introduce it. Thus its state, when it tests at that level,
has prime index $\Omega(P(j/H)^4)$ for $j\ge2$.

Against the ceiling width $D$, prime $k$ loses at most
$O(1+\log((1+n+C)/k))$ digits. Indeed $p_k=\Theta(k\log k)$ by
(3.12–13) of the cited paper. For $k\ge\sqrt{1+n+C}$ the logarithmic
factors have bounded ratio, and below that cutoff the rank ratio
absorbs the extra factor. Summing $\log(b/i)$ over $1\le i\le b$
costs $O(b)$ by integration. Apply this to the four state names per
node as follows.

- Denominators use each state twice. Their total width loss is $O(C)$.
  Above the word pairs every child state is referenced only once there,
  giving the same bound for those numerators.
- The pairs refer to each word rank $2P/B$ times. The rank bound and
  log sum lose $O(P)$ digits. The $H$ equal-half words can skip to
  cheaper targets, losing at most $O((P/H)D)$ extra.
- In the full word alphabet each half-word occurs in at most $2H$ child
  slots. Its fourth-power rank bound still sums to $O(B)$ lost digits.
  The $\sqrt H$ equal-half ranks (at large $n$) cost at most
  $O(H^{3/2}D)$ extra. Charging ranks zero and one their full width
  in both sums also fits $O(P)$.
- The remaining levels have $O(H)$ states. Even charging both child
  slots their full width loses only $O(HD)$. All these error terms
  fit $O(P)$ since $D=O(\log B)$ and $P\ge B/2$.

At depths at least $n/2$ an input prime has $I-O(1)$ digits. The
earlier depths have fewer than $2^{\lceil n/2\rceil}$ states in total.
Thus guard digit losses also sum to $O(C)$. All guards are factored
once even the smallest state prime exceeds 256. The unused header
and cleanup allowance is $O(nI)$. Together these estimates prove the
additive gap. Since $D=n\log_{10}2+O(1)$ and
$I=\log_{10}(n\log n)+O(1)$ they give the displayed expansion.

The lower and upper limits of $W/T$ are respectively $4\log_{10}2$
and $8\log_{10}2$. Up to a vanishing error the ratio is
$4\log_{10}2\,(n/L)(1+B/(2P))$. If $B/P$ stays bounded away from zero,
$n/L\to1$. If $B/P\to0$, every limit of $n/L$ lies in $[1,2]$. Taking
$n=L+h+\lfloor\sqrt L\rfloor$ or $n=L+h$ attains the two endpoints
as $h$ grows.

At 18 and 19 inputs the emitted witnesses have 971,939 and 1,975,101
characters. The corresponding ceilings are 1,188,979 and 2,368,639.
