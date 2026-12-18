# Markont source size bound

This prices the decision diagram, `_size_bound`.  From four essential
inputs the generator also races five split-interval routes.  The ledger
states this ceiling at $n\le6$ and its minimum with `route_bound(n, k)`
from $n=7$ as an upper bound; from $n=4$ the DAG's attainers below ship
an interval route.

The generator limits each sweep to the symbols reserved by its branch.
A child swept on the hi side costs $11+w$ (`BUY1<name> LIMIT9`), on the
lo side $23+2w$ (`SELL1<name> LIMIT1` plus `BUY1<name> LIMIT1`). Each
side holds at most one entry per parent, so a level's sweep is priced
by side, not by the union of both sides over every child: on a doubling
level each child is swept exactly once, on the side its slot fixes — the
left child (even slot in `ids[d+1]`) rests on lo, the right child (odd
slot) on hi, and names run in first-occurrence (slot) order, so the $P$
widest names are not all on lo when the widths straddle a boundary; on
a complete level the side assignment is
bounded by the repeat budget — a both-name needs an extra occurrence
beyond its first, and the $2P$ slots hold $C$ first occurrences, so at
most $2P-C$ names rest on both sides, the rest split lo/hi by width,
with one scan-order correction when the budget is at most one (see
`_transition_sweep`). With a single parent
the pair type and the sweep side are the same choice, so they are priced
jointly. The construction below still gives an upper bound, and it is
exact at $n\le12$: exhaustive at $n\le3$ (attainers `10`, `0110`,
`01101011`), `_size_table` at $n=4,5$ (1,627 and 2,548), the
annealed table at $n=6$ (4,234), the resource tables at $n=7..11$
(6,404, 10,070, 17,289, 31,611, 59,269), and the joint-max table at
$n=12$ (94,529). The earlier
"within one character at $n=5$" gap is closed: `_size_table` attains
2,548, so the joint pair/sweep slack at the transition level was not real.
The old $S(6)=4,238$ overcounted the transition sweep by 4: it priced
the 8 widest names on both sides, but the slot count allows only one
both-name and the scan order forces a narrow name onto the lo side, so
the sweep max is 316, not 320. The old $S$ also overcounted the doubling
sweep by 1 at $n=7,8,10,11$: the $P$ widest names are not all on lo —
the left children sit on even slots and the right children on odd slots,
so a wide name on an odd slot is swept on hi. The old $S(12)=94,655$
overcounted the transition pairs+sweep jointly by 126, and the joint
ceiling below closes it: $S(12)=94,529$, exact at $n\le12$.

At depth $d$ the cap on nonconstant nodes is
$P_d=\min(2^d,2^{2^{n-d}}-2)$. The maximum emitted length is
`_size_bound` evaluated with every level full. Internal names start at rank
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
A level with sweeps adds $66+6x$ plus the per-side sweep charge above:
on doubling levels the left children (even slots) at $23+2w$ and the
right children (odd slots) at $11+w$; on complete levels the side assignment of `_transition_sweep`
(the both-count bounded by $2P-C$, widths sorted desc into both, lo,
hi, with the scan-order correction when $2P-C\le1$). Its positive leaf, if present, adds $58+3w$. The generator's
two one-sided pairs and its direct equal-child trade are priced
individually in `_pair_prices`.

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

## The joint pairs+sweep ceiling

The two ceilings above are not jointly sharp. The distinct-pair deficit
counts each short child once, but the sweep maximum needs every child on
both sides, i.e. twice: at $n=12$ the corpus best attains the sweep
maximum yet its pairs total is 13,570, not the separate ceiling 13,698
— a 128 gap that is not a missing maximizer but joint slack. The joint
ceiling prices pairs and sweep together. A pair costs at most
$46+2x+w_l+w_r$ (unequal nonzero pairs attain it; equal pairs cost
$23+2w\le46+2x+2w$, one-sided pairs $34+2x+w$ or $35+2x+w\le46+2x+w$),
so pairs $\le P(46+2x)$ plus the slot widths, and the sweep splits by
side. On one side a child present $d$ times contributes $d\cdot w$ plus
$23+2w$ (lo) or $11+w$ (hi) once. The first occurrence is worth at least
$23+3w$ (lo) or $11+2w$ (hi) and later ones at most $H$, while a missing
child saves at least that much, so each side is at most
$\sum(23+3w)$ / $\sum(11+2w)$ plus $H(P-C)$, where $C$ counts the
children including the leaf. (This needs $H\le13$ so the missing-child
saving beats the extra-slot gain; $H\le4$ at $n\le20$.) Hence
pairs+sweep $\le P(46+2x)+\sum(34+5w)+2H(P-C)$. At $n=12$ that is
24,159 against the separate 24,285, so $S(12)=94,529$.

It is attained: the level-9 children form one 255-cycle plus the chord
$(v_{200},v_{210})$ — every child has in/out degree 1 from the cycle,
the chord doubles $v_{200}$ out and $v_{210}$ in, no self-loops, no zero
slots. Ordering the pairs so the first 63 introduce the 126 short
children (a matching) makes $v_{200}$ and $v_{210}$ wide, so pairs are
13,572 and the sweep is 10,587, and the table ships 94,529
(`_joint_max_n12` in the resource witnesses). The short-once table
attaining pairs alone (13,698) ships only 91,982: its sweep falls by
2,606, so the two maxima are genuinely incompatible.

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
329, 647, 1,063, 1,627 and 2,548 characters at $n\le5$, each attained
(exhaustive at $n\le3$, `_size_table` at $n=4,5$).
