# Packed workspace in Globe and Turing Code

From sixteen inputs let $q$ be the largest power of two at most
$n/2$. The first candidate packs $q$ rows per symbol, or the entire
projected table if it has fewer rows. Then $n/4<q\le n/2$ and the
initial data uses at most $T/q+1$ symbols for $T=2^n$.

Globe substitutes a child symbol for each parent symbol. Filtering
only deletes symbols. The balanced seed layout also uses at most
one seed in progress, in addition to its emitted data. The state,
counter and inputs use $O(n\log(n+1))$ bits. Turing Code rewrites a
packed symbol in its own tape slot or erases it. Its sweeps allocate
no additional tape slots. The head fits the input and table extent.
Either parser assigns identifiers of $O(n)$ bits: with $M$ projected
rows the entries across all packing levels sum to at most $2M$,
and the other symbols belong to the input and control stencil.
The data and fixed-size fields therefore charge $O(T)$ workspace.
Any later candidate packs at least as many rows per symbol.

The first candidate's tape has at most $T/q+1$ tokens of at most
$q+3$ characters. Its dictionary at each level contains at most
$2^q$ symbols. Across the smaller levels, the number of possible
symbols is bounded by $\sum_{j<\log_2 q} 2^{2^j}<2^q$.
Globe writes at most two rules per symbol; Turing Code writes at most
three. A rule has at most $3(q+3)+12+2\lceil\log_2(n+1)\rceil$
characters, counting identifiers, delimiters and state names.
The header and input control are bounded by $64n\lceil\log_2(n+1)\rceil$.
Together these terms fit below $32T$ for $n\ge16$:
the tape costs at most $2T$, the dictionary at most
$6\cdot 2^{n/2}(2n+24)$, and the input control at most $T$.
The dictionary bound holds at sixteen and its ratio to $T$ decreases
thereafter. Globe's greedy race decreases the sum of header symbols
and decoder rules, and Turing Code compares complete tape bodies.
