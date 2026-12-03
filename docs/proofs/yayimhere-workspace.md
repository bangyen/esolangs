# Yayimhere-like esolang II workspace

For even `n≥100` let `k=n/2−1`, `b=n+8`, and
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
than `5000(n+1)`, below `2^n` for n≥100.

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
