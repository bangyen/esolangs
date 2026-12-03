# Nandypants source characters

Exhausting all truth tables at one through four inputs gives 50, 74, 120
and 176 characters. From five inputs the label-chain ceiling exceeds the
true maximum by at most $O(2^n/n)$ characters. The exact leading term
depends on where the diagram first contains every possible subtable.

## Charging a layer

Let $x$ be the number of nonconstant parents and $y$ the number of
nonconstant children in the next layer. Assign each child to its last
parent in emission order. That parent follows one newly ready child.
Each parent receives at most two, so at least $f=\lceil y/2\rceil$
edges fall through. At most $2x-f$ jump operands remain. At most $2x-y$
children have multiple incoming edges. A followed child with just one
incoming edge needs no label. Thus references plus definitions for the
layer cost at most
$$G(x,y)+2=\min(2x+\lfloor y/2\rfloor,\ 4x-y)+2$$
label occurrences, including at most two constant targets. The number of
definitions alone is at most $\min(y,\lfloor4x/3\rfloor)+2$: the
nonconstant heads number at most $\min(y,2x-\lceil y/2\rceil)$.

Charge one read per root and eight per other nonconstant block. A one
edge to an internal child with just one incoming edge always falls
through: the generator prefers it as soon as it is ready. Hence the
number of extra `v` moves is at most $V(x,y)=\min(x,4x-2y)$. Indeed
among $2x$ edge slots, repeated or constant destinations occupy at most
$2(2x-y)$: a $k$-fold destination uses $k\le2(k-1)$ slots for $k\ge2$.

At depth $d$ substitute $x_d=\min(2^d,2^{2^{n-d}}-2)$ and $x_n=0$.
Increasing one population by one gains at least two in its outgoing
$G$ and loses at most one in its incoming $G$. For $8x+V$ the eight
read characters alone cover the incoming loss of at most two. Therefore
the **sums** of these two charges are upper bounds at simultaneous
population caps. For the head count the bound $\min(y,4x/3)+2$ is
already monotone in both arguments.

Write $I=\sum x_d$, $P=2n+\sum G(x_d,x_{d+1})$, and let $L$ bound
the number of named heads, capped at $\lfloor P/2\rfloor$. With $m$
names the widest odd label $2m+1$ has $D$ digits. Each name occurs at
least twice, so its short spelling saves at least twice the deficit to
$D$. The digit ceiling is
$$PD-2\big((10^D-10)/18-(D-1)\big).$$
The subtraction counts odd labels from 3 below each decimal threshold.
At a threshold the ceiling increases by $P-2m_{\rm short}\ge0$, so we
can use $m=L$. There is at most one separating space per named head:
a jump operand follows a read or a `v`. Each answer's constant ladder
telescopes to at most $8(n-1)+7$ reads. Including the five-character
prologue, the root's seven saved reads, both twelve-character printers,
and their two end labels gives $8I+\sum V+16n+22+L$ characters outside
the named jump labels. The constant-root source has at
most $8n+13$ characters.

## A table approaching the ceiling at every arity

Let $h$ be the greatest integer with $h+2^h\le n$, $c=2^{2^h}$ the
alphabet of $2^h$-bit words, and $q=2^{n-h-1}$ the number of word
pairs. Thus $c/2\le q\le c^2/2$ and $q=\Theta(2^n/n)$.
Use $2q/c$ perfect matchings of the word alphabet. For masks
$1,2,\ldots,c-1$ pair each word with its XOR by the mask, smaller
word first. If a final matching is needed, reverse the first one.
Every ordered pair is distinct and every matching contains every word.

Place the pairs in the order in which a complete upper tree visits their
blocks. First it follows ones all the way. Each subsequent chain starts
at an unplaced zero child in breadth-first order, then follows ones.
Descending below a pair cannot reorder those upper chains. This leaves
the final matching incident to every word. Let
$$H=4q+2c+\begin{cases}0&q=c/2,\\c/2&q\ge c.\end{cases}$$

* Above the pairs, $q-1$ parents have two unique internal children.
  Each uses one jump and one definition. The cap gives the same $2(q-1)$.
* For $q=c/2$ each word occurs just once. The pair layer likewise costs
  $2q+O(1)$ occurrences; the two constant words account for the boundary.
  For $q\ge c$ each word occurs at least twice, and every internal word
  waits for the final matching. Only its $c/2$ parents can fall through.
  There are $2q-c/2+O(1)$ jumps and $c+O(1)$ definitions. Substitution
  into $G(q,c-2)$ gives the same $2q+c/2$ to within a constant.
* The $c-2$ internal word blocks contain all ordered pairs of half-words
  except the two constant words. At most $\sqrt c$ children fall through,
  saving at most two jumps apiece. This level therefore has at least
  $2c-O(\sqrt c)$ occurrences. Its ceiling and all levels below it
  together add at most $2c+O(\sqrt c+h)$.

Consequently the ceiling counts $H+O(\sqrt c+n)$ occurrences, and the
witness has at least $H-O(\sqrt c)$ of them. To price the **digits**,
put $D_0=\log_{10}q$. There are $O(q)$ heads. A set of distinct names
used at most twice loses only $O(q)$ digits relative to $D_0$ apiece:
summing the number below $q/10^j$ gives a geometric series. This covers
the upper tree, and also the unique pair children when $q=c/2$.

When $q\ge c$, the first $q-c/2$ pair blocks precede every word block.
A contiguous string of unnamed blocks follows child edges and therefore
contains at most one block at any given depth. Thus all word and
half-word labels have rank $\Omega(q)$, losing at most a constant per
occurrence. For $q=c/2$, before the $j$-th half-word head, at least
$j\sqrt c-2$ distinct word blocks have been emitted: take every word
whose first half is among these $j$ heads and exclude the two constants.
Its rank is therefore at least $j\sqrt c-O(1)$. Each half-word occurs
on at most $2\sqrt c$ word edges. Summing the label deficits costs
$O(c)$ digits, since $\sum_{j\le k}\log(k/j)=O(k)$.

Both the ceiling and the emitted witness hence have length
$H\log_{10}q+O(q)$. Here $(\sqrt c+n)\log q=O(q)$ and all fixed
instructions, separating spaces and constant ladders cost $O(q)$.
