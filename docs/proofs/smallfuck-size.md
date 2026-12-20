# Smallfuck worst-case source size

At one through five inputs the maximum is 16, 83, 136, 239 and 429
characters. These arities retain the banded tree and affine chain. The
five-input bound pairs the 65 maximal price vectors on each four-input
half, as in revision `272e6fdf5`. From six inputs, put $T=2^n$,
$k=\min(n-2,\max(\lfloor\log_2n\rfloor+1,\lfloor(n-1)/2\rfloor))$,
$w=2^k$, $h=n-k$, $B=T/w$ and $M=\max(w+1,3k)$. The exact maximum is

$$
3T/2+15B+13n+h(h+12)+k(2h+10-k)+(k+6)w+(4k+2)M-41.
$$

It gives 535 characters at six inputs and 3,231 at ten.
[Integer formula](../../src/esolangs/languages/smallfuck/proof_formulas.py)

## Upper bound

The $4n$ setters put input $i$ at cell $3i$. Compact the first $h$
inputs to cells $2i$ in increasing order. The once-only loop for input $i$
transfers a set bit through distance $i$ and returns. The suffix bits
move past the inputs and the word, to cells $3h+M+j$, through distances
$M-2j$. The loops cost $4+2d$ at distance $d$ and the walk between them
$9n-12$, ending on cell zero.

A full prefix fork has 15 characters. A leaf marks the ones or the zeros
of its word, starting at cell $2h$, and walks on to the cell past the
last mark of any word, at most $w$ moves. Each level ends one cell further:
the one arm's loop exits on that empty cell, and the zero arm's test
one cell on fails. An equal pair needs one child and three moves, so
pricing the whole tree of $B-1$ forks bounds either polarity. Together
the two versions write $T$ marks, and the inverse costs one character more,
so the shorter writes at most $T/2$. The forks end on cell $3h+w$, short
of the suffix bits, and nothing walks back.

Fold the word on successive suffix bits, starting with the lowest bit.
At distance $d=2^j$, a set bit copies the upper flag onto its lower
partner in each of $c=w/(2d)$ pairs. A zero bit keeps the lower flags.
The next round doubles the stride. In the end only the flag at $2h$
matters. Clear cell 2, which may contain an untested prefix bit, and
transfer the answer there. The inverse version first flips the cleared
cell.

From selector $u=3h+M+k-1-j$ and back, the round costs
$2(u-2h)+w+7c+3$. This includes the round trip to the flags, four
stride moves per pair less the final move to the next pair, and the
loops and flips. Reaching the first selector costs $M-w+k-1$ and
moving between them $k-1$. From the last selector, clearing cell 2 and
transferring the answer costs $9h+M-1$. Add these prices to the reader,
setters and forks for the displayed integer. Every table races
this full-input lookup. Projected lookups and older generators can only
lower its price.
[Emitter](../../src/esolangs/languages/smallfuck/lookup.py)

## Attainment

At six through ten inputs, the witness cycles through four-bit words
ending in 01 or 10. From eleven inputs it uses sixteen balanced octets
in complement pairs. The final two bits of every word differ. At fixed
high and low index chunks, varying the four middle index bits visits
the entire octet alphabet. Thus half the words end in a one and half in
a zero (the last-octet offset within a word is fixed on the low index bits).
Set the leading bit of the first octet, leaving its last pair intact.
This shifts the two mark counts by one in opposite directions and makes
the inverse version attain the floor of their mean. Each prefix splits.
The finite witnesses through seventeen inputs attain the price in the
public generator.
[Witnesses](../../src/esolangs/languages/smallfuck/tests/formulas.py)

For $n\ge20$, the indexed octets have unequal nonconstant nibbles, and
every pair of aligned sibling blocks above them differs. The edited
octet is unique and has odd weight, so the suffix depends on all three
low bits and cannot be affine. Complementing the table or reversing
row order preserves these properties and all repeat counts.

Let $M=T/8$, $m=\lfloor(n-6)/2\rfloor$ and $u=n-7-m$. For an aligned
block of $2^j$ octets, $0\le j\le m$, at most
$2^{-4-\min(3j,u)}$ of the octets share its block value. Above that
range there are no repeats. The one-definition-per-level scheme thus
defers less than $0.081M$ octets at or above their own level. A
same-level bank has at most $j+3$ flags available. It covers at most
$3M/16$ octets, attained as an allowance at $j=0$. For $j\ge1$,
$j+3\le3\cdot2^{3j}$ and $m+3\le3\cdot2^u$. Paired roots defer
only four-row or smaller work. At least $S=13M/16$ octets survive in
each competitor. [Block counts](qrain-size.md#attainment-against-the-flag-tree)

Count the surviving octets and their ancestors. Each needs a full split,
including the octet's split between its two nibbles. The subtree has at
least $2S-1$ such nodes. Each split costs eleven local characters from
its own flag back to that flag, excluding its two arms. On each edge
between counted nodes, the child flag is three cells beyond the parent
flag. Entering costs at least three moves and returning to the parent's
bit or flag costs at least three more, including paths through a band
transfer. The competing source is therefore at least $34S-23$ characters
before counting the nibble bodies, setup or decoder, above $3.4T$. Since
$w\ge512$, the lookup's $3T/2+15B$ is below $1.6T$. Its other terms are
at most $(5k+8)w+3n^2<T/8$ from twenty inputs. Hence the
lookup wins and attains the maximum at every larger arity.
[Tree emitter](../../src/esolangs/languages/smallfuck/_tree.py)

## Native resources

A projected reader also clears discarded inputs, leaving the same blank
word region. The head stays within the initial walk to $3n$, and the
tape still has one bit per source character. The existing symbolic
execution formula follows the same initial setters and counts each
subsequent command on its feasible paths.

A path crosses the word once to write it and at most five times a suffix
round, so the lookup runs $O(kw+n^2)$ commands. With $w\le2^{(n-1)/2}$
once $n\ge9$, that is $\sqrt T$ up to a factor of $n$. The tree stays
within $9n^2+100n+20$.
