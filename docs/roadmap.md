# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Nine ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Line (from n=6), Pilas, Retrograde, StackFlow (from n=9) and Unlambda (from n=6).
Prove each exact or show the bound is attained; a proof never gates a generator.

## Counting-gap size work (wave 2)

Next tier of worst random-table size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), after the first seven:
B-tapemark 32.7, Collatz Multiverse 29.2, StackFlow 28.5 (cut from 39.8 via
packed-column chunks) (n=16; Quassaunt cut from 25.0 to 2.5 via base-16 packed
chunks); Back 39.3, LaserFuck 33.3, Piet 29.0, Lorry 26.6,
!dragon!eater!67!loves!eating!children! 26.0 (n=12).

## Execution-locality gap

Clockwise, Tubes and Back ship `linear`-step generators against proved
`sqrt T` locality floors ([execution locality](proofs/index.md#execution-locality));
Cyclic tag sits at `T**(2/3)` against `sqrt T`. The jump/random-access
audit is closed: Subleq, S*bleq, Whitespace and FALSE moved to `poly n`
steps, while the remaining eight (1 + i, 3x, 6-5, Shakespeare, kxgxyo,
Pilas, Markont, Monotonic Boolfuck) require `O(T/n)`/`O(T)` steps to keep
their sharing or compression.

## Super-linear interpreter runtime

Fixed `CreativeScript v2` (0.62x), `Q-BAL` (0.26x), `Super SNUSP` (1.69x)
and `Shakespeare` (3.08x) from n=14 to n=16 via divide-and-conquer
`parse_integer`, lazy digit buffering and lazy line/token parsing;
`Blindfolded Arithmetic` dropped 2.65x (0.256s to 0.097s, 6.04x) via
statement caching.
([scaling](limitations.md#scaling))

## Scaling-removed languages

Eight removed languages can return with an uncapped `O(T)` construction
([removed languages](limitations.md#removed-languages)): Backstroke
(`O(T log n)`), Vandevelo (`O(T log n)`), COD (`Theta(T log T)` area),
%^2^-1, WII2D, ZTOALC L, Interprogck8 (40-input cap) and What!?
(271-input cap), plus deferred BitPush.

## Remaining fame-route outside interpreters

The prior pass stopped after 10 of 24 fame-route languages found no bug
(`18e174e18`). Diff the remaining 14 (Bitwise Cyclic Tag, Boolfuck,
Cyclic tag, Deadfish, FALSE, FRACTRAN, HQ9+, INTERCAL, Nope., Shakespeare,
Smallfuck, Unary, Whitespace, brainfuck) against public interpreters,
including error and edge inputs (EOF, overflow, empty or malformed source),
with a faulted copy as control.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-13 23:16 UTC (revision 207071),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
