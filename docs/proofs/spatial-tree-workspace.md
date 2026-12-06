# Spatial decision trees in Tubes and 2D-Reverse

A node occupies the center of a rectangle and splits the rectangle
in the direction perpendicular to its arrival. The two exits lead
straight to the two child centers. Each child's arrival path follows
the seam of its next split. Its descendants are on disjoint sides of
that seam, so the paths require no crossings. The split alternates
axes; with a fixed leaf pitch the bounding rectangle has $O(T)$ area
for $T=2^n$.

Tubes uses pitch six. A read overwrites a single memory cell before
each fork, and a leaf increments from the last tested bit to its
answer before printing. The increments and print span at most five
cells, centered in the leaf rectangle. Lookups from thirteen inputs
are eligible only if at most $T/n$ table marks are painted. The input
gadgets write at most three marks per input. Each mark costs at most
$n+5$ bits, and the two pointers and other fields cost at most
$4n+32$. The workspace fits $8T$. The narrow shared diagram writes
at most two marks per level, and the spatial tree reuses one cell.
The spatial rectangle has area at most $36T$.

2D-Reverse uses pitch fourteen, leaving room for a local detour on each
non-eastward edge. The detour executes one eastward `1` to advance
the input pointer, then returns to the original heading and line.
The detour stays within two cells laterally and four cells along the
edge, short of the next center even at the last split. At each leaf
the memory pointer addresses a fresh zero. An eastward increment
supplies the one result. The input strip outside the tree adds
$2n+4$ columns and three rows, leaving the entire source under
$256T$ characters from fourteen inputs.

Retained 2D-Reverse lookups paint at most $T/n$ table marks, and
the input strip contributes at most $n$ marks. The bounding
rectangle and memory coordinates have $O(n)$-bit addresses.
The existing lookup's mark and control charges fit within $8T$.
The shared or spatial diagram writes at most the $n$ input cells,
one result cell and one swap cell. The shared diagram's tags have
at most $O(n)$ bits because it is chosen only while its source is
shorter than the eligible lookup or spatial tree. Its workspace
also fits $8T$.
