# BrainIf residual DAG size at eighteen through twenty-five inputs

The default generator also considers the [suffix-word layout](brainif-banks.md) from eight inputs.

The upper layers have at most $2P-1$ nodes down through sixteen-row
blocks, where $P=16384$. The eight-, four- and two-row layers add at
most 256, 16 and 4. Let $d$ be the deficit from this total of 33,043.
Use the five-digit accounting in the language manifest, restoring a
second elided goto when both children coincide. This only lengthens
the source and delays targets. Charge one extra character per
six-digit goto and deduct missing digits on earlier targets.

Constants and OR are shorter. Dropping a read leaves at most 16,659
nodes. Each costs at most 28 fixed characters and two 18-character
gotos. With $s$ skipped reads the widest copied layer has at most
$\max(256,2^{14-s})$ nodes. The extra reads cost at most
$28\cdot8192$ characters, so even adding 816 fixed characters
leaves this case below the witness.

## Which targets can cost six digits?

Let $k$ eight-row nodes follow a sixteen-row parent in source, and
let $b$ of those start below line 100,000. Each of the other
eight-row nodes heads a chain after the high heads (those at sixteen
rows or above). Each hidden chain occupies at least four lines.
A high chain also occupies at least four lines, plus at least three
for a six-digit eight-row attachment. When a chain crosses the cut
inside an attachment, only charge its part starting at the attachment.
The number of high gotos in the suffix is bounded by its remaining
length divided by four, rounded up, plus $d$. The latter pays for
all edges beyond the first incoming edge to each high node. If the
suffix contains no high head, only those excess edges can contribute.

For a sixteen-row node with zero-based first-occurrence rank $j$, count
how much code could precede its selected eight-row child. There are at
most $P-1$ higher parents. They elide at least half of their distinct
children's incoming edges, as each newly selected child hides at most
one other child. At most $P/2$ sixteen-row nodes follow such parents.
Among the first $j+1$ sixteen-row nodes, at most half, rounded up, can
start separate chains. Each unselected child first appeared to the
right of a distinct selected sibling. These counts bound the prefix
even when the activation lies inside a higher chain.

Stop at the first physical six-digit eight-row attachment preceding or
equal to this activation. Only the $b$ shorter attachments can have
added three lines each before the cut. Charge lower attachments in
the same way, plus the zero output if present. This gives the
verifier's first possible six-digit rank. For complete high layers
the chain order is fixed: binary search their exact starts and ends.
The cut lies among sixteen-row heads, in increasing odd-slot order.

Before that first possible rank only the $b$ selected narrow names
can occur in nonactivating pairs. There are at most $b^2$ such pairs
and $b$ activations. Thereafter at most $(k-b)^2$ nonactivating pairs
can have two six-digit names. Each activation contributes at most one
goto. Apply the same pair count at line 10,000 to the earlier prefix
to price missing fifth digits.

## Lower attachments and deficits

Let $f,t,z$ count the four-row, two-row and zero-output attachments
below 100,000. Before the cut these delay subsequent heads by at most
$3(f+t)+50z$ lines. With complete layers those narrow labels lose
$31f+7t+3z$ sixth digits. At most two four-row references are lost per
absent octet. The first four- and two-row names lie on the root chain
at two-digit addresses. If the zero output is early and either $f$ or
$t$ is one, it too is on the root chain: a different early output
predecessor would require a second early four- and two-row attachment.
At deficits through two the normalized high section alone extends
past line 100,000.

Enumerate the attachment counts for deficits zero through two.
Frontload all eligible early attachments when pricing high-head
losses. For positive deficits use the complete skeleton as the
upper bound on the first high-head starts, as in the five-digit
proof. For larger deficits the verifier uses half-matching, the
suffix length and the first possible rank. At deficits three and
four it additionally charges each early four-row label. Once the
all-six-digit price suffices, no address calculation is needed.

The upper bound is 1,786,226. Equality uses 182 eight-row attachments,
95 below line 100,000, with the zero output on the root chain. The
first six-digit activation can occur at slot 8,871. The witness keeps
the other lower owners in hidden octets and chooses distinct available
pairs in descending order of combined address width. Its emitted source
reproduces all 262,144 rows. Replay the upper bound with
`uv run python scripts/brainif/eighteen_bound.py`.

## Nineteen inputs

With $P=32768$, the first 181 nonroot six-digit slots appear early
enough in table order to use only six-digit names for all nonactivating
pairs. The root selects the only short octet. Keep the zero output
late and split the same 54 octet pairs as at eighteen inputs.
The source is 3,611,174 characters.

There are at least $R=\max(0,P-d-k)$ distinct nonactivating pairs.
At most $(k-b)^2$ use two six-digit names and at most $k^2-b^2$ use
any six-digit name. Charge both shortfalls against the all-six-digit
price. For each high head, frontload the $b$ attachments and price
the four decimal cuts independently. The missing high heads are all
accounted for by truncating the complete start sequence to its first
$P-d$ entries, which still includes the last cut whenever the raw
price exceeds the witness. Charge the root four- and two-row names
at two digits. At positive deficit they save at least
$\max(0,152-8d)$ characters. At zero deficit also price $f,t,z$ as
above. The maximum requires $k=182$, $b=f=t=1$, and $z=0$.

Skipping a read leaves at most 33,043 nodes and adds at most
$28\cdot16384$ read characters, below the witness even with two
six-digit gotos per node. Replay the complete-layer and deficit
calculations with `uv run python scripts/brainif/nineteen_bound.py`.

## Twenty and twenty-one inputs

At twenty inputs the 65,536 sixteen-row slots can contain every ordered
octet pair. At twenty-one there are 65,536 thirty-two-row slots above
the same complete layer of sixteen-row blocks. In either case a missing
octet selection rules out all 256 pairs with that left child. Thus at
least $256-\lfloor d/256\rfloor$ octets attach. Each octet has 512
incoming edges in the complete layer and 511 gotos after restoring any
second elision. The root octet is at a two-digit address. If $b$ octets
are below 100,000, they lose at least $511(b+3)-8d$ digits: each absent
pair can remove at most two references and each reference was charged
at most four missing digits. For four-row and smaller targets use the
same losses as at nineteen inputs.

At twenty-one inputs at least half the surviving sixteen-row names
attach, rounded up. Allow every high head a sixteen-row attachment when
bounding its start. Frontload the short octets too and charge the four
decimal cuts. With $P=65536$ the high starts are the same at both arities:
the bottom high parent has sixteen rows at twenty inputs and thirty-two
at twenty-one. All targets still fit six digits. A dropped input at
twenty-one leaves at most 131,347 nodes and adds at most $28\cdot65536$
read characters. At twenty the corresponding limits are 65,811 nodes
and $28\cdot32768$ characters. Both bounds fit even charging the two
gotos of every node at six digits. Replay the integer upper bounds with
`uv run python scripts/brainif/full_octet_bound.py`.

At twenty inputs, activate the root and the first 255 six-digit slots
in table order. Each activation uses the next octet as its right child,
cyclically. Fill the remaining slots with ordered pairs of already
selected octets, reserving the activation pairs. All 65,536 pairs occur
once; the emitted source has 7,214,066 characters.

At twenty-one inputs, activate the first 512 logical slots, then take
the earliest physical high heads until 32,768 are active. Each selects
a fresh sixteen-row name on the left and hides another on the right.
After the root, introduce the remaining octet owners in those hidden
right names. Fill nonactivating slots with distinct pairs of six-digit
names from the first 512 slots. The source has 10,819,672 characters.

## Twenty-two inputs

There are $P=131072$ thirty-two-row slots. At full size all 65,536
sixteen-row names occur. Let $k$ of them attach to high parents, $v$
at seven-digit addresses. Define $b,f,t,z$ as the numbers of attached
eight-row, four-row, two-row and zero-output names below line 1,000,000.
Use the same six-digit price and matching bounds as at twenty-one
inputs. Every target fits seven digits. When a read is dropped, there
are at most 196,883 nodes. The copied reads cost at most
$28\cdot131072$ characters, since with $s$ dropped the copied layer
has width at most $\max(256,2^{18-s})$. Even charging two seven-digit
gotos per node keeps this route below the witness.

For the extra digit, stop at the first physical seven-digit sixteen-row
attachment. The earlier attachments add at most
$3(k-v+b+f+t)+50z$ lines to the high skeleton. As at eighteen inputs,
this bounds both the number of seven-digit high heads and the earliest
logical rank $j$ of a seven-digit activation. For incomplete layers
use the prefix bound on the number of high parents and unselected
children and cap $j$ at the number of guaranteed distinct parents.
From the high-head suffix allowance deduct the hidden sixteen-row
chains (at least four lines each), seven-digit attachments (three
net lines each), and the late zero output when guaranteed. At most
$d$ high edges are additional references to an existing target.

At most $P-j-v$ nonactivating pairs can reference a seven-digit name,
and at most $v^2$ distinct pairs can reference two. Among the lower
targets the missing seventh digits cost at least
$511b+31f+7t+3z-2d$: each absent pair removes at most two references
to its children. The first octet, four-row and two-row labels also
lack four digits against the six-digit price. Price the earlier
high-head cuts by moving eligible attachments to the front.

For a complete layout, let $u$ count the sub-seven-digit attachments
whose logical ranks are at least $j$. They occupy $u$ suffix slots.
Before any physical high head, at most $u$ preceding heads with such
ranks can carry a sub-seven-digit attachment. Apply this count when
pricing the earlier decimal cuts. At equality $k=32768$, $v=88$,
$b=f=t=z=1$ and $j=123273$. With $u=0$ the earlier cuts lose 22
more digits than unrestricted frontloading would predict.

The verifier covers integer intervals of deficits and attachment counts.
It uses the more generous endpoint for each allowance and bisects any
interval still above the witness. Replay with
`uv run python -m scripts.brainif.twentytwo_bound`. The witness
reserves the first 88 eligible seven-digit owners in table order and
uses distinct seven-digit pairs in the suffix. Its 18,212,248 characters
attain the upper bound.

## Twenty-three through twenty-five inputs

With $P=2^{n-5}$ thirty-two-row slots, all nonactivating pairs can use
seven-digit names. There are at least $R=\max(0,P-d-k)$ such pairs.
At most $v^2$ use two seven-digit names and at most $k^2-(k-v)^2$
use any. Deduct both shortfalls from the all-seven-digit price.
When pricing high-head starts, frontload the $k-v$ shorter sixteen-row
attachments and the lower attachments that precede the cut. The
remaining lower-target deductions and the deficit interval screen
are those for twenty-two inputs. Every target fits seven digits.
With a skipped read there are at most $P+65536+275$ nodes, and at
most $28P$ additional read characters. With $s$ reads dropped, layers
of sixteen or more rows have at most $2^{n-s-4}$ slots and the smaller
layers have at most 256 nodes, so multiplying the widest layer by $s$
gives at most $P$. These allowances fit at each arity.

All three maxima occur at zero deficit with 32,768 sixteen-row
attachments. Reserve $\lceil\sqrt{P-32768}\rceil$ seven-digit
owners and put the zero output late. Attach every early high head
through the five-digit cut, then fill the remaining shorter owner
positions in table order. Reserve the first eligible seven-digit
slots and add each owner's diagonal and both orders with prior wide
owners to the repeat supply. The sources measure 33,259,431,
62,900,544 and 122,155,551 characters. Executing the native interpreter
and reusing equal input continuations reproduces all three tables.
Replay the upper bounds with `uv run python -m scripts.brainif.wide_pair_bound`.

## Best-case bounds

Constant one attains all three minima on every row: $28n+11$ characters,
$2n+1$ executed lines and $6+\operatorname{bitlength}(2n+1)+
\operatorname{bitlength}(n)$ written bits.

Its first read is `if 0 input`. Each of the next $n-1$ reads has two
lines: increment a 48, then read on 49. The final two lines increment
a 48 and output on 49. Every line is visited regardless of its guard.
Counting newlines gives the stated length. Constant zero keeps the same
reader and adds the longer climb before printing.

In the residual DAG, follow any root-to-output path. The read blocks
are distinct along the path. They supply the same first read and later
two-line reads. For OR with trailing ignored inputs, the first trailing
read uses a fresh cell; moving right and reading on zero still takes at
least two visited lines, and the two stored move guards and the read
exceed the usual pair in characters. Every nonconstant path encounters
at least one conditional jump at a split and executes an output. Thus it
visits at least $2n+1$ lines. For source length, the two distinct output
lines and a split jump together exceed the constant's final two lines.

In the bank layout the selector, prefix and suffix likewise consume all
$n$ inputs at distinct stages. Only the first suffix read replaces the
usual pair with a list of rank-guarded reads. The list has at least two
entries and execution visits every guard. The entry jump and final
output supply the two other commands. The fixed output climb alone
covers the source cost of both the displaced read pair and the constant
output tail.

Every layout therefore contains at least $2n+1$ lines. At halt the
instruction cursor reaches the end, the input cursor reaches $n$, and
reading even one ASCII digit writes a six-bit tape cell. Constant one
uses that single cell throughout, never moves the pointer, and reaches
exactly the stated cursor widths.
