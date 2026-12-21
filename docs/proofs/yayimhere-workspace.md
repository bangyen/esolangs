# Yayimhere-like esolang II tree workspace

These maxima concern the original tree. For the set-count list and shared output see the [resource proof](yayimhere-profile.md).

At three inputs the tree maximum is 272669 bits, attained by 01000110 on
row 000. Enumerate the 256 eight-bit tables, generate each program and
run all eight rows to halt, sampling WrittenState initially and after
every step. All 2048 outputs agree with the selected table entries.

At four inputs the maximum is 289391 bits, attained by 1001011000010110
on row 0111. For every table and row, record the sequence of emitted
selectors on the selected path, the bits each consumes, and the output
leaf. Within each such group record the vector of unentered sibling
lengths in path order (one per ordinary or crossed selector). Retain
one representative of each componentwise maximal vector.

The 1048576 pairs give 768 groups and 832 representatives. Run each
representative to halt with WrittenState. Check the output and that the
head never enters any unselected sibling's source interval. Each source
character is one reverse-allocated node. Shortening a sibling can only
lower addresses outside it and at its root, and all runtime addresses
move down by the total removed length. The correspondence on these
addresses is injective. Starting from the wrapper, each reduction thus
reads the same opcode, preserves address equality, and writes the same
node kinds and payloads with componentwise no larger references. The
same registers change and the same input is consumed. Each component's
peak bits can only decrease. This covers every discarded vector.

For even `n≥80` let `k=n/2−1`, `b=n+8`, and
`I=(n+1)bl(n)−2^bl(n)+2`. The maximum is
`(14287+389n)b+79299+3869n/2+I` bits.

Use the maximum-size right subtree of height n−1. On the left take the
complement of the maximum-execution path construction: k crossed pairs
with constant siblings down to a plain 10 selector. Input zero followed
by ones takes the left branch, all k 11 routes and leaf zero. Reverse
parsing puts the right subtree's root above `128·2^n`; its interior is
never read. All addresses copied from the left subtree, its enclosing
selector or the runtime graph have width b, except four references to the
wrapper's final i at zero. The left witness has length at most
`600(n+1)^2`: each crossed pair adds 497 characters and a skipped
constant of length at most `331+34n`. The wrapper, right sibling and
runtime allocations still leave the last address below `256·2^n`.
The root passes fresh stream and junk nodes to the child. A crossed
fragment reaches 13 argument references; head and tail each reach b
bits. The fragment costs and input-index sum therefore attain the formula.

Put `R=14813+136n+506k` and `D=81686+796n+2277k+I`. The witness costs
`(R−20)b+D−110`. The global source maximum and runtime allocations fit
b+1 bits. With fewer than k crossings even a full-width price of
`(R−506)(b+1)+D−2277` falls short by `97n−7746` bits.

At maximum crossings the path has exactly two single-input selectors,
at least one of them after its last crossing. Unrestricted unwrapped
size at height h satisfies `S(h)≤340·2^h+100` by the size ledger.
At maximum crossings, use `114·2^h+1000(h+1)` at odd heights and
`230·2^h+1000(h+1)` at even heights. Induct from the leaf and one-bit
cases. An odd height above one must cross, adding 497 and an unrestricted
sibling of height h−2. At even height an ordinary root can instead add
69 and an unrestricted sibling of height h−1 to an odd maximum-crossing
child. These bounds include skips. Thus all graph references fit b bits.
For each threshold below the additive source and graph terms are less
than `5000(n+1)`, below `2^n` for n≥80.

An ordinary zero route has the witness discount. A skip saves at least
`78b+432`. An ordinary one route enters a right child at low addresses:
its odd maximum-crossing source coefficient is at most 114/2, so its
addresses fit b−1 bits. Its leaf copies at least 7035 source references,
and every crossed fragment at least 409. These savings exceed the
`16b+114` needed beyond the four wrapper references. If the graph width
itself is only b−1, saving R bits suffices.

A crossed root also stores the four wrapper references on every route.
If the next node crosses again, the entire source coefficient is at most
`340/4+(340+230)/16<128`, so b−1 bits suffice. Otherwise the selected
child starts with a single-input selector. A skip or ordinary zero gives
at least the witness discount. On an ordinary one, the selected right
subtree's addresses are below the possible root sibling of height n−2
plus an odd maximum-crossing child of height n−3. Their coefficient is
at most `340/4+114/8<128`. The leaf and the remaining k−1 crossed
fragments thus save at least `7035+409(k−1)>16b+114`. This exhausts
the paths.

For odd n≥7 put k=(n−3)/2, b=n+9 and use R,D above with this k.
The maximum is (R−36)b+D−248. Take two ordinary zero routes, then k
crossed 11 routes and a final ordinary one reaching leaf zero. Start
with table 10. At each crossed extension use A B B A, with B the
maximum-size sibling (01 at height one). For the two ordinary extensions
use A B. The maximum-size sibling has two maximum-size halves at these
heights. The selected child's halves cannot be their reversal: the
crossed construction has smaller size than a maximum-size tree, as
does its first ordinary extension. The height-three crossed table
10010110 differs from the maximum-size sibling 00010110.

The first two right siblings occupy (2708/8)(1/2+1/4)·2^n−138
characters. Their right roots and adjacent selector suffixes fit b−1
bits and exceed the b−2 threshold. The first crossed sibling adds
(2708/8)·2^(n−4)−69, putting its root and the remaining path above
the b-bit threshold. The two ordinary zero routes save 32b+228;
four wrapper references save 4b−4. Each ordinary zero route also
copies twelve addresses at the right sibling and adjacent suffix,
saving twelve further bits (multiplicities 3,3,3,2,1).
All other copied addresses have width b. The crossed fragment attains
the argument peak as in the even construction.

Fewer than k crossings cost at most (R−506)b+D−2277. With k+1
crossings the odd-height source coefficient 114 bounds the graph width
by b−2, giving (R+506)(b−2)+D+2277. Their deficits are 470b+2029 and
236n+21717 respectively. For n≥17 the additive allowance 5000(n+1)
is below 2^n. At k crossings a graph of width at most b−1 costs
at most R(b−1)+D, also below the witness. A crossed root has source
coefficient at most 2·340/4. An ordinary root followed by a crossing
has coefficient at most 340/2+2·340/8=255. Both fit b−1 bits, including
allocation overhead as above. A skip anywhere saves at least 78b+432.

Only two leading ordinary selectors remain. If either selects one, the
remaining crossed path lies in a right subtree. Its highest address
has coefficient at most 340/2 at the root, or 340/2+114/4 at the
second selector. Saving one bit on each of at least 7035+409k source
references exceeds 36b+248. If both select zero, the two right siblings
and adjacent suffixes lie below the b-bit threshold even at maximum
size. Their 24 copied references and the ordinary-zero and wrapper
discounts give the claimed ceiling.

For n=7,9,11,13,15 evaluate the same size recurrence directly
(`_source_limits` in the workspace oracle). All graphs fit b bits. At k+1
crossings the source and allocations fit b−1 bits at n=7,9 and b−2 at
n=11,13,15, and those ceilings fall below the witness by 6086, 5780,
24313, 24785, 25257 bits respectively. A crossed root
fits b−1 bits. For an ordinary root followed by a crossing the source
lengths are at most 32093, 124593, 493309, 1966889, 7859925. All source
addresses then fit b−1 bits, saving at least 7035 leaf bits. For an
ordinary one at either of the first two selectors, the selected path
ends below S(n−1)+S_k(n−2)+140, also below 2^(b−1); S_k is the size
ceiling at k crossings. Two leading zero routes have both right roots
and their adjacent suffixes below S(n−1)+S(n−2)+140 < 2^(b−1).

For even n≥10 the maximum is the larger of the even formula above and
(R−36)b+D−248 with k=n/2−2 and b=n+9. Partition by crossing count.
At k+1 the even maximum-crossing proof above applies: it only needs
5000(n+1)<2^n. At k or fewer use the odd proof with the new k.
There are now four single-input selectors on a k-crossing path. After
two ordinary roots the selected child has even height and one extra
single before the final read, so use coefficient 230 in place of 114.
The ordinary-one address bound 340/2+230/4 remains below 256.
All other estimates at k or fewer are independent of parity.

For attainment, insert an ordinary one above the first crossed selector
of the odd construction: its left sibling is a maximum-size tree, its
right child is the crossed construction. The first two zero routes
still save exactly 24 short address bits. In reverse parsing their right
siblings put the third selector's right subtree above
(2708/8)(1/2+1/4)·2^n−138. Its first crossed sibling adds
(2708/8)·2^(n−5)−69, placing its root, the selected path and the third
selector's copied addresses above 256·2^n. The extra one route thus
has the full-width cost.

At n=10,12,14,16 the k+1 sources fit n+8 = b−1 bits, and those ceilings
already fall below the two-zero witness by 5374, 5068, 4762, 4456 bits. For k crossings the
crossed root fits b−1 bits. Ordinary-then-crossed source sizes are at
most 254577, 1013245, 4046633, 16178901 respectively, all below the
b-bit threshold. The same finite sibling bounds as for odd n finish
the ordinary cases.

At five and six inputs extend the retained representatives at height
n−1 by skip or ordinary selectors (both input bits), or at height n−2
by a crossed selector (all four input pairs). Use the same enumeration
as at four inputs for the height-three base. Each unentered sibling can
now have maximum size: the three distinct maximum-size cyclic trees in
resource_witnesses have the required height (at least three). An
ordinary node excludes only the selected table and its swapped halves.
A crossed node excludes only the selected table, since the maximum-size
sibling is nonconstant. The chosen selector therefore emits as specified.
This extends the componentwise dominance proof to every table at the
next height, with 4032 and 19456 representatives respectively.

Use lower bounds 312548 and 330321. First apply _workspace_bound to
each representative's source length, retaining 2752 and 11904.
For p ordinary, s skipped and c crossed selectors, let B be the bit
length of the wrapped source length plus 7709+70p+31s+393c−1. Price
15+14798+136p+58s+778c references at B bits, plus
195+81491+795p+363s+3867c+n bits and the input indices (at most
16 and 15 bits respectively). At least 7035 references are in the
selected leaf; cap their width at the bit length of its last address
plus one. Running the remaining 80 and 256 representatives gives the
stated maxima. The five-input witness joins the four-input witness's
first eight rows to a maximum-size right sibling at height three,
then appends a maximum-size sibling at height four, taking row 00111.
At six inputs use a zero route into two crossed 11 routes and a final
ordinary one; choose the maximum-size unselected sibling at each level.

At eight inputs the two-zero witness costs 379291 bits. The k=2 argument
for even arities applies: the crossed-root and ordinary-then-crossed
unwrapped size ceilings are 42923 and 64587, and the two ordinary right
siblings with suffix allowance have size at most 64994, below 65536.
Only the k+1=3 crossing case needs a sharper price. Its unwrapped source
is at most 59599. At leaf entry there are at most 60924 nodes, counting
the wrapper, four initial nodes, two ordinary selectors and three crossed
pairs. Price every reference at 16 bits initially. Run each opaque leaf
as in the fragment test, relocating its first fresh node to 60924.
Only 2365 graph references for zero and 2328 for one then need a 17th
bit. Earlier allocations can only lower these counts. Allow 15 further
bits for the head, tail and arguments. The 16-bit ceiling
(14813+136·8+506·3)16+81686+796·8+2277·3+22, plus 2365+15,
is 375991 bits, below the witness.
