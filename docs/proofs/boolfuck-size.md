# Boolfuck worst-case source size

With $n$ inputs, $T=2^n$, $b=\max(0,\lfloor(n-3)/2\rfloor)$ and
$m=n-b$, the longest emitted program has

$$3T/2+23\cdot2^b+2^{m+1}+11m-9$$

characters. The stored lookup is always a candidate, so it bounds the
race; tables that attain it choose the lookup.

## Upper bound

Over $k$ essential inputs the lookup stores the table, complemented when
it holds more ones than zeros, so its stored ones plus the one-character
flip are at most $T/2$.

- Each of the $2^b-1$ branch nodes costs 22 characters: a read with its
  else flag (11), the one-side guard (4), the else guard (4) and the
  merge (3).
- A leaf of $2^m$ entries costs one move per entry from its first 1 to
  the end of the block, plus one past it to its read region: at most
  $2^m+1$ moves plus its ones. An all-zero leaf costs nothing.
- Walked input $k$ costs $11+2^k$: read, guard, $2^k$ moves and seven
  discarded bits, so $11m+2^m-1$ in all.
- The return over $2^m+1$ cells and the 13-character printer cost
  $2^m+14$.

Summing gives $T+2^b+T/2+22(2^b-1)+11m+2^m-1+2^m+14$, which is the
formula. An ignored input costs 8 characters in place of at least 12.

## Attainment

Every leaf block opens with a 1 and holds half its entries as ones
(`resource_witnesses.size_witness`): each leaf pays its full move count,
the table holds exactly $T/2$ ones and is not complemented, and every
input is essential. These tables reach the bound at every tested arity
through $n=16$, and exhaustive enumeration gives the same maxima (32,
50, 75 and 114) for $n\le4$.
