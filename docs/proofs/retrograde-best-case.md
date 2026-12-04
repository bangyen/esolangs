# Retrograde best-case bounds

Constant zero on the all-zero row attains $2n$ source characters,
$2n+1$ steps and $b(2n)+b(n)+1$ written bits for every $n\ge1$,
where $b$ is bit length.

Every layout begins with $n$ input setters and $n-1$ right moves.
The prefix runs forward, ending at cell $n-1$. The generated tree
restores its entry direction and finishes at answer cell $n$, so at
least one more move must be present and executed. The final bit dump
costs one further step. Constant zero appends exactly one right move.

At forward exit the instruction cursor equals the parsed command count,
at least $2n$, and the pointer equals $n$. Both started at zero. The
dump also changes the printed flag. On the all-zero constant-zero run
the setters are forward-inert, both cursors increase monotonically,
and only those two cursors and the printed flag change.
