# LaserFuck default bounds

Let $n$ be the number of inputs, $T=2^n$, $s$ the number of positive rows
and $w=12n+32$. Through six inputs the full parity tree attains the maxima.
From seven inputs the generator chooses the smaller grid area of the pruned
tree and the weighted lookup. Constants use a separate three-row reader.

## Source area

The flat reader starts its tree at column $6n+30$ on row zero. Each tested
bit advances four columns on zero or three on one, then contributes two or
three columns respectively to leaf cleanup. A skipped bit contributes four
columns in total. Output and halt add one or two columns. Thus the width
is at most $w$, attained on a fully tested path to a one. Each surviving
test adds one row. Through six inputs parity attains $w\max(3,T)$ cells,
including the startup funnel.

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

With $m$ essential inputs, $S=2^m$ projected rows and $p$ projected ones,
the lookup has three rows of width $11S+49n+3m+4-p$. The presets use
$3S-p$ columns, the reads $49n$, the arms $S-1+3m$ and the funnel and
cleanup the rest. Since $s-p\le T-S$, its area is at most
$B(s)=3(11T+52n+4-s)$, attained at full support. The row-count shortcut
skips a tree only when its leaf runs alone already cost the lookup's area.

Hence the largest public area at each such $s$ is $\min(A(s),B(s))$.
The tree bound increases and the lookup bound decreases. At $s=1$ the
tree wins and at $s=T/2$ the lookup wins for every $n\ge7$. Denser tables
cost at most $B(T/2)$ and constants at most $3(n+10)$. Let $c$ be the
first integer with $A(c)\ge B(c)$. The maximum occurs at $c-1$ or $c$.
The formula solves the linear crossing on the first dyadic interval whose
right endpoint reaches the lookup.

The spread table at $c$ ships the lookup even on an area tie. Every tree
row ends at a leaf and has length at least $w-2n-1>5w/6$. Its total length
therefore exceeds five sixths of the area, whereas the three-row lookup
uses at most two thirds of its area plus four characters. No full-support
table with fewer than $c$ positives can ship the lookup.

## Steps

At seed 2 the lookup takes its width minus one plus four steps per taken
arm. A full table therefore costs at most $11T+56n+3-c$, attained by the
spread table at $c$ on all ones. Projection takes at most $11S+56n+2$,
smaller since $S\le T/2$ and $c\le T/2$.

For a tree path let $h$ count skipped bits, $q$ count tested ones, $r$ be
the zero-based leaf row and $b$ be its answer. After the common reader a
skip costs four steps including cleanup, a tested zero six, and a tested
one eight plus its drop. The skipped command after a hash costs a step. The drops telescope to $r$. The reader and final
halt contribute $6n+30$ steps on one straight pass, plus $7(26)$ for the
multiply ring and $47(6n+10)$ for the retirement ring. This gives
$294n+682-2h+2q+r+b$ in total.
Thus a tree of height $H$ takes at most $296n+682+H$, attained by the
all-ones path ending at a positive last leaf with every bit tested.
Through six inputs use $H=T$ for the decision tree; the funnel adds no
leaf. From nine inputs even this full tree is faster than the lookup
maximum, since $10T-c>240n+679$.

At seven and eight inputs the leaf's own width is $w-2h-(1-b)$.
Any winning tree has area at most $B(1)$, hence
$r+1\le\lfloor B(1)/(w-2h-(1-b))\rfloor$. For $0\le h\le n$ and
$b=0,1$ this is at most $H+3h+1-b$, with $H=45,75$ respectively
($B(1)=5325,9705$). Substitution bounds tree execution by 2,799 and
3,125 steps. At seven, the spread table at $c=10$ has 46 rows. Move the
last chosen prefix's positive to its sibling and flip the first suffix
bit. This loses one test and preserves the full all-ones path to the last
leaf: the emitted 45-row tree takes 2,799 steps. At eight the lookup at
$c=15$ takes 3,252. The constant reader takes at most $n+488+b$ on a
last input of one (49 ten-step passes with the final reflection skipped).
Initial down and left headings add two funnel steps to every maximum.

## Written workspace

The metric sums the peak bit count of each changed component, including
the post-halt dump latch. In a tree the counter and $n$ raw input cells
cost at most seven bits each, including touch flags. The pointer and two
input counters cost $3\,\mathrm{bl}(n)$ together. The beam costs at most
$n+\mathrm{bl}(w-1)+2$ bits (row, column, heading); even at one input
the extra funnel row lies at column one. Skip and dump flags add one bit
each. Through six inputs parity ending on a one at the last row attains
every component maximum. This linear-in-$n$ ceiling also bounds the
constant reader and stays below the weighted maximum from seven inputs.

For a lookup selecting projected row $j$, tape cells before $j$ retain
their negative presets, $j$ becomes the answer, and higher answers are
decremented twice. The sweep leaves $2S+j+1$ allocated cells. Counting
values and touch flags gives $9S+3j-1-p+b-a$ bits, where $b$ is the
answer and $a$ counts input cells holding one before the sweep. Each taken
arm leaves a distinct one behind, so $a\ge\mathrm{popcount}(j)$.
Writing $d=S-1-j$ gives $m-\mathrm{popcount}(j)=\mathrm{popcount}(d)\le d$.
The endpoint thus costs at most $12S-m-4-(p-1)$. Before the return the
tape costs at most $6S+5$ (at most one transient ASCII cell). Exposing
the answer can only reduce this charge and each subsequent sweep write
or append has nondecreasing cost.

The pointer costs at most $m+2$ bits, the beam at most $n+7$ (width
below $16T$), the two input counters $2\,\mathrm{bl}(n)$ and the skip and
dump flags two. A proper projection has $S\le T/2$, and the pre-sweep
phase also stays below the full endpoint at $c\le T/2$. The full spread
table at $c$ takes every arm, selects its positive last row, and attains
all the component charges. The maximum is $12T+n+8+2\,\mathrm{bl}(n)-c$.

## Best-case bounds

Constant zero on the all-zero row with an initial up heading attains
all three minima: $3(n+9)$ text cells, $n+478$ steps to halt, and
$12+b(n+7)+2b(n)$ written bits including the dump, where $b$ is bit
length. The same run has the default reproducible heading. The constant
has three rows and width $n+9$; constant one adds a column. A default
tree has at least three rows and its reader alone reaches column
$6n+30$. A weighted lookup has three rows and width exceeding $49n$.

The constant ring overwrites one cell on each read. With final digit
zero it makes 48 decrement passes, one fewer than the 49-pass run
above, saving ten steps. Printing one adds an increment, and the
other funnel entrances cannot save a step. The tree path formula
above exceeds this minimum even when every bit is skipped.

From ten inputs even the lookup's $49n$ straight read and decrement
commands exceed $n+478$. For $7\le n\le9$, a lookup with at most three
essential inputs cannot win: its tree has at most eight rows including
the funnel (ignored levels never split), so its area is at most
$8(12n+32)<3(49n)$. A winning lookup therefore has $S\ge16$. Its width
minus one is at least $49n+10S+3$ by the lookup formula, exceeding the
constant time throughout this interval. Below seven the race omits it.

The constant stores one six-bit digit and its touch flag. The skip and
dump flags cost one bit apiece. The right-moving beam reaches column
$n+7$ before entering the halt cell, where it is removed. Its row and
heading cost three more bits together, including on the return leg
(which stays on rows zero and one). The input cursor and read count
both reach $n$. No other component changes on the witness. Every tree
and lookup likewise writes a raw digit, executes a hash skip, dumps,
and visits a column at least $n+7$ heading right. These components
therefore give the same lower bound on every row.
