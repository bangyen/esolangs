# Subleq and S*bleq worst-case source size

Both maxima are attained on full-support tables. With $T=2^n$ rows,
Subleq prices one cell per bit through nine inputs and S*bleq through ten,
and the packed decoder from the next arity. A lookup of row pairs races
both, and the maximum is the smaller price: the pairs set it at five
through ten inputs for Subleq (1,356 against 1,788 at ten) and six through
eleven for S*bleq (2,447 against 3,349 at eleven).

## Row pairs

A cell holds two rows as one digit, 0 to 3. The last essential input
leaves the load address and picks a threshold or an interval test on the
loaded value. The image depends only on the essential layout, so
`pair_chars`, its full-support length, is exact on every full-support
table: $T$ payload characters plus a reader of $O(n)$ operands. It is
below the bit price from five inputs (Subleq) or six (S*bleq) and above
the packed price from eleven or twelve, by direct pricing through 22 and
by its payload against the $0.315T$ packed bound below thereafter.

## One cell per bit

The lookup stores the complement of each output and subtracts the selected
cell from ASCII 49. Every literal and its separator cost two characters.
A direct reader adds the positional weight to the load address on a one.
An indirect reader starts the pointer at the last row and subtracts the
weight on a zero. Both consume every physical input once. Dropping a weight
removes its cells and shortens the reader; all remaining addresses and
weights can only shrink. Thus `bit_chars`, the sum of the full reader's
operand widths, separators and $2T$ payload characters, bounds the race.

For each small physical arity $n$ and support $m$, the longest bit lookup
places all ignored inputs first, maximizing the branch targets in the
weighted reads. The all-zero payload in the $m$-input packed layout gives
a lower bound on every competing packed size, even before charging its
ignored reads. The integer comparison in `test_projected_bit_lookup_dominates_small_packed_headers`
covers every such pair. The public generators attain the bit price on
$F(j)=\operatorname{popcount}(j^2)\bmod 2$ through four inputs (Subleq)
or five (S*bleq), and the pair price on the same table above that. The
tests run every row. For larger full-support tables, the bit lookup exceeds
the packed ceiling by direct pricing through 255 inputs and by its payload
alone thereafter, using the $0.315T$ bound below.

A bit lookup with $m$ retained inputs takes at most $n+2m+4$ direct or
$n+m+3$ indirect instructions. All ones or all zeros respectively attain
these counts. In direct memory the final byte read grows the temporary by
five bits. All preceding ones maximize the patched address at that instant;
it can gain at most one more bit after the temporary shrinks. In indirect
memory the comparisons and the pointer only shrink, so the initial image
is the peak. For a small shared tree the longer of the two successor paths
at each test counts its worst row exactly: no path tests an input twice.
The direct tree has at most $3n$ read instructions, $n$ tests, $n-1$
relays, one entry and two leaf instructions. Parity attains all of them
at seven through nine inputs.

## Packed price

A chunk holds $P=2^k$ rows: the least power of two at least $n$, doubled up to
twice where the chunks saved outweigh the longer power table
(`_chunk_shift`). Every check below prices the width the decoder uses, and the
choice only lowers the price of the least width.

If $H$ counts the header and, for S*bleq, its terminal triple, the price is

$$
H+(T/P)\,(2+d(2^P-1)),
$$

where $d$ counts decimal digits. Each negative literal adds a sign and
a space. $P$ divides $T$, so there is no partial tail: $r=0$ below. `packed_chars` assembles the header alone, including the indirect
halt address past the payload. This counts each operand at its own width
when a power of ten falls inside the header.

Projecting away an input deletes instructions from its read block. The
remaining code, data, patch and terminal addresses can only decrease,
as can the two cells holding the chunk width. The payload ceiling grows
with the essential count $m$: there are at least as many full chunks at
$m+1$ as there were chunks including the tail at $m$. This holds directly
for $m=1,2,3$, and $2^{m+1}/(m+1)-2^m/m\ge1$ thereafter. A constant's
read-and-print image is shorter than the full header. The public race
thus gives the upper bound.

## Forcing the trees to lose

Let $f=P-\lfloor\log_2(2^P-10^{\lfloor\log_{10}2^P\rfloor})\rfloor$.
Fixing the last $f$ rows of each little-endian chunk to one gives its
widest spelling. Set the partial tail entirely to one.

Divide the table into $K=T/b$ aligned blocks of dyadic width $b$.
Write $q=b/4$, $h=\lceil\log_2(K)/4\rceil$. Choose the smallest $b$
with $q-f\ge h+3$ and $b-r>f$. We also require $q\le P-f$ and $K\ge128$.
The middle $30$ of the $32$ aligned groups of $K/32$ blocks use a
different region bit from the two outside groups.

Each quarter starts with $f$ zero bits. Its next three bits encode the
region and the quarter number. The next $h$ bits encode that quarter's
slice of the block index; pad with zeros. XOR the quarter with an
$f$-periodic mask. A quarter can meet only one forced run, so each forced
position sets a different mask bit. Take unused mask bits zero. The first
$f$ encoded bits recover the mask, hence the tags and the whole block
index. Replace the final block by ones with a single zero before the tail
and outside the forced positions; $b-r>f$ guarantees a free position.

The special block makes every low input essential. The distinct blocks
make every high input essential. In each regular block the two halves
differ and their quarters differ, so the tree emits a test at each of
these roots. A nonzero tag forces at least one encoded zero in its quarter
(an all-ones quarter decodes to zeros). Each regular block has at least
three zeros, and each middle half has at least two. Thus neither the
special block nor its descendants can introduce a middle half early.
The outside regular halves have the other region tag.

In either traversal order an outside group is visited first. Every block
above or at width $b$ is distinct at its depth and splits. The first group
places $K/32$ block roots and its internal branches reference $K/32-1$
distinct children. Direct targets assigned inside the middle therefore
have address at least $K/32-2$. In S*bleq target slots follow first
reference in instruction order; compaction retains every referenced slot
in order. Internal branch targets of a middle group are unique, and its
half-block targets have no references in the outside group. The same
address floor applies to them and their fallthrough relays.

For $M=30K/32$ middle blocks, the group interiors supply $M-30$ branch
targets and the blocks supply another $M$. A previously placed fallthrough
half adds one relay. At most $n2^{2h}$ different fallthrough halves are
possible: for a fixed orientation and region their two index slices and
the block start modulo $P$ determine them, and a dyadic block has at most
$\max(1,P/b)\le n$ starts. Counting one target, its two
other operands and the separators per instruction gives the tree floor

$$
(3M-30-n2^{2h})\bigl(5+d(K/32-2)\bigr)-1.
$$

## Checking the arity ranges

- At $n=11$ Subleq's registered witness attains the packed price, and at
  $n=12$ both generators' do. Below that the witnesses ship row pairs.
  For $13\le n\le24$, S*bleq's existing modular sequence supplies widest
  chunks and has full support. The finite check counts distinct split
  residuals at aligned widths 16, 32, 64, 128 and 256. Each emits a test.
  For each orientation, explicit children with unequal halves survive as
  distinct targets at their own depth. With $D$ tests and at least $C$
  distinct targets, both trees cost at least
  $6D-1+\sum_{j\ge1}\max(0,C-10^j)$. The check compares this floor to
  both packed prices at each arity.
- For $25\le n<256$ the numbered-block inequalities and tree floor
  hold by integer arithmetic. They also hold at $n=16$, where the
  complete construction runs on both machines.
- For $n\ge256$, $f\le n/32$ as shown below. The smallest dyadic
  width at least $6n/5$ already has room for the tags, slices and
  terminal zero, so the chosen $b<2.4n$. Hence $q<n-f\le P-f$.
  Since $K>2^n/(2.4n)$, $n2^{2h}+30\le K/64$ and
  $d(K/32-2)\ge0.28n$ (use $K/32-2\ge K/64$). The tree floor exceeds
  $0.32T$. The packed price is below $0.315T$: there are
  $T/P$ chunks of at most $0.302P+3$ characters each, and $P\ge n$. The header has
  fewer than $50n+210$ cells, all addresses below $50n+210$ except
  the one indirect terminal pointer. Even charging $n+1$ characters
  per header cell fits the stated bound throughout this range.

$f$ depends on $n$ through $P$ alone, and $n\le P<8n$. For $256\le n<4096$,
$P$ is a power of two from 256 to 16,384 and the test checks $f\le5$ at
each. For $n\ge4096$ and $P<q/2$, let
$a/q=199573345342948375/662968302885398144$.
This reduced fraction satisfies $|\log_{10}2-a/q|<1/q^2$
(the first 45 decimal places suffice). Since $P<q/2$,
$\delta=P\log_{10}2-\lfloor P\log_{10}2\rfloor>1/(2q)$.
Concavity gives $1-10^{-\delta}\ge\delta/2$ and
$f\le\lceil\log_2(4q)\rceil\le62<n/32$.

For $P\ge q/2$, so $n>4\cdot10^{16}$, apply the real-field bound for two
logarithms to
$\Lambda=10^{\lfloor P\log_{10}2\rfloor}2^{-P}-1\ne0$.
Over the rationals the heights are $\ln10$ and $\ln2$ and the largest
exponent is $P$. The coefficient $1.4\cdot30^5\cdot2^{4.5}\ln10\ln2$
is below $10^{10}$. Thus $f\le1+10^{10}(1+\ln 8n)/\ln2\le n/32$,
using monotonicity of $(1+\ln 8n)/n$.
[Bugeaud, Mignotte and Siksek, Theorem 9.4, p. 989](https://annals.math.princeton.edu/wp-content/uploads/annals-v163-n3-p05.pdf#page=21)
