# Nandypants worst-case source size

The maxima at one through four inputs are 50, 74, 120 and 176 characters
by exhaustive emission. From five inputs the maximum is the full
uniform word-bank price $F$ below.

## The word banks

Let $T=2^n$. Take the largest $s$ with $w=2^s$ and $w+2s\le n$.
Set $k=\lfloor n/3\rfloor$, $h=n-k-s$, $q=2^k$,
$G=2^h$, $M=qG=T/w$ and $c=2^w$. Tape B stores the low bit of
each input byte in order, with a one sentinel just before the suffix.
Reading the seven junk bits into the next cell leaves it zero.
The first $k$ bits mark exactly one of $q$ flags on A. The next $h$
bits choose one of $G$ banks by forward odd labels. The bank scans
the flags over the B sentinel: exactly one backward even jump fires.
Its destination decodes the final $s$ bits. At each level the current B
bit selects a half-word; equal halves use the blank neighbor of the A flag
to set B to one and jump unconditionally. At the bottom the two printers
use odd labels, and a diagonal steps to the blank B cell past the input.
Both printers enter with A one and B zero. Each prints the selected ASCII byte.

Every even name has one definition. At the top level its other uses are
the occurrences of that word among the $M$ entries. At a complete lower
level of $a$ words each is a jump target $2a-1$ times: the next
level has all $a^2$ pairs and a diagonal needs only one jump.
Assign even names $0,2,\ldots$ in decreasing order of occurrences.
An exchange of two names proves this minimizes their total digit cost.

A complete alphabet with uniform top frequencies maximizes that minimum.
To see this, retain its label slots, including the slots of absent words.
Assign the most frequent top words to the shortest top slots. Their
weighted digit sum is at most the uniform sum, since frequencies and
widths are oppositely ordered and the total frequency is fixed.
All lower words have at most their complete incoming count, and an absent
word has no definition. Reassigning all names optimally can only save more.
Fixed syntax and separators also peak in the complete decoder: every
fork and bank remains, and each absent word removes its body and boundary.

[The price formula](../../src/esolangs/languages/nandypants/proof_formulas.py)
sums decimal widths across each cut. There are $q+G-2$ prefix and selector
forks, each with one move and two occurrences of its odd label starting at 9.
Setup costs $10n+6$, selector leaves cost $q(q+4)$, the join costs two,
and bank moves cost $G(q+2)$. At a level of $a^2$ words, bodies contribute
$2a^2+2a$ fixed characters above the bottom (two extra on diagonals).
At the bottom the four bodies have two moves each and six one-digit
printer operands. Add both printers and the spaces: one per fork, one per
word definition and three more at the root and printer boundaries.
Counting each numeric token once gives the corresponding maximum $R$ in
tokens. Constructing the banks costs $O(T)$: even sorting $O(c)$ words of
up to $w$ bits takes $O(cw^2)\subseteq O(T)$ by the choice of $s$.

If $m\ge5$ inputs are essential and $m<n$, a third candidate uses their
$m$-input banks. It consumes each omitted byte with eight reads in the
next free B cell; the final junk bit clears it before reuse. The full
bank candidate still bounds the winning source. In the matching witnesses
the upper subtrees are distinct, every mixed pair has unequal words,
and every word occurs. Thus all input positions are essential.

## A witness for both layouts

Take the matching table constructed below. At the largest complete width
$2^H$ it contains every word equally often. Since $s\le H$, the same
holds for its aligned $w$-bit words. XORing every such word with one
fixed mask permutes both alphabets and preserves the matching order and
upper tree. These permutations give the execution and workspace witnesses.

Write $C=2^{2^H}$ and $P=T/(2\cdot2^H)$. The chains contain $P-1$
upper forks, $P$ distinct pair blocks and $C-2$ nonconstant words.
These use eight reads each except for seven saved at the root; add five
setup characters and the two twelve-character printers. The upper forks
each need a jump and its distinct target definition. For $P=C/2$ the
pair blocks likewise have unique children, so at least $P-2$ further
jump/definition pairs survive the two constant words.

Otherwise $P\ge C$. No internal word is ready before the last matching.
Each chain reaches at most one pair block, hence at least $P-C/2-1$
labeled heads precede the first internal word. At least $2P-4P/C-C/2$
mixed jumps reach internal words: the two constants occur $4P/C$ times
and at most $C/2$ edges fall through. All $C-2$ internal words need
definitions. Their label width is at least that of $2(P-C/2-1)+1$.

[The finite comparison](../../src/esolangs/languages/nandypants/tests/test_banks.py)
prices these occurrences and exceeds $F$ at each $n=7,\ldots,1024$.
At five and six inputs the native public generator attains 217 and 291
characters on all three matching witnesses.

For $n\ge1025$, $w\ge512$, $c\le T/w^2$ and $n/w<2.05$
by maximality of $s$, and $q\le2^{n/3}$, $G<2^{2n/3}$. There are fewer than
$1.01c$ decoder words. Every
even label has at most $d=.302w+2$ digits. Each definition, body and
separator costs at most $3d+6$. Each odd fork costs at most $2(.302n+1)+2$
characters since its label is below $T$. Thus
$$
F\le 11n+200+q(q+4)+(q+G)(.604n+4)+G(q+2)+Md+1.01c(3d+6)<.48T.
$$
Here $Gq=M=T/w$ and $Md\le.306T$; the terms in $q^2$ and $nG$ are below
$n2^{2n/3+2}$. The formula gives $.304T$ at 1,025 inputs.
For the chain put $A=\log_{10} P>.297n$. Summing $\log_{10}i$ by
integration gives at least $(P-1)(A-1)$ digits in $P-1$ distinct names,
and at least $(P-2)(A-1)$ in $P-2$ names. For $P\ge C$, at least
$1.998P$ mixed occurrences have labels at least $P-1$. Either case gives
more than $3.99P(A-2)>.58T$ digits alone, using $T\le2nP$. The banks
therefore win on the witnesses in every regime.

## Commands and workspace

Setup takes $10n+6$ commands. Selector $i$ costs
$2k+k-\operatorname{popcount}(i)+2i+7$, including setting the flag and
joining the prefix root. Each zero adds a definition visit; there are at
most $q-1-i$ zeros. The last selector maximizes this price and takes all
$2q+2$ bank commands. The all-zero prefix visits all $3h$ commands.
A higher suffix diagonal costs six including its definition, any other
pair at most five. The bottom pair costs at most five. The zero printer
takes fifteen commands including both end labels. The total maximum is
$$
E=10n+2k+4q+3h+6s+27.
$$
The bank's flag scan is the $4q$: with $q=2^{\lfloor n/3\rfloor}$ the
count grows as $T^{1/3}$, 354, 814 and 4,515 at 15, 21 and 30 inputs.
Use the last selector, zero prefix and all-one suffix. XOR the selected
word to the repeated pair 10: every higher pair is diagonal, the last bit
takes the longer bottom path and prints zero. The chain ceiling $12n+16$
is smaller. Through four inputs the prior chain maxima are 29, 40, 52 and 64.

Write $b(x)=\max(1,\operatorname{bitlength}(x))$. B writes only cells
$0,\ldots,n+1$. The all-one input fills them simultaneously on the last
byte's junk bits. A writes at most zero and one flag, with maximum index
$q+1$. The input cursor peaks at $n$. During preload the four buffered
I/O fields cost at most ten bits and the A pointer is zero. In traversal
they cost four bits, covering the temporary extra bit when the A pointer
visits $q+2$. During printing they cost at most eleven: outgoing 49 and
seven used bits, plus two zero input fields. The pointers cost at most
$b(q+1)+b(n+1)$. The last pending bit has PC at most $R-2$ because the
end label follows it; empty buffers cover the later PC increase.
Set the last word to all ones by XOR. The all-one row takes the bottom
diagonal to the last printer and attains every component peak. Thus
$$
V=b(R-2)+2b(q+1)+b(n+1)+12+\sum_{i=0}^{n+1}b(i)+b(n).
$$
When chains win, their token count is at most their source size, at most
$F\le(n+2)R$ by the largest bank label and its optional space.
Their workspace is at most $b(R-2)+b(2(n+2))+b(n)+16$, below $V$.
Projection adds $8(n-m)$ commands to an $m$-input bank.
As $n$ increments, $s$ and $k$ never decrease, and $h$ falls by one only
when both grow (first at 23 to 24), where $2+4q$ more than repays its three.
Thus $E$ grows by at least ten per input. The full token count also grows
by at least ten, by direct pricing at $n=5,\ldots,399$: the setup adds ten
and the $M$ top references double every input or two.
Projected pointers and tape extents fit the full bound, even if an omitted
input reads into the final scratch cell. Through four inputs the chain formula is $b(r-1)+b(n)+16-C_0$ for
$r$ tokens, where $C_0$ marks a constant prefix. The source maxima
bound $r$, and their witnesses have 49, 71, 111 and 154 tokens.
This gives exact workspace maxima of 23, 25, 25 and 27 bits.

## Shared-chain size ceiling


Let $x$ be the number of nonconstant parents and $y$ the number of
nonconstant children in the next layer. Assign each child to its last
parent in emission order. That parent follows one newly ready child.
Each parent receives at most two, so at least $f=\lceil y/2\rceil$
edges fall through. At most $2x-f$ jump operands remain. At most $2x-y$
children have multiple incoming edges. A followed child with just one
incoming edge needs no label. Thus references plus definitions for the
layer cost at most
$$
G(x,y)+2=\min(2x+\lfloor y/2\rfloor,\ 4x-y)+2
$$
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
$$
PD-2\big((10^D-10)/18-(D-1)\big).
$$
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
$$
H=4q+2c+\begin{cases}0&q=c/2,\\c/2&q\ge c.\end{cases}
$$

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
