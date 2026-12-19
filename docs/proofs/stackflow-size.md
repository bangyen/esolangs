# StackFlow worst-case source size

For every input count $n\ge1$, `size_terms(n, "")["S"]` is an upper bound on
emitted character count, exact through $n=12$: the reduced BDD through
$n=8$, a packed layout at $n=9$ and $12$.
A name is local to its continuation stack. Both stacks can use all
88 one-character names, then all $88^2$ two-character names, and so on.

From $n=9$, `stackflow_request` races the reduced BDD against packed-column
layouts (`m` in `{2, 3}`, `c` in `2..5`): each leaf at height $m+c$ pushes
$2^c$ chunks (each an $m$-input subtable) onto $2^c$ column stacks, and a
column-select tree pops one column into a shared $m$-input decoder on stacks 1
and 2. `_packed_size(n, m, c)` bounds each layout using the same level-cap and
balanced-spelling sums, and prices every fixed stack from its emitted text.

The column stacks are priced jointly (`_columns`). With $V=2^{2^m}-2$
nonconstant chunks, a chunk held by $h$ columns costs the shorter of $h$
dispatch lines and $h$ one-line redirects plus its own stack, the
generator's choice. Both are affine in $h$, so the cost is concave and an
even split of the holders maximises it. Shared stacks are numbered from
the output stack up by holder count, so pricing rank $r$ at that number
plus $r$ never undercuts the real one; ranks are split at the two-to-three
digit boundary, the more held chunks taking the shorter numbers. A column
holds at most one chunk per leaf, constants included; a constant's answer
rule is shorter than the dispatch line it displaces, so constants are
charged only past $V$ leaves. A table with $k<n$ essential inputs has
$k$ input stacks and the budgets of a $k$-input table, so no larger size.

At $n=12,16,19$ the bound of the cheapest layout
($(m,c)=(2,4),(3,3),(3,5)$) is attained by a balanced table: leaf $r$ is
rows $r\bmod P$, $P=2^{n-m-c}$; column 0 gives it the chunk numbered by the
low $2^m$ bits of $r$, column $j\ge1$ by the high bits of $a_jr+b_j\bmod P$
($a_1=1$, $b_1=0$, every $a_j$ odd). Every column then holds
every chunk equally often, the most spelling the even split allows, and
columns 0 and 1 make the leaves distinct. At $n=9$ a seeded table attains
it.

## Upper bound

At each nonroot height $h$, the number of distinct internal
names on either stack is at most $a=\min(p,2^{2^h}-2)$, where
$p=2^{n-h-1}$ counts positions on that side of the expanded tree.
The two omitted masks are constant leaves. Each name has one definition
and the total number of incoming mentions on its stack is at most
$I=\min(p,2a(a+2))$. Each emitted parent rule owns a distinct occurrence
of that parent in the tree. Alternatively, each internal child has at most
$a+2$ partners on the other side, and each ordered pair has at most two
parent rules, one per stack.

Give the shortest spellings to the most frequent names. Swapping an
inverted pair saves the frequency difference times the width difference.
Pad each level to $a$ names and $I$ incoming mentions. Increasing any
count can only increase the minimum spelling cost. Transferring one mention
from a more frequent name to a less frequent one until their counts differ
by at most one can only increase this minimum: the more frequent name
gets an equal or shorter spelling in an optimum for the balanced counts
(ties can be assigned either way). Thus if $I=qa+r$, use $a-r$ names of
frequency $1+q$ and $r$ of frequency $2+q$. Pool these frequencies over
heights on each stack. Stack 1 also has the root, of frequency two.

With one character per name, the root rule costs $42+d(n+2)$ and the
other rules cost $2a(42+d(h+2))$ per height, where $d$ counts decimal
digits. Each bit rule costs $26+d(n+3)+d(n+4)$, with two rules at
$n=1$ and four otherwise. Stack headers, fixed rules, initial contents
and separators cost $252+89n+2(n+3)+2\sum_{i=1}^{n+4}(d(i)-1)$.
Add the spelling cost beyond one character per mention on each stack.

A projection onto $m<n$ inputs keeps the $n$ four-character input slots.
It uses fewer input stacks and no larger stack numbers. Its $m-1$
nonroot heights have no larger name or mention budgets. Its root still
has two mentions. A missing bit on stack 2 can need a shorter halt rule
in its bit-rule slot. A constant uses just two stacks and one bit rule.

## Attainment

For $n\ge7$, let $h$ be the last height with all
$c=2^{2^h}-2$ nonconstant masks fitting on each stack, and put
$p=2^{n-h-1}$. Then $c\ge14$ and $c\le p\le(c+2)^2<2c^2$:
at the next height $p/2<(c+2)^2-2$, and $p/2$ and $(c+2)^2$ are powers
of two. Number the masks from zero. Parent $i=jc+k$, $0\le k<c$, joins
mask $k$ to mask $(k+j+1)\bmod c$. This lists all $c^2$ pairs before
repeating. Put the first $p/2$ parents on stack 1 and the next $p/2$
on stack 2. Each list has distinct parents. Every complete group of $c$
uses every child once on each side and the last partial group repeats
none. Both stacks attain the balanced frequencies at height $h$.

Join corresponding parents from the two lists, then repeatedly join
consecutive results. Every level above $h$ uses every position on each
stack with one incoming mention per name. Every level below $h$ contains
every nonconstant mask on both stacks, so each child there has exactly
$2(a+2)$ incoming mentions on its stack. All inputs are essential:
the complete mask layer distinguishes each lower input, the first
cyclic pair differs, and the two parent lists start at distinct ranks
modulo $c^2$. Higher joins have distinct first components. Both bits occur
on both stacks.

At one through six inputs the emitted witnesses have lengths 448, 681,
944, 1207, 1642 and 2427. All names fit in one character. At five inputs
rotate the second complete list by one to keep the selector essential.
At six inputs extend the four internal pairs with the four pairs of an
internal left child and a constant right child. These lists attain the
rule counts; their unequal mention counts add zero spelling cost.

With $T=2^n$, heights with $2^h<n/2$ have at most $n\sqrt{T}$ names in
total. The position budgets at the higher levels sum to $O(T/n)$. Each
rule costs $O(n)$ characters, giving $O(T)$ overall. At height
$h=\lceil\log_2 n\rceil$ the witness uses $\Theta(T/n)$ names per stack.
At least half need $\Omega(n)$ characters each, so the size is $\Theta(T)$.
