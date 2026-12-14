# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Eight ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Line (from n=6), Pilas, Retrograde and Unlambda (from n=6).
Prove each exact or show the bound is attained; a proof never gates a generator.

## Counting-gap size work (wave 2)

Next tier of worst random-table size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), after the first seven:
StackFlow 39.8, B-tapemark 32.7, Collatz Multiverse 29.2, Quassaunt 25.0
(n=16); Back 39.3, LaserFuck 33.3, Piet 29.0, Lorry 26.6,
!dragon!eater!67!loves!eating!children! 26.0 (n=12); plus OwO
(`30T + 51n + 416`, unranked).

## Execution-locality gap

Clockwise, Tubes and Back ship `linear`-step generators against proved
`sqrt T` locality floors ([execution locality](proofs/index.md#execution-locality));
Cyclic tag sits at `T**(2/3)` against `sqrt T`. Separately, audit
`linear`-step languages with jumps or random access where `poly n` steps
are not barred by locality (1 + i, 3x, 6-5, FALSE, Subleq, S*bleq,
Whitespace, Shakespeare, kxgxyo, Pilas, Markont, Monotonic Boolfuck).

## Super-linear interpreter runtime

Eight interpreters grow faster than their 4x step growth from n=14 to n=16
(or n=12 to n=14; [scaling](limitations.md#scaling)): B-tapemark (5.4x,
85% undiagnosed past tile-index copy), Sonata (6.5x, full-string rebuild),
Shakespeare, Super SNUSP, Blindfolded Arithmetic, CreativeScript v2 and
Q-BAL (5-10x on `O(T)`-digit integers), and Line (31 s / 4 GB loading at
n=14). Profile and fix interpreter data structures under
`just tracediff --speed`.

## Scaling-removed languages

Four removed languages can return with an uncapped `O(T)` construction
([removed languages](limitations.md#removed-languages)): Backstroke
(last `O(T log n)`), Vandevelo (`O(T log n)`), Interprogck8 (40-input cap)
and What!? (271-input cap), plus deferred BitPush.

## Workspace lower-bound audit

B-tapemark (`T log T`) and Kiss (`T**2`) have documented walls, while ~30
generators sit at `linear` workspace in the
[generator ledger](proofs/index.md#generator-ledger) (e.g. 1-866-025-4037,
Hot, Very logical esolang, Smu, Shakespeare, Whitespace, Trml, Monotonic
Boolfuck). Separate model-forced `O(T)` workspace from avoidable table or
literal materialization.

## Interpreter runtime-invariant sweep

Check runtime properties uniformly across all 101 interpreters on random
programs, each with a faulted copy as control: `ip` / `ip_shape`
coordinates staying within parsed source bounds and matching the executed
command, determinism across `PreparedProgram` reuse, and `run_bounded`
step and memory-budget enforcement.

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
