# BrainIf source size at eighteen and nineteen inputs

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
