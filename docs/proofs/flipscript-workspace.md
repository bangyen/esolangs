# Flipscript workspace

When the bank index would exceed exact binary64 jumps, scan the
projected table in reflected Gray order. Store a match bit for each
input and a flag for each suffix of match bits. The terminal flag
is one. Every other flag is the product of its match bit and the
flag for the suffix to its right.

A Gray transition flips only bit $k$. Invert its match bit and
recompute flags $k$ through zero. They stay exactly zero or one.
The zero flag index covers every input. When that flag is one,
the instruction pointer turns to the preceding output and stop commands. Ignored
slots are still consumed without contributing match bits.

For $m$ essential inputs, transition rank $k$ occurs $2^{m-k-1}$
times. Summing the $k+1$ recomputations gives fewer than $2T$
assignments for $T=2^n$. Each index name uses $O(\log(k+2))$
letters, so the same geometric sum bounds source size by $O(T)$.
More concretely, the scan uses at most $6T+3n+4$ steps and
$256T$ characters. The runtime stores $O(n)$ flags and inputs,
whose names total $O(n\log(n+1))$ bits. Direction and the cursors
fit within the same bound. The direct bank lookup and shared
diagram retain their smaller workspace at addressable arities.
