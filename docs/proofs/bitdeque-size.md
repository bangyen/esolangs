# Bitdeque worst-case bounds

The largest default templates at one through five inputs are 98, 155,
266, 372 and 564 characters. From six inputs the exact maximum is the
uniform suffix-word price $F$ below.

## Unary dispatch and source price

Write $T=2^n$. Use the largest $s$ with $w=2^s$ and $w+2s\le n+1$.
Set $k=\min(3,\max(1,n-6))$, $h=n-k-s$, $q=2^k$, $G=2^h$ and
$M=qG=T/w$. The load leaves the input bits in order, with alternating
positions complemented. Relabel the table by the same mask.
The first $k$ bits select a rank $i$. Push a one and $i$ zeroes.
Each positional prefix node ejects a bit from the other end. Its bank
pops flags until the one takes a jump to the selected suffix word.
No flags remain. A word entered with register one ejects one input and
branches to the selected half. For equal halves, PUSH EJECT POP
discards the input and restores the one. Four single-digit entries
implement the final bit's four functions: keep, invert or replace with
either constant. Each leaves just the answer bit on the deque.

Store only words that occur. Below the top layer put them in numeric
order. Every entry above the last-bit handlers occupies four commands.
Top words use decreasing frequency order, so the most frequent get
the shortest addresses. For a full uniform alphabet of $c=2^w$ words
each top address occurs $M/c$ times. Any other frequency distribution
on those slots, paired in opposite order to their widths, costs at
most that uniform sum. Deleting unused entries only moves addresses
earlier. Lower word bodies, prelude and prefix thus also cost at most
their complete prices. If at least six inputs are essential but others
are ignored, a competing projected bank brackets each omitted setter
with PUSH and POP POP. This preserves the load register and the
alternation of the kept inputs. The full candidate still bounds the race.

[The exact price](../../src/esolangs/languages/bitdeque/proof_formulas.py)
counts characters including separators, dropping the last separator.
For $a$ possible halves there are $a$ diagonal words with fixed cost
21 plus one address, and $a^2-a$ off-diagonal words with fixed cost
25 plus two addresses. Each child address occurs $2a-1$ times.
The setup, selectors, setters and tail have fixed spelling apart from
their resolved forward addresses. Each of the $M$ dispatch entries
costs ten characters plus its address digits. A prefix fork costs twelve
plus the width of its right target. At depth $j$ rank $r$ follows
$p=r2^{h-j}$ banks and $p+j-\operatorname{popcount}(r)$ forks in preorder.
Summing address widths at decimal cuts gives the full source price.
The program has $R$ filled commands, the address of its last INVERT.

## Why the witness wins the race

Let $H$ be the largest height with $L=2^H$ and $L+H\le n$.
Put $C=2^L$, $B=\sqrt C$ and $P=T/(2L)$. For $P=C/2$ concatenate
the $L$-bit words in numeric order. Otherwise take $P/C$ successive
shifts $d=1,\ldots,P/C$; for each, concatenate pairs $(i,i+d\bmod C)$
in numeric $i$ order. Undo the load mask. Each pair is distinct and
nonconstant, each word occurs equally often, and $s\le H$.
Thus the bank has uniform top frequencies and attains $F$. Every input
matters: upper nodes have distinct children, pairs differ, and the
complete alphabet distinguishes every suffix position.

The legacy tree emits $P-1$ upper forks with distinct one-targets and
$P$ distinct mixed forks. Each uses EJECT and GOTO. All destinations
start at or beyond $2n+6$. Upper one-targets are at least two commands
apart. For $P=C/2$, each nonconstant one-child costs an address: at
least $P-2$ distinct word targets. Otherwise the first cycle introduces
each word after zero on a one edge. Only the very first mixed zero edge
is fresh, so add $P-1$ INVERT/GOTO stubs. Each nonconstant word has
$2P/C$ address occurrences.

The $C$ words first appear in numeric order in both cases. Zero is
already placed when the first nonconstant word appears. The first row
with left half zero introduces every half in numeric order. Thus all
$C-2$ nonconstant word bodies find their zero child placed. Both literals
occur above the last input, enabling the general leaf form. Each body
occupies four commands, costs 25 fixed characters and its two address
widths, and the nonconstant half-words each get $2B$ references.
Distinct word addresses are therefore at least four apart, and distinct
nonconstant half-word addresses at least two apart.

[The finite comparison](../../src/esolangs/languages/bitdeque/tests/test_banks.py)
charges those minimum address widths against an upper price for the full
bank for each $n=9,\ldots,1024$. At six, seven and eight inputs the
actual trees use 892, 1,384 and 2,130 characters against bank prices
810, 1,278 and 1,792.

For $n\ge1025$, $q=8$, $w\ge512$, $n/w<2.05$ and $c\le2T/w^2$.
There are fewer than $1.01c$ dictionary entries, so their addresses
have at most $d=.302w+2$ digits. The whole bank has fewer than $T$
commands and prefix targets have at most $.302n+1$ digits. Setup, selectors
and tail cost at most $20n+500$ (there are only eight selector leaves).
Consequently
$$F\le20n+500+G(13+.302n)+M(10+d)+1.01c(25+2d)<.42T.$$
For the tree, $A=\log_{10}P>.297n$. Distinct upper targets alone cost
at least $(P-1)(A-1)$ digits by summing $\log_{10}i$ by integration.
If $P\ge C$ the mixed targets add at least
$(2P/C)(C-2)(\log_{10}C-1)$. Dividing by $T=2LP$ gives more than
$.44$, since $L\ge512$, $L\le n$ and $\log_{10}C>.301L$.
If $P=C/2$ the distinct mixed targets add $(P-2)(A-1)$; the next layer
adds at least $2B(B-2)(\log_{10}B-1)$. Again the total exceeds $.44T$.
Hence this witness attains the public maximum at every arity.

## Execution and written workspace

The public command maximum stays $7n+10$ from three inputs. A bank
executes three startup commands, $2n$ setter commands, $2k$ selector
tests, at most $q+3$ commands to write the flags, $2h$ prefix commands
and at most $2q$ dispatch commands. Higher word bodies cost at most
four each and a last-bit handler at most seven through the final INVERT.
This gives $4n+2s+3q+9\le7n+10$ from six inputs (check six through
twelve directly; thereafter $2s\le n$ and $q=8$). Each projected-away
input adds five commands. The legacy longest-path witness has at most
two nonconstant nodes per level and uses every input. Its tree wins
through twelve by native replay. From thirteen inputs it costs at most
$2n(25+2n)+40n+120<11T/n$: each node needs at most four commands and
two addresses of at most $n$ digits; the fixed terms cover both leaves,
load and trampoline. The inequality holds at thirteen and doubles faster
on the right thereafter. Even the bank dispatch alone costs $11T/w$.

The bank deque peaks at $n-k+q$ bits on the last selector. It holds $n$
at load; the scratch PUSH on a diagonal holds at most $s+1$.
A projected load can hold at most $m+2$ for $m<n$ kept inputs and its
flags use at most $m-k(m)+q(m)$. Both fit $n-k+q$. The cursor reaches
$R$ at halt and the register and rendered flag each cost one bit.
The uniform witness on the last selector thus attains
$$V=n-k+q+2+\operatorname{bitlength}(R).$$
A projection adds five filled commands per omitted input to an
$m$-input bank. The full count gains at least five per input: increasing
$h$ adds an entire prefix level, increasing $s$ adds a decoder level,
and increasing $k$ at fixed $h,s$ doubles the bank width.
At six, seven and eight inputs the old caps of 135, 199 and 299 commands
fit the same cursor widths as the bank counts 131, 197 and 281.
Thereafter $q-k=5$. The legacy cap below is at most
$4n+21+4(2P+2C)<32R$: the sum of the layer populations is at most
$2P+2C$, $C\le2P$, and $R\ge2M\ge4P$.
The five extra deque bits therefore cover any larger legacy cursor.

## Shared-tree command count and workspace

Consider the default truth-table template with its two-command
input setters. For $n\ge3$ the maximum filled program length is
$K=4n+21+2S$ commands. The terminal cursor equals the program length on every
row. The load reaches $n$ deque bits, the register reaches one bit, and
post-halt rendering adds one bit. Thus the arity-wide workspace maximum is
$n+2+\operatorname{bl}(K)$. Exhaustive generation gives command maxima
15 and 25 at one and two inputs, hence 7 and 9 workspace bits.

At height $h$ there are at most $C_h=\min(2^{n-h},2^{2^h}-2)$ nonconstant
nodes. A layer of $p$ parents and $c$ nonconstant children can use at most
$J(p,c)=\min(p,2p-c)$ repeated zero-edge pointers because each child needs at least
one fresh edge. Above the last input, a parent costs at most two commands
and a repeated zero costs two. Let $N$ sum the caps above the last input and
$S$ sum $p+J(p,c)$ over the same layers at their caps. These are the counts
in `proof_formulas.py`.

For positive body and pointer prices $u,v$, the sum of $up+vJ(p,c)$ is
maximized at the caps. Removing a parent loses at least $u+v$ on its own
layer and can recover at most $v$ on the layer above it. Formally, for
parent deficit $x$ and child deficit $y$ the loss is at least
$(u+v)x-vy$ since $J(p,c)=2p-\max(0,c-p)$. At height two use $J\le p$,
attained at the caps because $C_2\ge C_1=2$. Summing cancels the interior
deficits and leaves no term for missing last-level nodes.

With both constants present above the last input, the two bottom nodes
cost at most eight commands including their repeated zero edges. The
prelude, load and tail cost $7+2n$, and the two literal leaves cost $2(n+4)$.
The first literal leaf is reached on a fresh zero edge because the walk always
visits zero first. At that parent a pointer is lost even after allowing
for all $c$ nonconstant children, since one fresh slot holds a constant.
The total is at most $7+2n+2(n+4)+8+2S-2=K$.
With direct last-input forms, the two bottom bodies cost at most eleven
commands together and at most one literal leaf costs $n+4$. This also fits
$K$. A constant table emits at most $3n+3$ commands.

The witness `_pointer_table` constructs the saturated layers bottom up.
When $c>p$, start with $c-p$ disjoint pairs, then introduce each remaining
child on a one edge with the preceding child on zero. When $c\le p$, seed
the first pair with the zero literal and introduce each child on one.
Fill unused parent slots with distinct pairs. A distinct pair of child
tables determines a distinct parent. Each level is discovered in list
order, and equal pairs are used only after both child names have appeared.
At height two ($n\ge4$) a spare pair introduces the one literal above the
last input. The first bottom node is 01. Its zero literal is already placed
and its one edge places the other literal. Exactly one fresh zero literal
costs a pointer across the whole walk. The construction attains $K$.
At three inputs `01001011` attains 43 commands.

## Source characters

Put $d=\operatorname{digits}(K-1)$ since the end trampoline targets the
first of two final commands. Including separators, each general body costs
at most $12+d$ characters and each zero pointer $13+d$. The layer sum is
therefore at most $(13+d)S-N$. With both literals, add $47+d+12n$ for
setup, load and tail, $2(4n+23)$ for the literal leaves, and $46+4d$ for
the bottom bodies. Deduct $13+d$ for the fresh zero literal. This gives
$126+20n+4d+(13+d)S-N$. Direct bottom forms cost 67 characters together
and use at most one literal, yielding a smaller bound for $n\ge3$.
At five inputs the witness emits 564 characters and attains the bound.

### Short literal addresses

In the general form the first literal starts by address $4n+6$. The tree
starts at $2n+6$ and its first descent costs at most two commands per input.
Before the other literal appears, no nonconstant subtree has finished.
Every such subtree reaches both outputs. Only the active path, the first
literal body and repeated zero pointers to it can precede the second
literal. Charging four commands per active node plus $n+4$ for the first
literal gives address $7n+10$.

At the caps, each literal occurs on $R$ edges counted as follows. Start
with the two bottom masks. For each fully saturated parent layer with
$C$ internal children, add $2C+2$. Either side may contain the literal,
paired with any internal child or the other literal. A missing parent
can remove at most one of these edges per literal. The same holds for
a missing bottom mask. Other layers need contribute no edges to this count.

Let $a$ and $b$ be the nonnegative digit savings for the first and second
literal relative to $d$, capped so $a+b\le12+d$ by reducing $b$.
Deduct $D=(R-1)a+Rb$ from the character bound. The first literal falls
through once. If the second also falls through, the extra missing pointer
saves $13+d$, covering its lost digit saving. Reducing a general layer's
population saves at least $12+d$ per missing body after the neighboring
pointer allowances are combined. Each absent bottom mask saves its body
allowance of $23+2d$. Either saving covers both lost digit deductions.

In direct form at least one literal is absent above the bottom, forcing at
least $R-2$ missing general bodies. Before these missing bodies are counted,
its bound is already $4n-11+3d$ below the general bound. This difference
and the saved bodies cover $D$ since $a+2b\le3d$ and $a+b\le12+d$.

## Best-case bounds

Constant zero takes $16n+8$ characters and $3n+2$ commands before the
post-halt dump, both exact minima. Every row executes $n$ two-command
setters, $n+1$ POPs and a PUSH. The extra POP on the empty deque resets
the register to zero. Including trailing spaces, each setter costs
12 characters and each POP four; the final PUSH costs four.

Every nonconstant program executes each setter once. They push $n$
bits in total and the final deque holds one bit, so at least $n-1$
POP or EJECT commands must also execute. These removals occupy distinct
source positions: tree edges descend through residuals to one leaf;
a bank visits its load, selector, prefix and word levels once before
the final handler. The tree's return trampoline repeats no removal.
The tree additionally executes its entry GOTO, INVERT and second GOTO;
the bank executes INVERT, the load GOTO and the load's INVERT.
This gives at least $3n+2$ commands. In source, the setters with their
separators and the removals contribute at least $12n+4(n-1)$ characters
(counting one trailing space per token before subtracting the last).
The fixed entry alone contributes more than the remaining 13 characters.

Through six inputs the workspace minimum is
$n+2+\operatorname{bitlength}(3n+2)$ written bits. On constant zero the
deque peaks at $n$ bits, the register flips, the halt cursor equals
$3n+2$, and the dump writes one flag. Every competing layout through six
inputs also loads all $n$ bits before removing any. Its register and
dump flag change, and the distinct setters, removals and entry commands
above put its halt cursor at least as far out.

At seven and eight inputs constant zero attains 14 and 15 bits.
From nine through eighteen the minimum is 16 bits. Repeat the
64-bit word `9d53bc2ea7486ff7` (hexadecimal, most significant bit
first) over the last six inputs. At each of these arities the default
generator selects the six-input bank, and row zero attains 16 bits.

For the finite lower bound, trees and constants have the same floor
as before. A bank keeping $m$ inputs holds all $m$ bits after loading
and changes the register and dump flag. Its halt cursor is the command
count. In the generator's `Banks(n,m,*bank_bits(m),0).end`, setting
the dictionary block count to zero gives a lower bound on this count:
each actual block adds four commands. For each $7\le n\le18$ the
minimum of $m+2+b(\mathrm{end})$ over $6\le m\le n$ is 16, where
$b$ denotes bit length.

For every $n\ge9$ the exact minimum is $8+b(5n+101)$. Six kept
inputs give one selector bit, one suffix bit and no dictionary blocks,
hence exactly $5n+101$ commands. On row zero the six-input witness
takes selector rank zero. Its single sentinel replaces the consumed
selector bit, so the deque peaks at six. For $19\le n\le96$, the same
finite bank lower-bound calculation above gives $8+b(5n+101)$. From
$n=97$ onward, $5n+101\le2(3n+2)$, so the distinct-command floor
$m+2+b(3n+2)$ suffices for every bank with $m\ge7$. Trees and
constants retain all $n$ bits.

It remains to show that the projected bank wins the default size
comparison above eighteen. At 18 and 19 inputs the competing trees
have lengths 1198 and 1217. Adding two ignored leading inputs preserves
the alternating mask on the last six and adds two setters (24 characters)
and two EJECTs (12 characters). The word has both aligned pairs
`00` and `11`, so both constant leaf bodies are emitted, each gaining
two POPs (16 more characters total). Jump addresses can only widen.
Thus at $n$ inputs the tree length is at least $T=1198+26(n-18)$
for even $n$, or $T=1217+26(n-19)$ for odd $n$.

For $19\le n\le500$, emit the projected bank with the stated word
and the last six positions and compare its character count to $T$;
each is strictly shorter. For $n\ge500$ its length is at most
$1120+25(n-18)+55(d-1)$, where $d$ counts decimal digits of
$5n+101$. The 18-input bank has 1120 characters and 55 jumps.
Each added ignored load costs 25 characters, and each address gains
at most $d-1$ digits. Since $5n+101<10^{n/100}$ for $n\ge500$
(the ratio increases in favor of the exponential), $d-1<n/100$,
so this upper bound is below $T$. Finally the full bank requires
at least $11\cdot2^n/n$ characters for its prefix words, since the
suffix width is at most $\lfloor\log_2 n\rfloor$. This exceeds $T$
from 19 onward. Thus neither competing layout displaces the witness.
