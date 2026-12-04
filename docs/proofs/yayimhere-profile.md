# Yayimhere-like esolang II resource maxima

Let $n$ be the input count. A nonconstant symmetric table has $n+1$
output bits in set-count order. Each list cell $r\,b\,(r\,d)$ supplies
its head $b$ and tail $d$ to its selector. The head is one atom: i or r.
Given output arms $L,R$, $i\,L\,R\,p$ reaches $L\,R\,p$, and
$r\,L\,R\,p$ reaches $R\,p\,L$. Both arms tuck the unused sibling
and remaining list into the existing junk after the output terminator.

Write $H_1=T\,\mathrm{done}$ and $H_{i+1}=O H_i$ with $Txy=yx$ and
$O=B W(C B)$, so $O h f=f(h f)$. Apply $H_n$ to the step, initial list
and junk i. The step reads one input digit, whose positive Church numeral
(1 or 2) chooses a branch by swapping continuations. Zero keeps the
cursor; one supplies its tail and puts the unused head into the junk.
After all reads, done selects the output arm. No selected branch forces
the junk, and no input tail is read beyond the last digit.

The spelling costs $32n+881$ characters, independent of the bits: each
extra reader adds 26 characters and each extra cell six. At one input
the tree wins. At two inputs the six nonconstant profiles all fit in
945 characters. From three, even a constant tree of height $h$ requires
at least $289+34h$ characters, by induction on skips, ordinary nodes and
crossed pairs. A nonconstant symmetric root cannot skip. An ordinary root
has two children with overlapping profile windows, at least one nonconstant.
Expanding that child once gives a lower bound of $835+102n$ before the
wrapper. For this bound a crossed child costs at least as much as an
ordinary node with two minimum-size children: its overhead is 497 instead
of 69 for losing one level on each side. A crossed root alone costs at
least $497+2(289+34(n-2))$. Both bounds exceed the list price.
The [source ledger](index.md#generator-ledger) is still attained by
the asymmetric cyclic trees from three inputs, and by 0100 at two.

## Execution

The [native fragment check](../../src/esolangs/languages/yayimhere_like_esolang_ii/tests/test_yayimhere_like_esolang_ii.py)
runs each fragment with opaque continuations and junk. Its step counts
include peeling the applications written in the fragment. An application
already on the argument stack saves one peel.

| Fragment at entry | Steps | Applications allocated | Other nodes allocated |
| --- | ---: | ---: | ---: |
| $O\,h\,f$ up to $f$ | 55 | 29 | 0 |
| Its pending $(i\,h)\,f$ up to $h$ | 3 | 0 | 0 |
| $T\,\mathrm{done}\,f$ up to $f$ | 15 | 6 | 0 |
| $\mathrm{step}\,f\,d\,j$ up to $f$, on bit $b$ | $272+141b$ | $132+70b$ | $3+b$ |
| $\mathrm{done}\,d\,j$ to halt on output $v$ | $15317-99v$ | $7435-35v$ | $306+v$ |

At every step the continuation receives exactly the selected cursor,
opaque junk, next input and original output receiver. Thus the rows compose
for any input order. The program starts with three peels. The $n-1$
outer readers cost $55-1+3$ each, and the base reader costs $15-1$.
At step entry three arguments are already on the stack; at done entry two
are. Summing gives $15275+326n+141j-99v$ steps for $j$ ones. The all-ones
row of the parity profile ending in zero attains $15275+467n$.
The tree costs at most $15243+139n+496\lfloor(n-1)/2\rfloor$:
a crossed selector takes at most 774 steps for two bits and must leave
one remaining bit. The tree attains 15,382 at one input; from two the list wins.

## Workspace

The [tree proof](yayimhere-workspace.md) gives the maximum for all arities
except two, where the list on 0110 and input 11 attains 259,568 bits.
To compare the finite list cases, generate one list filled with i and one
filled with r at each arity. Run every input row to halt in the native
interpreter, sampling WrittenState initially and after each step.
Changing an unselected literal preserves every address, written node and
opcode reached. Hence these two lists cover every possible profile for
each row, and parity or its complement realizes either selected literal.

| Inputs | Largest list peak in bits | Overall maximum in bits |
| ---: | ---: | ---: |
| 2 | 259,568 | 259,568 |
| 3 | 266,758 | 272,669 |
| 4 | 274,012 | 289,391 |
| 5 | 282,683 | 312,548 |
| 6 | 290,123 | 330,321 |
| 7 | 297,470 | 359,438 |
| 8 | 304,896 | 379,291 |

Including the four initial runtime nodes, the fragments allocate at most
$A=7412+231n$ applications and $M=311+4n$ other nodes. Every reference
therefore fits $w=\operatorname{bl}(32n+881+A+M)$ bits. The argument stack
holds at most twelve references (including the carried list, junk, input
and receiver); the head and output tail add two. Force frames are empty,
and the $n$ input bytes occupy one bit apiece. An application costs at
most $9+2w$ bits. Each other node costs at most $57+2w$, including its
opcode, references and payload (an input index fits $w$, a count fits
nine bits, and the single successor's fixed size is below this bound).
The total is at most $Q=A(9+2w)+M(57+2w)+14w+n$.

At eight through fifteen inputs direct substitution puts $Q$ below the
tree maximum. From sixteen, $w\le10+\lfloor n/4\rfloor$: the first four
lengths fit fourteen bits, then each block adds 1,068 nodes while the
address capacity doubles. The tree's two-zero witness costs at least
$(13765+389n)(n+9)+81438+796n$, using at least $(n-4)/2$ crossings in
the tree formula. Substituting $10+n/4$ into $Q$ gives a smaller quadratic
at sixteen with smaller derivative and leading coefficient thereafter.

## Best-case bounds

The shortest source has $\min(291+34n,881+32n)$ characters. Constant one
attains the tree term: a 289-character leaf, $n$ skips and the two-character
wrapper. The tree induction above gives the matching floor. From two
inputs every nonconstant symmetric profile has the stated list length.
The two sizes tie at 295 inputs.

Constant one also attains the execution minimum, $15142+54n$ steps on
every row. Peel the outer application once. With junk, stream and receiver
already supplied, a skip costs 54 steps for either bit. An ordinary
selector costs 124 or 139; a crossing costs 758, 773, 759 or 774 in row
order. These counts follow by running each emitted selector inside the
wrapper with distinct opaque atoms as children, stopping when the head
reaches one. Each returns with the receiver, advanced stream and unevaluated
junk as arguments, so the counts compose. Under the same calling convention
the zero and one leaves take 15242 and 15141 steps to halt. Every selector
therefore costs at least 54 per consumed bit. The list formula above
costs at least $15176+326n$.

Minimum workspace is $\Theta(n\log(n+1))$ bits. Every route consumes all
$n$ bytes. Each read allocates a distinct input-tail node carrying the next
index, and the written graph retains all their payloads, costing at least
$\sum_{i=1}^n b(i)$ bits for bit length $b$. The list upper bound $Q$ above
is $O(n\log(n+1))$ and applies to parity at every $n\ge2$. At one input
the exact minimum is 211135 bits, attained by constant one on row zero,
by generating all four tables and measuring both rows of each to halt.


At two inputs the exact minimum is 214371 bits, attained only by
constant one on row 00. Generate all sixteen tables and run their four
rows to halt, checking the output and sampling WrittenState at each step.

At three and four inputs the minima are 217576 and 220084 bits.
Constant one attains both on the all-zero row. For the lower bounds,
group every table and row by row, visited selector types and leaf.
Within a tree group retain only the componentwise minimal vectors of
unentered sibling lengths in path order. The [tree address comparison](yayimhere-workspace.md)
proves that shortening these siblings can only decrease the measured
workspace. For list programs the row and output literal suffice as above.

This reduces 2048 and 1048576 table/row pairs to 180 and 808
representatives. Run each to halt and check its output. The final
allocated graph alone exceeds the witness total on all but eight and
sixteen runs respectively: sum the opcode bits and the widths of both
address fields and the payload on every runtime node, including the
four initial nodes of this written component. Sampling all components
at every step on the survivors gives the stated minima.

For five through fifteen inputs the exact minima in bits, in order, are

```
221609 223372 227536 231456 232811 234037
235335 236714 238064 239677 241706
```

At eight inputs the last-input projection on 00000001 beats constant
one on row zero by 78 bits. At every other listed arity constant one
on row zero attains the minimum. Generate and execute each witness.

For the lower bounds, record every newly allocated node in each opaque
tree fragment from the native selector check. Price its opcode and
payload as usual (an input tail can be priced at index one). To lower
bound its two address fields use the following substitutions. In a
template of source length $L$, the initial stream, pair, successor and
zero have addresses $L$ through $L+3$, and the opaque junk is $L+4$.
With lower bounds $B,S,R$ for the fragment's source offset, total
source length and next runtime address, replace a source address $i$
by $B+i$, an initial address $L+i$ by $S+i$, junk by zero and a
new address $L+5+i$ by $R+i$. Leave absent fields zero. The stream
passed to a later selector can only have moved up. On the real path
larger opaque children only increase source addresses. This prices
the same allocations from below, without running the rest of the tree.

Let $s,p,c$ be the numbers of skips, ordinary choices and crossings,
so $s+p+2c=n$. For a leaf of length $l$, take
$S=2+l+34s+358p+786c$: each choice or crossing has a sibling of
at least 289 characters. Price every selector at $B=1,R=S+4$, taking
the cheaper trace over its input bits. Price the leaf at $B=1+7s$
(the wrapper and the suffix of every skip) and
$R=S+4+31s+62p+384c$ using the allocation counts. Sum these prices
for each leaf and take the smaller. For lists, just the output leaf
and the local step references suffice: the leaf is in done, before
the step and data in source order. Use $S=881+32n$, $B=1+|\mathrm{step}|$
and $R=S+4+135n$ for either leaf, then add $104n\,b(S)$ from the
read steps as below. This exceeds the witness at each listed arity.

Comparing the tree floors to constant one rules out every crossing.
One ordinary choice survives at 7–11 and 15; two survive only at
eight. For these paths try every placement and direction, with zeros
at the skips. The 54 skip transitions have identical registers on
either bit; the only changed allocation is the unused numeral's
payload, smaller on zero. For two choices replace each unentered
sibling by constant one of its required height, a lower bound by the
tree address comparison. For one choice the selected subtree is
constant. Use the opposite constant as sibling: it must differ, and
any nonconstant sibling costs more than either constant, since its
first ordinary or crossed selector costs at least 289 extra characters
over the skipped levels. Run these shorter paths and both all-skip
trees. On entering the leaf one can discard a path if its existing
graph plus the relocated leaf already exceeds the witness. Otherwise
measure the full run. None beats the listed attainable totals.

More precisely, the minimum is $59n\log_2 n+O(n)$ bits. The constant-one
tree has $n$ skips, each allocating 58 reference fields. Its leaf and
registers add only constantly many references. Both source and runtime
node counts are $O(n)$, so each address needs at most $\log_2 n+O(1)$
bits. The remaining fields excluding input indices cost $O(n)$ by the
tree fragment ledger. The indices add $n\log_2 n+O(n)$ bits.

For the matching tree floor count both address fields of each newly
allocated application or repeat. In the native opaque-selector check
the counts, in binary row order, are 58 and 58 for a skip, 120 and
136 for an ordinary choice, and 760, 776, 762 and 778 for a crossing.
Each selector returns fresh junk. Thus at least $58n$ reference fields
persist, and only the first selector can copy the initial junk address
(at most four copies). Stream, receiver and subsequent junk arguments
are runtime addresses, each at least the source length and hence at
least $n$.

The other references target the selector's own source or the roots
of its opaque children. Distinct visited selectors occupy disjoint
source fragments, except that a child's root can also be named by its
parent. Consequently each source address occurs in at most two such
fragment counts, each of at most 778 fields. Among any $58n-O(1)$
counted references, the total shortfall from charging $\log_2 n$ per
field is therefore $O(n)$: at most $1556\cdot 2^k$ source references
have addresses below $2^k$, and the sum of these bounds through
$k=\lceil\log_2 n\rceil$ is $O(n)$. The input-index payloads give
the additional $n\log_2 n+O(n)$ term.

The list cannot attain the minimum for sufficiently large $n$. In the
native opaque list-step check mark the next fresh address before entry.
Of the two fields in each newly allocated application or repeat, 104 on
zero and 162 on one point at or above that mark. These references are
to allocations within the step, independent of the supplied continuation,
cell addresses and junk. In the full program their width is at least
$b(32n+881)$. Across all reads this alone costs at least
$104n\,b(32n+881)$, exceeding the constant-one upper bound eventually.


In particular, a minimizing tree run uses only $O(n/\log n)$
non-skip selectors. With $p$ ordinary selectors and $c$ crossings,
the same field count is at least $58n+62p+644c$: an ordinary choice
replaces one 58-field skip and a crossing replaces two. The bound
on the total shortfall from pricing fields at $\log_2 n$ is still
$O(n)$, since the multiplicity bound applies to all the counted
fields. Adding input indices and comparing with the constant-one
upper bound gives $(62p+644c)\log_2 n=O(n)$.
