# Unlambda workspace

Three routes ship, and the ledger prices each; all are linear in $T$.
The pair list peaks at $216T+553$ bits on its worst row whatever the
table (14,380 with the input cursor at six-input majority). The pair
tree holds its term three times at the peak, $48P-96n-215$ bits for
weighted term size $P=O(T)$. The rest of this note bounds the remaining
route, the tree of bound shares.

That tree charges the term and at most one copy of its
largest bound share for each of the $n$ active input levels. With
largest bound share $S$, that contribution
is $16(P+nS)$ bits. The continuation and input cursor terms outside
it cost $O(n\log(n+1))$ bits.

For a subtree with $h$ inputs left, the unbound decision tree costs
$O(2^h)$ characters. Each fork has constant overhead. A folded leaf
reads the $r$ inputs it owes with $r$ delayed reads, costing $4r+4$
characters in place of
a full subtree of $2^r$ rows. The folded leaves are disjoint.
Replacing a branch by a share reference does not increase that
envelope, and a new binding is selected only when its full spelling
is no longer than the unbound candidate. Weighted leaves count at
most twice per character, so the selected root has $P=O(T)$.

From eleven inputs a share must start at depth at least
$\lceil\log_2 n\rceil$. Its own term, including its nested bindings,
therefore covers at most $T/n$ rows and has $S=O(T/n)$.
Substitution into the formula gives $O(T)$ workspace. Smaller arities
keep the original binding race. The shortest-source upper bound still
uses the same five-input subtree candidates: from eleven inputs they
all lie below the share cutoff.
