# Circuit Diagram lookup and residual sharing

Let a truth table have length $T=2^n$, indexed most significant input first.
The default generator minimizes rectangle cells, then characters. It races
a shared tree of gates against a lookup built from functions and, where few
weighted sums of the inputs decide the table, an adder, or, where at most 12
states do, a walk. An explicit width takes the least area that fits, else the
narrowest drawing.

## The lookup

Let $m\ge3$ inputs be essential and $M=2^m$. A function may take a wire of any
width, and the values its `:` rows print in one generation join into one wire,
top row first; a later generation's follow.

- A letter appends a fixed block of $k\le5$ bits to its input.
- The table function has one row of letters per group of entries. Each row
  starts from a constant bit; the first row's is the function's input. All
  rows hold the same number of letters, except a shorter first row. A letter
  takes one generation, so that row prints earlier and stands higher: rows join
  in order under either reading.
- The step takes a wire $[p,p,p,q\mid e_0e_1e_2e_3\mid R]$ to
  $[p,p,p,q\mid R\mid g]$ with
  $g=e_0\oplus e_1pq\oplus[e_2+3p+q=1]\oplus(e_3\lor p\lor q)$.
- The selector replaces a wire's first four by $p,p,p,q$ for the next two inputs.

For fixed $(p,q)=(0,0),(0,1),(1,0),(1,1)$, $g$ is $e_0\oplus e_2\oplus e_3$,
$e_0\oplus e_2$, $\lnot e_0$ and $\lnot e_0\oplus e_1$. These four
are independent, so each of the 16 answer patterns has one $e$.

Let $S$ be a wire of $w\ge17$ bits. Dropping its first 16 and joining $S$ gives
$2w-16$ bits, whose upper half is $S_{16..}$ and $S$'s first eight, and whose
lower half is $R$. Dropping $w-16$ bits from the upper half leaves the eight:
no label depends on $w$. The wire $p,p,p,q$ and $R$ print one generation
before $g$.

So $M/4$ steps turn $M$ entries into a table of $M/4$ over the other
$m-2$ inputs, each group of four in order. Entries are chosen from the last
pair back, so the first pair reads neighbours. A function of four calls of the
one before gives $4^j$ steps, or $2\cdot4^j$ for odd $m$, whose last
input alone reads $x,y$.

A step needs 17 wires. A shorter stage doubles its wire first and its answers
follow the second copy $S'$. The last stage reads through $S'$, a multiple of
four, before its entries; an odd last input's entries $x,y$ then meet the next
copy's own $s,s$, and $g$ is $x$ or $\lnot x\oplus y$. A stage before that would
leave a quarter of $S'$, so it drops the copy by its own width instead. The last
wire is the answer.

Every physical port keeps its row, in order; an ignored port's dash is isolated.
Each main-grid gate latches its input at once and fires when the wide wire
arrives, so the answer prints once.

## Drawing

The choice, the step and the selector take 31 rows of at most 13 columns, and
each repeat three. A pair of inputs takes two rows; where its gates would pass the
chosen width, the wire returns to the left on a row or more of its own, clear of every
corner and gate it does not join.

With $r$ table rows, $b\le2^k$ named blocks and width $w$, the height is

$$
41+3b+r+O(m),\qquad r=O\!\left(1+\frac{M}{kw}\right).
$$

A row of width $w$ holds $\lfloor(w-3)/2\rfloor$ letters and one leading bit.
The number of single-bit letters is the remainder modulo $k$, below five. Hence
the area is $2M/k+O(w(2^k+m))$ and the lookup is linear in $T$.

## Halving

An adder below leaves few entries, which halving reads in fewer rows. Write
them as an exclusive-or of input products, the first input read the lowest
address bit. Function $h_j$ takes a wire of $2^j$ bits and an input $s$. For
$j>1$ it splits the wire and joins $h_{j-1}$ of both halves. For $j=1$ the
wire is a pair $(a,b)$: one NOT of $a$ and one NAND of $b$ and $s$ drive a
single wire in the same generation, whose value is
$\lnot a\oplus\lnot(b\land s)=a\oplus(b\land s)$. So $h_j$ substitutes the
lowest address bit into the polynomial, and $h_m,\dots,h_1$ leave the entry.

## The counter

A gate reads every bit of its two wires at once, so AND of a bit $s$ and a
wire is $s$ times the wire's bits all being one.

Counter $I_k$ takes a count of $k$ bits, most significant first, and a bit
$s$. It splits the count into a high half of $\lfloor k/2\rfloor$ bits and
a low half, joins $I(\text{high}, s\land\text{low})$ to
$I(\text{low}, s)$, and $I_1$ is XOR. The carry into the high half is one
AND, so $I_k$ adds $s$ modulo $2^k$ by induction on $k$. Each definition is
five rows; the low half crosses the bit's row to reach the AND and the carry
crosses the low call's output.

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
halve their table, the table's wire passing the rest.

There are $O(k^2)$ adders and carries of $O(\log k)$ columns and
constant rows, and $k\le m-1$, so $O(m^2\log m)$ cells beside a weight's
$O(k)$ calls and a table of $2^k<2S$ entries. A symmetric table has weights
one and $k=\lceil\log_2(m+1)\rceil$: $O(n\log n)$ cells. A row runs $m$
calls at the main grid, each behind at most one NOT in its first
generation: $O(n)$ commands.

The walk reads a machine of at most 12 states last input to first. Its wire
starts with each state's answer after the last move, and a port's call puts
at each state the bit of the state it moves to. Ports are called first to
last, so by induction from the end each bit is the answer from its state on
the inputs still to read before it, and after the last port the start's bit
is the table's. A state whose answer is settled has no bit; choosing one is
an AND or an OR. The step function has constant size: $O(n)$ rows, constant
columns past the ports' staircase, and $O(n)$ commands.

## Construction and admission

The generator projects ignored inputs. Its tree is the complete reduced
residual DAG in natural order, a choice between a subtable and its
complement being one XOR. Each node is keyed by its selector level and
its two child identities. Equal children eliminate the selector; identical
keys reuse a node. Thus every repeated residual shares one signal.
Projection preserves the function because an ignored input cannot change its
output. The physical input ports remain in their original read order.

The tree is drawn on horizontal tracks. Input $i$ leaves its port on row
$2i$, and gates take three columns each in fold order: input junctions,
glyph, output dash. A gate sits on the first row $r$ at or below its upper
input's track with rows $r-1,r,r+1$ free, its inputs' own rows counting free.
A vertical leg at the junction column joins each track to its slot, crossing
others with `=`. When $r+1$ passes the lower track, that track first moves to
row $r+1$ in a junction column of its own. A row frees after its signal's
last read. Junction columns are at least two apart and a gate's slots two
rows apart, so different signals' junctions never touch. The drawing is
reparsed, and a wiring that joins two signals or a gate bound to the wrong
ones raises rather than ships. A tree is not drawn when its least possible
area, $3G+2$ columns for $G$ gates by the $2n-1$ port rows, exceeds every
lookup's; it could not win.

The width of each block length's lookup is the one whose worst table is
smallest, a function of $(m,n,k)$ alone. The race compares exact rectangle
areas before rendering; only drawings tied at the least area are rendered,
and the shortest ships. There is no order search or node-count cutoff.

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
native gates, NOT/AND/AND/OR with the complement shared per level.

Choosing the entries passes over a quarter as many groups per two inputs, over
four tables a quarter as long: $O(nT)$ character operations. Cutting them into letters, naming the blocks and
writing the rows cost $O(T)$.

## Execution and written workspace

A call takes one generation whatever its body does. A stage calls the selector
and at most three step functions, with at most two gates more, so the lookup
halts in $O(n)$ commands: at most $n+10$ through twelve inputs. The wires' widths
fall by a factor of four a stage until two copies of at most 36 bits, so the
signals and latches sum to at most $O(T)$ bits.

The longest gate path of a tree is at most $2n-1$: a mux at level $k$
reads its children and a complement, each at depth at most $2k-1$, through
at most two gates. Output and the quiet halt add two commands.

## Worst rectangle

At one, two and three inputs the exhaustive maxima are 10, 44 and 270
cells (`10`, `1110` and `11011110`). From four inputs the maximum is at most

$$
F(n)=\min_{k\le\min(5,n)} A_k(n),
$$

where $A_k(n)$ is the area of the length-$k$ lookup that names every block
it can. The race includes each $k$ at that width, and naming fewer blocks
deletes definitions, so no full-support table exceeds $F(n)$. An ignored
input keeps its port row and loses half the table. `test_worst_price_bounds_smaller_supports` evaluates every support
through twenty inputs; past that the table rows alone decrease by half.

Random tables attain $F$: the fixed `Random(0).getrandbits(T)` table does at
every arity from four through sixteen (`test_worst_rectangle_is_attained`
checks it through twelve, and the three maxima above). The attained area is
$1.02T$ at twelve inputs and $0.51T$ at sixteen, tending to at most $0.41T$.
