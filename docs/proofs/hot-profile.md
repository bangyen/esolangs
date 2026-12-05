# Hot resource maxima

Let $T=2^n$. A framed input consists of marker 1 and bit $b$. Applied to
two subtrees, AA0 reads the marker, then the bit: $1\,b\,0$ reduces to $b$,
which selects the subtree. A0A0 discards the marker and bit on an equal
split. Both routes reach a leaf DCC or DDC only after every input is read.

A full tree costs $7(T-1)+3T=10T-7$ characters. Its only possible tables
are parity and its complement: at height one the two children must differ,
and at each successive height the two full halves must differ. Replacing
a pair of equal leaves by a skip saves six characters; a higher skip saves
more. Flipping row 1 of parity creates exactly one equal leaf pair and
breaks symmetry. Thus the tree maximum is $10T-7$ through three inputs
and $10T-13$ once both parity programs select the list at four.

The list stores one literal output per set count. Write $I=0K$, and
$P(b,d)=S(S I(Kb))(Kd)$. On a selector $a$, three rewrites reach
$a\,((Kb)a)\,((Kd)a)$. The final cell is just $Kb$.
Set $H_1=SI(K\,\mathrm{data})$ and $H_{i+1}=SIH_i$.
The program is $H_n\,f\,K\,(DDC)\,(DCC)$ with
$f=AA0\,(SI(K0))\,I$. A zero keeps the cursor and a one takes its tail.
After $n$ reads, $K$ selects the head and that bit selects the framed leaf.

The list costs $24n+36$ characters, smaller than the full parity tree from
four inputs. The generator races it against the tree until ten. A constant
subtree of height $h$ costs $4h+3$. A nonconstant symmetric table splits
at the root, and from height two at least one of its overlapping profile
windows is nonconstant. Its tree therefore costs at least $2h^2+8h+3$
characters (13 at one input plus a node and a constant sibling per new
level). This exceeds the list cost from ten inputs.

## Rewrites

A plain node takes $5+b$ rewrites, a skip four and a leaf three. Through
three inputs parity on all ones attains $6n+3$. On the list a reader
exposes $f$ applied to its residual in two rewrites. After the $5+b$
branch rewrites, $I x$ costs one on zero; $SI(K0)x$ costs two on one and
leaves $x\,((K0)x)$. Reaching the initial data costs one further rewrite.

Each deferred tail opens a pair in three rewrites, then takes three to
reduce its selector to zero, choose the tail and enter it. Selecting the
final head costs five on an ordinary pair, one on the shortened final
cell. Choosing the leaf takes $1+v$ rewrites for the output bit $v$.
Including its three outputs, a row with $j$ ones costs
$8n+8j+10+v-4[j=n]$. All ones on the parity profile ending in one gives
the maximum $16n+7$ from four inputs.

## Workspace

Each live atom costs eight bits with multiplicity. Reading every input
and completing the output contributes $3+\operatorname{bl}(n)$ bits for
the pending bit, output parity, stop flag and input cursor. A tree starts
with at most $6T-3$ atoms. Reads exchange an A for one bit, and decisions
discard terms. Appending F when the final C needs an argument leaves just
two atoms. The full parity tree peaks at entry through three inputs, and
the single folded leaf pair in the maximum tree saves two atoms thereafter.

For the list, data has $7n+2$ atoms, $f$ has ten, and $H_i$ adds $3i+1$
to the data. Each residual $H_i f$, or $(K\,\mathrm{data})f$, thus has at
most $U=10n+13$ atoms. At most $n$ pending selectors of the form $(K0)x$
cost at most $U+2$ atoms each; the final K and
framed leaves add seven. During a read the reader duplicates $f$, and the
one branch duplicates its residual once. During traversal the two S heads
of a pair add at most two copies of its current selector, alongside the
remaining data. Reducing K, 0 and 1 cannot grow these terms. Thus all
phases fit $(n+6)(10n+40)$ atoms. At nine inputs this is below $6T-5$ and
its growth factor stays below two.

Through eight inputs, both possible final output bits and every list row
are checked by the [native interpreter test](../../src/esolangs/languages/hot/tests/test_boolean_hot.py).
The unselected literal bits have identical size and never reach the head.
The list peaks at 2,494, 3,382 and 4,406 bits at four, five and six inputs.
The tree wins at seven and eight and, by the bound above, thereafter.

## Best-case bounds

For every input count $n\ge1$, either constant table, on every row, attains
all three minima: $4n+3$ characters, $4n+3$ rewrites and
$32n+27+\operatorname{bl}(n)$ workspace bits.

A leaf has three characters and three atoms. At height $h$, a skip adds
four of each to one child. A branch adds three atoms and seven characters
to two children. By induction both counts are at least $4h+3$: even at
height one the second child contributes three atoms. The constant tree
uses only skips. Each costs four rewrites, each branch costs at least five,
and every row traverses all $n$ levels before its three-rewrite leaf.

The initial tree already contributes eight bits per atom to written
workspace. The constant tree peaks at entry: a read replaces one atom,
the skips discard terms, and the final implicit F leaves only two atoms.
Adding the three control bits and the input cursor gives the stated minimum.
A list starts with $7n+2$ atoms in its data alone, more than $4n+3$ at
every admitted list arity. It pays the same control and cursor costs.
Its $24n+36$ characters and at least $8n+6$ rewrites also exceed the
constant tree's costs, so the size race preserves all three minima.
