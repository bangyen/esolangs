# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Eleven ledger cells claim an upper bound, not the attained worst case:
scaling for Back (from n=11), Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
LaserFuck (from n=10), Line (from n=6), Pilas, Retrograde, StackFlow (from n=9) and Unlambda (from n=6).
Prove each exact or show the bound is attained; a proof never gates a generator.

## Counting-gap size work (wave 2)

Next tier of worst random-table size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), after the first seven:
Collatz Multiverse 23.7 (cut from 29.2 via H/P halving decoder and
renamed constants), StackFlow 28.5 (cut from 39.8 via packed-column chunks)
(n=16; Quassaunt cut from 25.0 to 2.5 via base-16 packed chunks);
LaserFuck 14.2 (cut from 33.3 via snaked weighted lookup), Piet 12.1 (cut
from 29.0 via 2-row block packing and factored pushes), Back 29.5 (cut from 39.3 via in-place 8-bit chunk packing), Lorry 11.0 (cut from 26.6 via 16-bit chunk packing in six 3-bit depots),
!dragon!eater!67!loves!eating!children! 12.9 (cut from 26.0 via 128-bit chunked tree) (n=12).

## Large-n route evidence

Routes past their ledger's last arity have no size-formula check:
Collatz Multiverse's halving decoder from n=16 (ledger to 13),
`!dragon!eater!…` chunks from n=11 (to 9), Piet chunks from n=11 (to 10),
B-tapemark's grid at n=9-16 (to 8). Two n=12 anchors were wrong when
written (45e8deed9), and Collatz's n=16 route shipped on 5 hand-run rows.
Extend each ledger to the route's first n, weekly, with seeded random rows.

## SLOW ACV MAMMALIAN size

322x the counting floor at n=12 random (2026-12-15), the largest gap
outside Line and Circuit Diagram's H-layout wall; the wave-1 print-bank
cut was 1.84x. Try a chunked data table indexed by the inputs, which cut
B-tapemark, Quassaunt, Back and Lorry 1.3-10x.

## Execution-locality gap

Clockwise, Tubes and Back ship `linear`-step generators against proved
`sqrt T` locality floors ([execution locality](proofs/index.md#execution-locality));
Cyclic tag sits at `T**(2/3)` against `sqrt T`. The jump/random-access
audit is closed: Subleq, S*bleq, Whitespace and FALSE moved to `poly n`
steps, while the remaining eight (1 + i, 3x, 6-5, Shakespeare, kxgxyo,
Pilas, Markont, Monotonic Boolfuck) require `O(T/n)`/`O(T)` steps to keep
their sharing or compression.

## Scaling-removed languages

Eight removed languages can return with an uncapped `O(T)` construction
([removed languages](limitations.md#removed-languages)): Backstroke
(`O(T log n)`), Vandevelo (`O(T log n)`), COD (`Theta(T log T)` area),
%^2^-1, WII2D, ZTOALC L, Interprogck8 (40-input cap) and What!?
(271-input cap), plus deferred BitPush.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-14 15:44 UTC (revision 207150),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
