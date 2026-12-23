# Circuit Diagram lookup and residual sharing

Let a truth table have length $T=2^n$, indexed most significant input first.
The default generator minimizes rectangle cells, then characters. It races
a lookup built from functions against two complete shared folds, an adder
where few weighted sums of the inputs decide the table, and a counter where
it cannot tell some essential inputs apart. This page
concerns unconstrained generation; an explicit width below the winner's
keeps the fold's banding rules.

## The lookup

Let $m\ge2$ inputs be essential and $M=2^m$. Write the projected table as an
exclusive-or of input products, with coefficients $c_0,\dots,c_{M-1}$, and
list them so that the first essential input read is the lowest address bit.

A function may take a wire of any width, and the values its `:` rows print
in one generation join into one wire, top row first. Three kinds are defined.

- A letter appends a fixed block of $k\le5$ bits to its input.
- The table function has one row of letters per group of coefficients. Each
  row starts from a constant bit; the first row's is the function's input.
  All rows hold the same number of letters, except a shorter first row. A
  letter takes one generation, so that row prints earlier and stands higher:
  rows join in coefficient order under either reading.
- Halving function $h_j$ takes a wire of $2^j$ bits and an input $s$. For
  $j>1$ it splits the wire and joins $h_{j-1}$ of both halves. For $j=1$ the
  wire is a pair $(a,b)$: one NOT of $a$ and one NAND of $b$ and $s$ drive a
  single wire in the same generation, whose value is
  $\lnot a\oplus\lnot(b\land s)=a\oplus(b\land s)$.

So $h_j$ maps each adjacent pair to $a\oplus bs$, which substitutes the
lowest address bit into the polynomial. Applying $h_m,\dots,h_1$ to the
inputs in read order leaves the table's entry. Each main-grid gate latches
its input at once and fires when the wide wire arrives, so the answer prints
once. Every physical port keeps its row, in order; an ignored port's dash is
isolated.

## Drawing

Function $h_j$ takes six rows for every $j$: two braces, the two halves'
calls and the two inputs. Its width is $O(\log M)$, from the numeric labels.
The main grid is a staircase that moves two columns right per input. Before
it would pass the chosen width, the wire returns to the left margin on one
extra row. A gate there drives a dash first, so that the return row's corner
is not a second output port.

With $r$ table rows, $b\le2^k$ named blocks, $f$ returns and width $w$, the
height is

$$
10+3b+r+6m+(n+f+1),\qquad
r=O\!\left(1+\frac{M}{kw}\right).
$$

A row of width $w$ holds $\lfloor(w-3)/2\rfloor$ letters and one leading bit.
The number of single-bit letters is the remainder of $M-r$ modulo $k$, below
five. Hence the area is $2M/k+O(w(2^k+n))$ and the lookup is linear in $T$.

## The counter

Let the essential inputs fall into classes $1,\dots,q$ of sizes
$g_1,\dots,g_q$ that the projected table cannot tell apart, so that it
depends only on the counts $c_j\le g_j$ of ones in each. A gate reads every
bit of its two wires at once, so AND of a bit $s$ and a wire is $s$ times
the wire's bits all being one.

Counter $I_k$ takes a count of $k$ bits, most significant first, and a bit
$s$. It splits the count into a high half of $\lfloor k/2\rfloor$ bits and
a low half, joins $I(\text{high}, s\land\text{low})$ to
$I(\text{low}, s)$, and $I_1$ is XOR. The carry into the high half is one
AND, so $I_k$ adds $s$ modulo $2^k$ by induction on $k$. Each definition is
five rows; the low half crosses the bit's row to reach the AND and the carry
crosses the low call's output.

Let $b_j=\lfloor\log_2 g_j\rfloor+1$, $B=\max_j b_j$ and $Q\ge q$ the
least power of two. One wire holds $Q$ fields of $B$ bits, class $j$'s the
$j$th. A steering function splits a wire in half, applies a function to one
half and joins the halves; $\log_2 Q$ of them around $I_B$ add a bit to one
field and leave the rest. A zero wire passes each essential port's call of
its class's function down the lookup's staircase, so field $j$ ends as
$c_j<2^{b_j}$.

The table has $2^{\sum_j b_j}$ entries, indexed by the counts' bits in
class order and zero where some $c_j>g_j$. The answer function splits the
wire into fields and passes the table down one function a class, which
splits its field into bits on alternate rows and applies the lookup's next
$b_j$ halvings, most significant bit first; a field's bits above $b_j$ are
left unread. Between two halvings the table's wire turns back left along the
empty odd row, so the staircase stays a few columns wide at any depth. The
result is the table's entry at $(c_1,\dots,c_q)$. The
counter is drawn only where $\sum_j b_j<m$ for $m$ essential inputs.

The table adds at most the lookup's $O(2^{m-1})$ cells. A row runs
$m$ calls of depth $O(\log Q+\log B)$, the splits and $\sum_j b_j<m$
halvings: $O(n)$ commands at the main grid. Wires hold $QB\le 2m\log_2 2m$
count bits and fewer than $2^m$ table bits.

## Signed sums

Let the projected table be $f(\sum_i w_i x_i)$ for nonzero integers $w_i$,
its sums filling an interval from $L$ of $S\le 2^{m-1}$ values. As
$-|w|x=|w|(1-x)-|w|$, a NOT on each port of negative weight makes the wire
gain $|w_i|$ or nothing, and $\sum_i w_ix_i-L$ is what it has gained.
Negating every weight instead reverses the interval.

Adder $A_{k,t}$ adds $s2^t$ to $k$ bits modulo $2^k$. Let the low half have
$\ell$ bits. For $t\ge\ell$ it is $A_{k-\ell,t-\ell}$ on the high half
alone. Otherwise it joins $A_{k-\ell,0}(\text{high},c)$ to
$A_{\ell,t}(\text{low},s)$, with $c$ the AND of $s$ and the low half's bits
from $t$ up: exactly then does the low half carry. That AND recurses on the
same split. $A_{1,0}$ is XOR, so $A_{k,t}$ is right by induction on $k$. A
weight calls one adder per set bit, which add up in any order.

The wire has $k\ge2$ bits, the fewest for which sums equal modulo $2^k$
agree, and starts at $0$ or at all ones, $-1$. Entries no sum reaches are
all $0$ or all $1$. Where the answer then depends on one bit, a function
splits down to it; where one address of all zeros or all ones answers alone,
one gate reads the whole wire; otherwise the bits it depends on, in order,
halve their table as above, the table's wire passing the rest.

There are $O(k^2)$ adders and carries of $O(\log k)$ columns and
constant rows, and $k\le m-1$, so $O(m^2\log m)$ cells beside a weight's
$O(k)$ calls and a table of $2^k<2S$ entries. A symmetric table has weights
one and $k=\lceil\log_2(m+1)\rceil$: $O(n\log n)$ cells. A row runs $m$
calls at the main grid, each behind at most one NOT in its first
generation: $O(n)$ commands.

## Construction and admission

The generator projects ignored inputs and builds complete reduced residual
DAGs in two fixed models: natural order, and the complement table with the
root gate negated. Each node is keyed by its selector level and
its two child identities. Equal children eliminate the selector; identical
keys reuse a node. Thus every repeated residual in each ordered fold shares
one signal. Projection preserves the function because an ignored input cannot
change its output. The physical input ports remain in their original read
order.

Each fold is drawn on horizontal tracks. Input $i$ leaves its port on row
$2i$, and gates take three columns each in fold order: input junctions,
glyph, output dash. A gate sits on the first row $r$ at or below its upper
input's track with rows $r-1,r,r+1$ free, the upper input's own row counting
free for $r-1$ and the lower input's for $r+1$. A vertical leg at the
junction column joins each track to its slot, crossing others with `=`. When
$r+1$ passes the lower track, that track first moves to row $r+1$ in a
junction column of its own. The output runs right on row $r$, and a row
frees after its signal's last read. Junction columns are at least two apart
and a gate's slots two rows apart, so different signals' junctions never
touch; an ignored port's row stays occupied until the first junction column
is passed. The winning drawing is reparsed, and a wiring that joins two
signals or a gate bound to the wrong ones raises rather than ships.

A table with one `1` or one `0` is `[NOT] AND` of one literal per input, or by
De Morgan `[NOT] OR` of their complements; the race adds it as a balanced
tree, taking the form with fewer `~` leaves. Each level pairs adjacent
subtrees, the gate on the row below the upper one with the lower one's leg
rising to meet it, and shares one three-column group; an odd one out runs
on. It has $\lceil\log_2 n\rceil$ levels in $2n-1$ rows, so its area is
$O(n\log n)$ and its gate path $\lceil\log_2 n\rceil+1$, both within the
fold's bounds.

The width of each block length's lookup is the one whose worst table is
smallest, a function of $(m,n,k)$ alone. The race compares exact rectangle
areas before rendering; only drawings tied at the least area are rendered,
and the shortest ships. There is no order search or node-count cutoff. A
fold is not drawn when its least possible area, $3G+2$ columns for $G$
gates by the $2n-1$ port rows, exceeds the lookup's; it could not win. Where
the lookup wins, both folds are strictly larger: a per-table instance of the
average-larger canonical exemption in
[Contributing](../CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping).
It is not an assertion that every possible physical embedding is larger.

## Modeling work

At residual width $k$, there are at most $2^{n-k}$ occurrences and at most
$2^{2^k}$ distinct Boolean functions. The number $M$ of distinct residual
nodes therefore satisfies

$$
M\le\sum_{k=1}^n\min(2^{n-k},2^{2^k}).
$$

For $n\ge16$, split at $a=\lfloor\log_2n\rfloor-1$. The low-width sum is at
most $n2^{n/2}\le T/n$, since $n^2\le2^{n/2}$ in this range. The high-width
sum is at most $T/2^a\le4T/n$. Hence $M\le5T/n$. For $8\le n<16$,
$M<T$ and $\log_2(M+n)<16$, which supplies a uniform constant bound for
the finite initial band. Projection cannot increase this count: extending
the projected order with ignored inputs gives the same reduced graph.

A residual that is neither a constant arm nor a plain-rail rule takes three
native gates, NOT/AND/AND/OR with the complement shared per level. A
counting pass over the fold gives every signal's reads and the gate count
$G\le3M+n$. Tracks then advance column by column: a horizontal run starts
where its track last ended and a leg occupies its own junction column, so
interval insertion appends and overlap inspections are bounded by a
constant. Rows live in a segment tree of $O(n+G)$ leaves; each placement
asks it for the first three-row window from a start, or the nearest free
row, in $O(\log(n+G))$ time. The complete drawing costs
$O((M+n)\log(M+n))=O(T)$ expected RAM work and $O(M+n)$ records; the
reparse is linear in the winner's area, which is at most the lookup's.

The coefficients take $m$ shift-and-XOR passes over a $T$-bit integer, or
$O(T)$ word operations. Cutting them into letters, naming the blocks and
writing the rows cost $O(T)$.

## Execution and written workspace

A call takes one generation whatever its body does, as the atomic mux
already did. The lookup therefore halts after the table, its $m$ halvings,
the output and the quiet generation: $O(n)$ commands. The wire widths halve,
so the signals and latches sum to at most $O(T)$ bits.

The longest gate path of a fold is at most $2n-1$: a mux at level $k$
reads its children and a complement, each at depth at most $2k-1$, through
at most two gates. Output and the quiet halt add two commands. Full parity uses a derived XOR ladder: execution is
$n+1$ and written scalar values require at most $3n$ bits.

## Worst rectangle

At one, two and three inputs the exhaustive maxima are 6, 21 and 396 cells
(`0010` and `00011001`). From four inputs the maximum is at most

$$
F(n)=\min_{k\le\min(5,n)} A_k(n),
$$

where $A_k(n)$ is the area of the length-$k$ lookup that names every block
it can. The race includes each $k$ at that width, and naming fewer blocks
deletes definitions, so no full-support table exceeds $F(n)$. An ignored
input keeps its one port row and loses a six-row function and half the
table. `test_worst_price_bounds_smaller_supports` evaluates every support
through twenty inputs; past that the table rows alone decrease by half.

Random tables attain $F$: the fixed `Random(0).getrandbits(T)` table does at
every arity from four through sixteen in the ledger, where both folds are
larger. The attained area is $1.19T$ at twelve inputs and $0.53T$ at sixteen,
tending to at most $0.41T$.
