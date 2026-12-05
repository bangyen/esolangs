# Smallfuck source size

At one through five inputs the maximum is 16, 83, 136, 239 and 429
characters. These arities retain the banded tree and affine chain. The
five-input bound pairs the 65 maximal price vectors on each four-input
half, as in revision `272e6fdf5`. From six inputs, put $T=2^n$ and
choose the largest $k$ with $2^k+k\le n$. Write $w=2^k$, $h=n-k$ and
$B=T/w$. The exact maximum is

$$5T/2+15B+n^2+28n+2k^2-15k+(k+7)w-48.$$

It gives 570 characters at six inputs and 6,746 at ten.
[Integer formula](../../src/esolangs/languages/smallfuck/proof_formulas.py)

## Upper bound

The $4n$ setters put input $i$ at cell $3i$. Compact the first $h$
inputs to cells $2i$ in increasing order. For each $1\le i<h$, the
once-only loop transfers a set bit through distance $i$ and returns.
Including travel from cell $3n$ and back to zero, the reader costs
$3n+h^2+9h-16$. The gap from cell $2h$ to $3h-1$ holds the word.

A full prefix fork has 18 characters. Both arms begin and end two cells
beyond the parent. An equal pair needs one child and four moves, so pricing
the whole tree of $B-1$ forks bounds either polarity. At each leaf, mark
the ones or mark the zeros. Together the two versions write $w$ marks.
A tour to the last mark at index $i$ and back costs $2i$. The sum of the
two last indices is at most $2w-3$ (an empty tour costs zero). Opposite
last bits attain this price.

Fold the word on successive suffix bits, starting with the lowest bit.
At distance $d=2^j$, a set bit copies the upper flag onto its lower
partner in each of $c=w/(2d)$ pairs. A zero bit keeps the lower flags.
The next round doubles the stride. In the end only the flag at $2h$
matters. Clear cell 2, which may contain an untested prefix bit, and
transfer the answer there. The inverse version first flips the cleared
cell and costs one extra character.

From selector $u=3(n-1-j)$ and back, the round costs
$2(u-2h)+w+7c+3$. This includes the round trip to the flags, four
stride moves per pair less the final move to the next pair, and the
loops and flips. Reaching and moving between selectors costs
$3n+3k-6$. From the last selector, clearing cell 2 and transferring the
answer costs $9h-1$. Add these prices to the reader, setters, forks and
$B(2w-3+w/2)$ for the mean leaf price. The shorter polarity costs at most
the floor of the mean, giving the displayed integer. Every table races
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
The finite witnesses through nineteen inputs attain the price in the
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
before counting the nibble bodies, setup or decoder. Since $w\ge16$,
the lookup's exponential terms are at most $55T/16$. The remaining
terms are below $4n^2+35n<T/64-23$ from twenty inputs. Hence the
lookup wins and attains the maximum at every larger arity.
[Tree emitter](../../src/esolangs/languages/smallfuck/_tree.py)

## Native resources

A projected reader also clears discarded inputs, leaving the same blank
word region. The head stays within the initial walk to $3n$, and the
tape still has one bit per source character. The existing symbolic
execution formula follows the same initial setters and counts each
subsequent command on its feasible paths.

For the quadratic command cap, moving or clearing the inputs costs at
most $3n^2+13n$ after the setters. The trips inside transfer loops are
bounded by $2\sum_{i<n}3i$ and travel between their source cells by
$9n$. Prefix tests and leaf writes use at most $14n+3w$. The suffix
rounds cost at most $6nk+kw+7w+3k$, apart from at most $15n+6k+4$
for reaching selectors and copying the answer. With $k\le n/2$ and
$w\le n$, the result fits the tree's $9n^2+100n+20$ command cap.

## Best-case bounds

Constant zero on the all-zero row attains $4n$ characters, $4n$
commands before the post-halt dump, and
$\operatorname{bitlength}(4n)+\operatorname{bitlength}(3n)+1$ written bits.

Every default template includes one four-character setter per input.
Each setter executes either a no-op or a flip, then three right moves.
All setters execute consecutively starting at cell zero; the optional
constant-one prefix returns there before the first setter. The tape has
one cell per source character, so the walk to cell $3n$ fits even at
the minimum length. The instruction cursor reaches at least $4n$, the
pointer reaches $3n$, and the dump writes one flag.

For the zero table the tree emits the setters alone: its zero leaf
needs no flip or test. On the all-zero row every setter is `x>>>`.
The tape stays zero, cell 2 prints zero, and the two cursors attain
their floors exactly. Printing takes one further machine step.
