# Complete residual sharing in Circuit Diagram

Let a truth table have length $T=2^n$, indexed most significant input first.
The default generator ranks layouts by rectangle cells, then by emitted ASCII
characters including spaces and newlines. This proof concerns
unconstrained default generation; an explicit width retains the existing
complete shared fold and banding rules.

## Construction and admission

The generator projects ignored inputs and builds complete reduced residual
DAGs in two fixed models: natural order, and the complement table with the
root gate negated. Each node is keyed by its selector level and
its two child identities. Equal children eliminate the selector; identical
keys reuse a node. Thus every repeated residual in each ordered fold shares
one signal, including residuals outside the former node and class caps.
Projection preserves the function because an ignored input cannot change
its output. The physical input ports remain in their original read order.

Both interval models survive until final selection. A prefix H-layout
or a bounded cofactor bank supplies the existing linear-size fallback.
The generator compares the fallback and both complete models by rectangle
area and emitted character count before rendering the winner.
A complete model wins a fallback tie; the first complete model in the fixed
order wins subsequent ties. There is no order search or node-count cutoff.

If the fallback wins, both complete drawings rank strictly behind it. This is a per-table instance of the average-larger
canonical exemption in [Contributing](../CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping).
It is not an assertion that every possible physical embedding is larger.

## Modeling work

At residual width $k$, there are at most $2^{n-k}$ occurrences and at most
$2^{2^k}$ distinct Boolean functions. The number $M$ of distinct residual
nodes therefore satisfies

$$M\le\sum_{k=1}^n\min(2^{n-k},2^{2^k}).$$

For $n\ge16$, split at $a=\lfloor\log_2n\rfloor-1$. The low-width sum is at
most $n2^{n/2}\le T/n$, since $n^2\le2^{n/2}$ in this range. The high-width
sum is at most $T/2^a\le4T/n$. Hence $M\le5T/n$. For $8\le n<16$,
$M<T$ and $\log_2(M+n)<16$, which supplies a uniform constant bound for
the finite initial band. Projection cannot increase this count: extending
the projected order with ignored inputs gives the same reduced graph.

Complete-fold residuals use a native mux where needed. Its fixed definition
is derived from NOT/AND/AND/OR gates; copied banks retain their primitive
three-gate muxes. Each residual still emits at most three outer gates.
In the unbanded builder,
gate rows increase, and a tap extends a bus from its last reached row.
Consequently each column's new vertical interval follows its previous
interval. A column is recycled only after the counted last read, and every
later gate lies below that read. Glyph-column insertions append; a gate row
contains a fixed number of horizontal intervals. These facts make interval
insertion append and bound overlap inspections by a constant. Index
bisection, glyph insertion searches and Fenwick column allocation take
logarithmic time. The complete model costs
$O((M+n)\log(M+n))=O(T)$ expected RAM work and $O(M+n)$ records.
Essential-input detection, projection and the complement also cost
$O(T)$; only two models are built.

## Counting and rendering

The character oracle sweeps vertical-interval starts and exclusive ends.
A heap gives the largest active column, with counts retaining overlapping
same-column intervals until their last end. Empty exclusive intervals,
which bank copies can retain, contribute no cells. Horizontal endpoints,
junctions and glyphs supply the other row maxima. A row ending at column
$x$ contributes $x+1$ characters; an empty row contributes zero. Adding
height minus one counts exactly the newlines inserted by the renderer.
Complete folds also count the derived mux definition: 330 characters,
23 rows and width 31. Rectangle area includes those rows and takes the
maximum of body and definition widths.

A complete model has $O(M+n)$ intervals, points and rows. The sweep therefore
costs $O((M+n)\log(M+n))=O(T)$ without expanding vertical runs. Unbanded
columns have disjoint intervals, and horizontal runs per gate row are
bounded, so painting a selected complete model costs its emitted length.
The winner never exceeds the fallback's $O(T)$ characters. Rendering the
fallback first avoids applying a logarithmic interval sweep to its
potentially $O(T)$ records. No linear rectangle-area claim is needed for
the complete drawing.

## Execution and written workspace

The two-input residual pool needs at most fourteen binary gates: eight
one-gate functions and two three-gate muxes. Each remaining residual uses
at most three gates. Including at most $n$ shared complements gives
$G\le14+3(T/4-1)+n\le T+n$ for $n\ge6$. The scalar wiring values and
two-input latches use at most $3G+n+2$ written bits, which is below
$7T+2n-9$ for $n\ge8$. A reduced projection only decreases the gate count.
The longest gate path is at most $2n-1$; output and the quiet halt add two
commands, preserving the $2n+1$ contract. Replacing a primitive mux with one
native mux node cannot lengthen that path, including a complemented root.
Its internal definition runs within the node; the written-state ledger counts
outer latches, as before. Copied banks retain their primitive gates and existing
clock admission checks. Full parity uses a derived XOR ladder: execution is
$n+1$ and written scalar values require at most $3n$ bits. Constants and every
previous finite proof scope retain their existing bounds.

Balanced generation also compares an H-pool whose atoms use native muxes.
Each leaf rounds its largest atom dimension plus the existing $8k+48$
routing clearance up to eight cells. Admission reserves another 24 cells
below the primitive leaf ceiling, covering the 23-row shared definition.
The old area ceiling therefore still holds. Counting each native mux as
four primitive gates and requiring $G\le T+n$ preserves the workspace bound;
atomic evaluation only shortens the existing prefix/atom/return path.
The fixed seven/eight-input atoms and unchanged H recurrence keep emission
and construction linear. This candidate minimizes enclosing-square shape;
its emitted text can be larger than the default's.

## Nine- and ten-input rectangle ceilings

The default race includes the natural fold. Put $P=2^{n-3}$, its number
of aligned eight-row slots. Let $P-s$ be the number of distinct eight-row
residuals that emit a gate. Let $h$ count inverse selector rails used by
nodes covering sixteen or more rows. Each such selector has a nonconstant
parent with a constant child. Pick one occurrence per level. Their constant
intervals are disjoint, since nesting would put a nonconstant parent inside
a constant interval. Their distinct power-of-two sizes remove at least
$m=2^h-1$ octet slots.

There are at most $P-1$ gates above octets. Each uses one six-column group
and at most six rows. Four-row residuals cost at most eight ordinary gates
and two atomic muxes (ten groups and 44 rows). Three low selector inverses
cost twelve rows. Each high inverse costs four rows and one group. The
ports take $2n$ rows and columns, the mux definition adds 23 rows and
spans 31 columns, and three columns cover the starting offset and output.

To count group reuse, partition the octets into adjacent pairs. At each
of the $P/2-1$ boundaries inspect the preceding pair’s last octet and the
next pair’s first. Discard boundaries where either endpoint fails to emit
a globally unique octet gate. The endpoint slots are disjoint. An absent
gate costs one slot and a gate occurring $r>1$ times spoils at most
$r\le2(r-1)$ slots. Thus at most $2s-m$ boundaries are discarded.

The remaining endpoints emit in left-first postorder. The preceding
octet’s only parent releases its group. Discard at most ten more boundaries
where a new four-row gate is allocated between the two octet allocations.
If no allocation in a surviving interval reused a group, the preceding
octet took a fresh rightmost group. Its released group is to the right of
every operand of the next octet: its rails were allocated before the walk,
and its four-row operands were already present. The allocator must reuse
a group for that next octet. These allocation intervals are disjoint, so
at least $R=\max(0,P/2-1-10-2s+m)$ groups are reused.

With ignored inputs the projected fold has at most $P/2$ octet slots and
$P/2-1$ higher nodes. Even without recycling, charging all $n$ inverse
rails fits both ceilings below. The constant, projection and parity
drawings fit directly. For all-essential tables, the following integer
calculation bounds the product of width and height for each profile.

```python
for n in (9, 10):
    p = 1 << (n - 3)
    areas = []
    for s in range(p + 1):
        for h in range(n - 2):
            missing = (1 << h) - 1
            if missing <= s:
                reused = max(0, p // 2 - 1 - 10 - 2 * s + missing)
                width = 12*p + 2*n + 75 - 6*(s - h + reused)
                height = 12*p + 2*n + 73 - 6*s + 4*h
                areas.append(width * height)
    print(max(areas))  # 638397, 2169725 rectangle cells
```

## Exact rectangle area

The maxima at one through four inputs are 6, 345, 1,924 and 4,047 cells.
Enumerating every table gives 2, 2, 16 and 384 maximizers. The four-input
table `0001000001000110` attains 4,047. At five through eight the race
includes a primitive fold with at most $G=14+3(2^{n-2}-1)+n$ gates. The
ten nontrivial two-input functions require at most fourteen gates in total.
Every higher residual uses at most three, and each selector one inverse.
Charging six columns and four rows per gate plus the ports and output
bounds each dimension by $2n+6G+8$.

For $n=17$ and every $n\ge19$, let $k=7$ for odd $n$ and $k=8$ for even
$n$, with $a_7=768$ and $a_8=1176$. Put
$S=a_k2^{(n-k)/2}-8n-64$. The exact maximum is **$(S-12)(S-10)$ cells**.

**Upper bound.** For $m>8$ essential inputs the pool starts at leaf side
$L=584$ or $976$ and sets $D_r=2D_{r-2}+16r+8$ at successive arities.
Including the physical port margin, its side is
$8n+8+D_m=8n+8+a_k2^{(m-k)/2}-16m-72$, using the parity of $m$.
It increases with $m$: the positive exponential term alternately grows
by factors $1176/768$ and $1536/1176$, more than covering the sixteen
cells subtracted per input. Its maximum is therefore $S$.
A projection with at most eight essential inputs uses at most 211
primitive gates and both dimensions fit $2n+6(211)+8$, below $S-12$
from eleven inputs. Direct ports and the four-column parity ladder fit too.

Use local coordinates in each $L$-square leaf. Its prefix AND sits at
$(L-16,8)$, and a mixed atom has a footer AND at $(L-12,L-16)$. The
outgoing footer junction occupies column $L-11$. Its lower input is at
row $L-15$, and the route underneath it reaches row $L-13$.
The atom begins at $(8,8k+8)$, and its dimensions are bounded by
$L-8k-48$ by the atom gate and stride bounds. All other leaf terminals
are at the prefix site or on the literal tracks above the footer. Between
leaves, the prefix and return gates and their pins occupy the central
routing bands; input ports lie in the outer margin. An orthogonal route
stays between its endpoints except for the two-row detour under a target.
Thus the rightmost possible occupied column is $S-11$ and the lowest row
is $S-13$, both reached by a mixed bottom-right leaf. Coordinates start
at zero. This gives the displayed rectangle ceiling for every $n\ge11$.

**Attainment.** Take the least power of two $w$ such that
$w+\log_2 w\ge n$, and set $B=2^{n-1}/w$. In the left half list the
$w$-bit words $2j+1$ for $0\le j<B$; in the right half swap the two
words in each consecutive pair. The words fit since $2B\le2^w$.
They distinguish every block-index bit; the singleton first word depends
on every suffix bit and rules out parity. The last word ends in `01`,
so the bottom-right atom is mixed (when an atom contains several words,
their distinct bits also make it mixed).

The bank candidate refuses more than $4\cdot2^k$ nonzero atom classes.
If $w<2^k$, an atom contains an even number of distinct words. No
right-half atom can occur on the left, since the sibling order is reversed.
All $2^{n-k}$ atoms are then distinct and nonzero. This exceeds the limit
at 17 and from 19 onward. If $w\ge2^k$, each word's last atom alone takes
$\min(B,2^{2^k-1})$ distinct odd values, again above the limit.

For either complete fold, the left and right halves contain $B$ distinct
ordered sibling pairs in total. They all depend on the same pair selector,
so none can fold away or be introduced at another depth. Left-first
postorder therefore keeps every nontrivial word's output live until at
least the right half. At most $2\log_2 w+1$ words are bare selector rails
or constants (at most one word is constant). Writing
$J=B-2\log_2 w-1$, the live outputs require at least $6(J-1)$ columns:
each occupies its own six-column gate group until its last read. Building
them takes at least $4J$ rows. The pair nodes add at least $6(B-2)$ rows
from atomic muxes, since only the two pairs containing a constant could
use a cheaper gate. Complementing every word preserves these counts.

Here $B\ge4096$ and $2\log_2 w+2<B/6$ at 17 and from 19 onward
($w<2n$ and the ratio $2^n/n^2$ is increasing). The two dimension lower
bounds give at least $5B$ columns and $9B$ rows, hence $45B^2$ cells.
At 17 and 19, $w=16$ and this exceeds the pool ceiling directly. From
20 onward $B>2^n/(4n)$, so $45B^2>5403\cdot2^n$ already at 20 and
the inequality persists. The pool is smaller than this since
$a_k^2/2^k\le5403$. Both folds therefore lose and the pool attains
the bound. At 18 the bank class count reaches its admission limit exactly;
this argument leaves that arity open.

The 17-input public replay kept five of every eight 128-row atoms of the
tagged table and set the others to zero. Its 640 nonzero classes exclude
the bank; the two folds measured 757,518,030 and 758,898,327 cells.
The emitted pool occupied 593,653,224 cells (582,840,236 characters).
Six native rows, including both outputs and rows in both halves, settled
in 26 generations.

## Executed evidence

The following large-layout measurements predate native mux nodes.
The 17-input spread-pair witness contains 513 distinct seven-input classes.
Its three complete drawings, measured before the transposes were retired, emit 56,113,416, 34,953,320 and 30,802,168 characters;
the smallest occupies 24,101 by 1,463 cells and executes zero/one controls
in 33 commands. The public sparse bank emits 30,228,859 characters in
31,716,375 rectangle cells. Every class was checked at both of its one
positions and a zero control: 1,539 native rows, at most 24 commands.
The public program matches audit SHA-256
`7103420777d5ecd1439eac0fc3be24a42b3126021a0e4dfb2df912ca36a1763b`.

Tests compare the character oracle with painted layouts, including empty
rows, overlapping runs and empty bank intervals. Complete folds execute
every row at arities three through five, with projection and port-order
controls at larger arities. Both dense families pass native growth cohorts
8/10/12, 9/11/13 and 10/12/14. The deep diagnostic now reaches thirteen,
supplying three rungs per parity after default H routing begins at eight.
It reads 4.480 against the 4.4 threshold (4.476 before the transposes were retired); the language is exempt by its linear area ceiling, not by passing it. The former cap
of ten mixed routing regimes and reported 4.758 before and after this change.
These finite diagnostics are not the linearity proof above.
