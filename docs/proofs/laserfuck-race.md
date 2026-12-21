# LaserFuck default bounds

Let $n$ be the number of inputs, $T=2^n$, $s$ the number of positive rows
and $w=12n+32$. The generator races the pruned tree, weighted lookup and
shared layout; through two inputs the tree ships every nonconstant
table, at three the lookups ship 106 of 254, and at four 63,300 of 65,534. Below seven
inputs the tree maxima below bound the race; from four they are not
attained, the lookup winning their witnesses. At four to six inputs the
plain lookup's ceiling $3(4T+53n+7)$ (the crossing's lookup area at one
positive row, exhaustive at four) is lower; the last-row one-hot table
reaches it, and every table races it, so it is the ledger's bound there.
Constants use a separate three-row reader.

## Source area

The flat reader starts its tree at column $6n+30$ on row zero. Each tested
bit advances four columns on zero or three on one, then contributes two or
three columns respectively to leaf cleanup. A skipped bit contributes four
columns in total. Output and halt add one or two columns. Thus the width
is at most $w$, attained on a fully tested path to a one. Each surviving
test adds one row. Through four inputs parity attains $w\max(3,T)$ cells,
including the startup funnel.

### Five inputs

Any tree with at most 30 rows costs at most $30w=2760$ cells. The
32-row trees are parity and its complement: a complete bottom test is
01 or 10, and at every higher node the two complete children must differ.
Both share to 2049 cells. A 31-row tree loses exactly one bottom test,
since skipping at height $h$ loses at least $2^{h-1}$ tests. Its clean
subtrees are parity orientations and its single defective subtree at each
depth is distinct from them.

The shared layout for a 31-row tree has state counts 1, 2, 3, 3, 3.
The clean child of the root introduces both orientations by depth two.
The two regions start at addresses 3 and 11. A stage with $m$ states at
base $b$ uses 59 reader and exit columns and $2b+6m-7$ pointer moves.
A nonfinal stage uses $42m$ dispatch columns before accounting for the
index displacement. Add four times the sum of the child indices minus
$m(m-1)$ on a low-to-high stage, and subtract it on a high-to-low stage.
The root adjustment is 4. The second stage uses all indices 0, 1, 2
among four children, so its adjustment is at most −4. In the next two
stages the clean states each send one transition to each clean child,
and the defect sends one to a clean child and one to the next defect.
The adjustment is at most 8. The last stage uses at most 96 dispatch
columns: six tests cost four each, with a surcharge of 21, 17 or 13
per answer write according to its starting cell. Each clean state
writes once and the defect at most twice. Assigning the defect the
most expensive cell gives the ceiling.

The prefix costs 10 columns, the stages at most 110, 166, 210, 226
and 172, and cleanup at most 25. The three-row shared layout thus costs
at most $3\cdot919=2757$ cells. A parity block of 16 rows followed by
a parity block of 8 rows and `00010010` loses two bottom tests and
builds the 2760-cell tree.

### Six inputs

A tree of at most 60 rows costs at most $60w=6240$ cells. For a taller
tree, the missing-test count is at most three. A split adds its
children's missing-test counts. A skip adds its retained child's count
plus the size of the skipped complete half, including the skipped test.
Every distinct subtable at each depth occurs in the retained tree walk:
a discarded child has identical content to the retained child. Thus
at most three distinct states a depth can have missing tests. The
complete states contribute at most two parity orientations, and the
last level has at most four two-bit subtables. The shared counts are
bounded by 1, 2, 4, 5, 5, 4.

Pad the two regions to five entries to price their separation at 12.
The reader, exit and pointer moves cost $59+2b+6m-7$ per stage at
base $b$ with $m$ states. The nonfinal dispatch starts at $58m$,
with the same index adjustment as at five inputs. With $k$ possible
child indices their sum is at most $k(k-1)/2+(2m-k)(k-1)$, since
each occurs at least once. On high-to-low stages it is at least zero.
These ceilings give at most 126, 218, 354, 482 and 394 columns before
the final stage. That stage has at most four answer writes, at most
two on the farthest state. Dispatch costs at most $32+2(33)+29+25$,
giving at most 258 columns including its reader and moves. The prefix
and cleanup cost at most 10 and 53. Total width is at most 1895,
giving 5685 shared cells. The witness collapses one pair in each
quarter, preserving all other tests, and builds the 6240-cell tree.

### Lookup crossing

For $1\le s\le T/2$, put $k=\lceil\log_2 s\rceil$. At depth $d$ each
surviving test needs a positive row in its own disjoint subtable. There
are at most $\min(2^d,s)$ tests. Summing and adding the initial row gives
height $2^k+(n-k)s$, already at least three when $n\ge7$. Write
$A(s)=w(2^k+(n-k)s)$ for the tree area ceiling.

Choose the complements of the bit reversals of $0,\ldots,s-1$ as distinct
$k$-bit prefixes. These occupy every prefix through depth $k-1$. Under
each chosen prefix put one positive row, with an all-ones suffix except
that its last bit flips for odd distance from the all-ones prefix. At a
split before depth $k$, two populated halves differ because toggling the
split bit toggles the suffix for any matched pair of prefixes. Below depth
$k$ each occupied subtree contains exactly one positive. Every counted
test survives, the all-ones row follows a full positive path and every
input is essential. This attains $A(s)$.

With $m$ essential inputs, $S=2^m$ projected rows, and $p$ projected
ones, the lookup has three rows of width at most $4S+53n+8-p$.
The negative presets, written leftward, use $3S-p$ columns, and the
weighted arms sum to $S-1$. Each essential read adds 50 columns and each
arm adds three steering columns, with one extra at weight one. Each
ignored read costs 51. The funnel, the one-cell step onto the answer and
the final output add eight columns.
For full support the width bound is attained. Since $s-p\le T-S$, the
lookup area is at most $B(s)=3(4T+53n+8-s)$.

The tree ceiling $A(s)$ increases and the lookup ceiling $B(s)$
decreases. The largest of their minima occurs at one of the two integer
counts straddling their crossing. For denser tables, the lookup alone
bounds the area. The row-count shortcut skips a tree only when its
leaf runs alone already cost the lookup's area. Sharing and the snaked
lookup can only reduce the selected area. From seven inputs the snaked
lookup, which holds two answers a cell, undercuts
the plain one, so $\max_s\min(A(s),B(s))$ bounds the area without being
attained: at $n=7$ the largest witness is 1,260 cells against 2,661.

### A chunk a row

From eight essential inputs a third lookup races both, so $A$ still bounds
the area. Its tape holds $D$ cells of two answers each between two counters.
Every grid row crosses them once, turning chunk $i$ of $2^c$ into chunk
$i+1$, and ends on the far counter: nonzero, it turns the beam back into the
next row, and zero, it lets the beam past into a lane down the edge. Each
row takes one off the counter it leaves, so counters $\lceil x/2\rceil$ and
$\lfloor x/2\rfloor$ run $x$ rows. Two lanes and the last row meet below,
where both counters drop under zero. Depths stay in $1..7$ below zero, two
for each pair, and only the picked cell is counted up to its answer.
[Emitter](../../src/esolangs/languages/laserfuck/_chunks.py)

## Steps

At seed 2 each taken arm adds at most four steps beyond the lookup's
width. Therefore the plain lookup costs at most $4T+57n+8$ steps. The
snaked lookup halves the presets and arms and adds turn and return steps;
the tree term $T+296n+682$ bounds it through eight inputs (a sampled worst of
1,004 steps at $n=7$ against 2,882) and $4T+57n+8$ where that is larger
(12,000 at $n=12$ against 17,076). Initial
down and left headings add two funnel steps.

In the chunk lookup the beam crosses each grid row at most once across,
with at most four turns and drops a row, but for the ring that adds the
index to both counters: at most $2^{c-1}-1$ laps of $2D+18$ steps.

For a tree path let $h$ count skipped bits, $q$ count tested ones, $r$ be
the zero-based leaf row and $b$ be its answer. After the common reader a
skip costs four steps including cleanup, a tested zero six, and a tested
one eight plus its drop. The skipped command after a hash costs a step. The drops telescope to $r$. The reader and final
halt contribute $6n+30$ steps on one straight pass, plus $7(26)$ for the
multiply ring and $47(6n+10)$ for the retirement ring. This gives
$294n+682-2h+2q+r+b$ in total.
Thus a tree of height $H$ takes at most $296n+682+H$, attained by the
all-ones path ending at a positive last leaf with every bit tested.
A full tree has at most $T$ rows, so it costs at most $T+296n+682$
steps. One-hot-like tables of small height attain the bound with their own
$H$ at every $n\le 8$, so the ledger prices each tree at its height.
The constant reader takes at most $n+488+b$ on a
last input of one (49 ten-step passes with the final reflection skipped).
Initial down and left headings add two funnel steps.

## Written workspace

The metric sums the peak bit count of each changed component, including
the post-halt dump latch. In a tree the counter and $n$ raw input cells
cost at most seven bits each, including touch flags. The pointer and two
input counters cost $3\,\mathrm{bl}(n)$ together. The beam costs at most
$n+\mathrm{bl}(w-1)+2$ bits (row, column, heading); even at one input
the extra funnel row lies at column one. Skip and dump flags add one bit
each. Through three inputs parity ending on a one at the last row
attains every component maximum of a tree, 48 bits at three; the snaked
lookups that ship there reach 59 (`00010010`, every table run). This linear-in-$n$ ceiling also bounds the
constant reader and stays below the weighted maximum from seven inputs.

A lookup writes $S$ answer cells leftward from cell $0$ and reads its
first input one cell further left, the tape spanning $S+1$ cells. Each
preset answer costs three bits for a one ($-1$, touched) and four for a
zero ($-2$, touched), so the answers cost $4S-s$ bits for $s$ positive
rows. Later reads land on presets, and every read stays left of the
answer its row lands on. A finished read holds $-1$ (three bits), never
more than the preset it replaced; at the peak, while the last input is
being read, one cell holds the raw ASCII value (seven bits, at most four
over its preset), and the extra cell adds three. The tape therefore
peaks at $4S-s+7$ bits. The pointer spans $S+1$ cells ($n+1$ bits). The
single beam sits on row $0$ or $1$ (one bit; row $2$ is only the funnel
at column $1$) below column $8S$ ($n+3$ bits, since the width ceiling
$4S+53n+8$ stays below $8S$ from seven inputs) with heading at most $3$
(two bits). The `#` skip leaves jumps at most $\{0\}$ (one bit); the
input cursor and reads each count to $n$ ($\mathrm{bl}(n)$ bits each);
the dump latch adds one. No `*` occurs, so there are no splits, draws,
or second starts. The whole state peaks at $4S-s+2n+2\mathrm{bl}(n)+16$.
From seven inputs the lookup is taken only at $s\ge\mathrm{crossing}(n)$
(below, only $s\ge1$ holds): the spread table
attains the tree-area ceiling $A(s)$, which stays below the lookup area
for fewer ones, and the lookup's tape falls with $s$, so the maximum is
at $s=\mathrm{crossing}(n)$: $544$ bits at $n=7$ ($s=4$) and $1{,}058$ at
$n=8$ ($s=6$) for the plain lookup; reads that land on one-presets
attain it. The snaked lookup's beam spans the grid: with
$R$ rows and width $W$ it costs $\mathrm{bl}(R-1)+\mathrm{bl}(W-1)+2$
bits. Two answers a cell take $S/2$ presets of at most five bits ($-4$,
touched), one bit less of pointer, and one more for an ignored last read
held at $-2$ beside the raw one, giving
$5S/2+n+2\mathrm{bl}(n)+12+\mathrm{bl}(R-1)+\mathrm{bl}(W-1)$. Through six
inputs one answer a cell still races, on the tape above with $s\ge2$.
Neither bound is attained from four inputs.

The chunk lookup's cells take five bits each: a depth of three, the sign
and the touched flag. Its sum and counters stay below $2^{c-1}+1$, at most
$c+2$ bits each, and its two spare cells hold at most 16. With the pointer,
cursors, beam and flags that is
$5D+3(c+2)+21+\mathrm{bl}(D+4)+2\mathrm{bl}(n)+\mathrm{bl}(R-1)+\mathrm{bl}(W-1)$.
