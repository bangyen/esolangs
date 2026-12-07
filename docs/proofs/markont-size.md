# Markont source size bound

The current generator limits each sweep to the symbols reserved by its
branch. The union of both sides bounds either sweep, so the former
construction below still gives an upper bound.

At depth $d$ the cap on nonconstant nodes is
$P_d=\min(2^d,2^{2^{n-d}}-2)$. The maximum emitted length is
`size_terms` evaluated with every level full. Internal names start at rank
$n+2$, in level and first-occurrence order. Positive leaves follow all
internals, one per depth that uses one. Zero has no name.

For $n\ge6$, let $b$ be the first depth with $C=P_{b+1}<2P_b$ and put
$P=P_b$. Above $b$ each level doubles. Below it every nonconstant mask
occurs, so each level contains every ordered child pair except the two
constant pairs. At the transition $M=C+2$ is a power of two, $M\ge16$,
and $M/2\le P\le M^2/2$: $P$ is a power of two bounded by $M^2-2$.
Thus $P\le(M-1)(M-2)$ distinct unequal nonzero pairs are available.

## Price and attain the full levels

For a probe name of width $x$, a parent of width $w$ costs $33+3w$ before
its child orders. An unequal nonzero pair costs another $46+2x+w_l+w_r$.
A level with sweeps adds $66+6x$ plus $34+3w$ per swept child. Its positive
leaf, if present, adds $58+3w$. The generator's two one-sided pairs and its
direct equal-child trade are priced individually in `_pair_prices`.

On doubling levels pair consecutive children. On complete levels use all
pairs, introducing the nonconstant child names in order first. Every
nonzero child occurs in a sweep. This also fixes the ordering when
building the truth table from the bottom up.

At the transition let $H$ be the positive leaf's width. All nonzero
children have width $H$ or $H-1$. Indeed, the first transition parent has
rank $r=n+1+P$. There are $2P-1$ nodes through that level and at most $2C$
below it (the complete mask counts at least halve at each step). The first
leaf's rank is less than $6r$. Successive name-width thresholds are at
least a factor of 25 apart, so even that first parent has width $w\ge H-1$.

Write $a$ for the number of wide children including the leaf, $s=M-1-a$
for the short ones, and $L=a(a-1)$. Relative to $B=46+2x+2H$, every
short reference loses one character. The loss over $P$ pairs is at least
$s$, since every name occurs, and at least the loss from simply taking
the $P$ most expensive distinct pairs. The $L$ wide-wide pairs cost $B$,
the $2as$ mixed pairs cost $B-1$, and unequal short-short pairs cost $B-2$.
Zero and direct trades cost less.

To attain both constraints, pair $t$ successive short names with the leaf,
where $t=\min(s,\max(s\bmod2,2(P-L)-s))$. Pair the other short names
consecutively. Cover the wide names with consecutive pairs, repeating a
wide name if needed for odd parity. A lone wide name is the leaf and
already occurs with a short name. Fill unused pairs in descending price.
The leaf's first use does not affect the order of internal names.

If $P-L\ge s$, the introduction uses $s$ mixed pairs. All $L$ wide-wide
pairs fit, and the remaining slots take the most expensive unused pairs.
Otherwise the short names occur exactly once and $q=P-(s+t)/2$ slots
remain for wide-wide pairs. Here $q\le L$. If $a\ge2$, then
$q\ge\lceil a/2\rceil$ since $P\ge(s+a+1)/2$ and
$L\ge\lceil a/2\rceil$. For $a=1$, $q=0$ and $t\ge2$.
Thus the cover fits in both cases.

## Why missing nodes cannot increase size

Write $\delta_d=P_d-p_d$ for missing internal nodes in an arbitrary
nonconstant table. Above $b$, $e_d=\delta_{d+1}-2\delta_d\ge0$ counts
edge slots left after every actual internal child has occurred once.
Their sum is at most $\delta_b$. An extra positive leaf consumes at least
one such slot. The missing internal names therefore cover every extra
leaf rank: early leaves have width at most $H$, and every later leaf has
rank at most its full-profile counterpart. Each internal also has rank
at most its full-profile counterpart at the same level and index.

Above $b$, price each parent as an unequal pair, once per edge. Each
surplus slot costs at most $H$ beyond the mandatory child references.
Each extra leaf costs at most $92+6H$ for its sweep entry and block.
The total possible gain is at most $(92+7H)\delta_b$. At the last
doubling level retain the saving of at least $(34+4w)\delta_b$ from
missing mandatory child references and sweep entries, with $w$ the
smallest full transition-parent width.

At $b$, each missing parent saves at least $33+3w$ in its own block.
Removing $\delta_b$ slots from the sorted full pair prices saves at least
$(B-2)\delta_b$, since that many unequal pairs are available. The
alternative mandatory-reference ceiling $PB-s$ falls by $B\delta_b$,
except for at most one character per missing short child. Its missing
sweep entry pays for that character. Both ceilings, including sweeps,
therefore fall by at least $(B-2)\delta_b$. Together the retained savings
per missing parent are at least $111+7w+2x+2H>92+7H$, since $w\ge H-1$.
On complete levels an actual pair set embeds in the full set with
weakly larger name widths. Its sweeps and leaf also fit. Constant roots
fit within the full setup cost.

For $1\le n\le5$ all names have one letter, even allowing a leaf at each
level with a spare slot. The finite profile check maximizes the sorted
pair prices and sweep costs over feasible child counts. The maxima are
342, 684, 1,137, 1,738 and 2,807 characters. The constructed tables
(`_size_table`) do NOT attain them: they emit 317, 647, 1,051, 1,627 and
2,548, falling short by 25, 37, 86, 111 and 259. The bound is loose
because each sweep is priced over the union of both sides' targets,
while the generator limits each sweep to its own branch's symbols; the
gap grows to about 14% by n=10 (5,142 of 36,672) and about 16% by n=20.
Tightening it needs per-side sweep pricing in the provider, not a
better table.
