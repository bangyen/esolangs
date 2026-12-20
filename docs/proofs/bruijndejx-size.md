# Bruijndejx worst-case source size

The generator builds the shortest of the shared tree, the inline tree and
three flat lists, which leave $c=1,2,3$ inputs to the residuals they name.
Through five inputs the tree ships on the worst tables: the sizes are
exhaustive through $n=4$, and `sharing_bound.py` proves $n=5$.

## The list

The list at $c$ is `Q=..;`, `I=..;`, `a=STEP;`, one declaration a distinct
residual, then

$$e_{m-1}\ \ldots\ e_1\ e_0\ \texttt{[0][[1]][[0]]a.a.\ldots a.:}$$

with $m=2^{n-c}$ names, row 0 last. A missing dot is added at the end of the
expression, so the last item is applied to $e_0$, then $e_1$, and so on.
`STEP k d s = k (W d) (? s (d s) s)` with `W d f = d (d f)`. The chain starts
from `d = K`, which drops one entry, and `s` the identity, so after $i$
levels `d` drops $2^i$ entries and `s` reads $i$ bits to pick one of $2^i$.
The chosen residual reads its $c$ inputs, writes and halts on `*`, so the
entries after it never run.

## Its size

Each level costs two characters and each entry its name and a space, less one
for the last. With every input essential and every residual present the size is

| $c$ | Entries | Size |
| --- | --- | --- |
| 1 | $T/2$ of two characters | $T+2n+106$ |
| 2 | $T/4$ of two characters | $T/2+2n+240$ |
| 3 | $T/8$ of two or three characters | $359T/1024+2n+3260$ |

For $c=3$ the 256 residuals take the names after `a`: 50 of one character and
206 of two, shortest to the most frequent. The 50 most frequent cover at least
$50/256$ of the entries, so the entries cost at most
$3T/8-\frac{50}{256}\cdot\frac T8=359T/1024$, with equality when all are
equally frequent.

No table costs a list more. A residual that is absent removes its declaration
and its references. A body referenced once less either keeps its declaration,
or returns inline and removes its name three times. Later names only
shorten. An ignored level above the cut halves the entries, which saves at
least $T/2$, $T/4$ or $T/8$ characters against at most 31 for its own step
and `I`.

## The maxima

Take every residual of $c$ inputs equally often in a fixed shuffle
(`resource_witnesses.py`), with $c=1$ for $n=6..8$, $c=2$ for $n=9..14$ and
$c=3$ from $n=15$. The generator emits the size in the table on each at
$n=6..20$: the trees and the other lists are longer there. Every table is
bounded by the same list, so these are the worst sizes.
