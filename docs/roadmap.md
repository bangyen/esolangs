# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Thirty-four ledger cells claim an upper bound, not the attained worst case:
scaling for /// (from n=5), 1 + i (from n=10), Back (from n=11), Bifunge (from n=9), Caballo, Collatz Multiverse (from n=13), Dragon eater 67 loves eating children, Hot, kxgxyo,
LaserFuck (from n=7), Line (from n=6), Markont (from n=7), Minsky Swap (n=5, from n=8), Piet (from n=11), Pilas, REFRACTRAN (from n=5), Shakespeare (from n=8), StackFlow (from n=9), Underload (from n=5) and Unlambda (from n=6).
Execution for Boolfuck (from n=2), Chicken (from n=7), Dimensional (from n=7), Piet (from n=9), Retrograde (from n=3) and StackFlow (from n=9), and
workspace for artppeice (from n=6), Back (from n=10), Dimensional (from n=5), LaserFuck (from n=7), Nybbleist (from n=9), Retrograde (from n=3), StackFlow (from n=9) and Super SNUSP (from n=9), likewise.
Prove each exact or show the bound is attained; a proof never gates a generator.

## Counting-gap size work (wave 2)

Next tier of worst random-table size over `T / log2(A)`
([size lower bounds](limitations.md#size-lower-bounds)), after the first seven:
Collatz Multiverse 23.7 (cut from 29.2 via H/P halving decoder and
renamed constants; no lever known: 90% of n=16 is 8-row cell lines
`A[lineNumber]=z x+V,NOT PRINT.`, ~29 of 31 chars fixed syntax, and a
fresh cell keeps only V, so a line carries one name; width 10 costs
~1,022 distinct values' constant and decoder lines, ~9,600 lines against
9,058), StackFlow 25.2 (cut from 39.8 via packed-column chunks and shared chunk-decode stacks;
no lever known: 55% of n=16 is 512 distinct leaf rules, 256 a stack, each
pushing one 8-row chunk name on each of 16 column stacks at 15.9 chars a
push, ~14 of them fixed syntax; 22% is `pop N` column dispatch; 16-row
chunks would be mostly distinct, each needing decoder rules)
(n=16; Quassaunt cut from 25.0 to 2.5 via base-16 packed chunks);
LaserFuck 11.5 (cut from 33.3 via snaked weighted lookup and leftward presets), Piet 12.1 (cut
from 29.0 via 2-row block packing and factored pushes), Back 8.7 (cut from 39.3 via chunk packing, then 3.9x at n=16 by writing 2^m-bit chunks into fresh cells left of the tape), Lorry 11.0 (cut from 26.6 via 16-bit chunk packing in six 3-bit depots),
!dragon!eater!67!loves!eating!children! 12.9 (cut from 26.0 via 128-bit chunked tree) (n=12).

## SLOW ACV MAMMALIAN size

129x the counting floor at n=12 random, 65x at n=16 (2026-12-16), after
the toggle table (316,678 to 190,695 chars at n=12), seven free weights
per stride block (to 132,570; n=16 1,962,555 to 1,028,435), and exact
minimum ballast chunks (to 126,220; n=16 1,017,005).  A row costs a
two-token slot, a guard SPRINT then DIGEST or SPRINT.  Adjacent one-token
rows are blocked: the two LEAPFROG readings differ by running the token
before a row's slot, so it must be a no-op in the landing state, and a
table of such tokens never leaves that state.  Packing needs a per-row
landing state (FISSION or CONSUME on array 16).  At n=12 the read chain is
the larger part: ~57,800 chars, 92% SEED.

## Counting-gap size work (wave 3)

Largest gaps over `T / log2(A)` at n=12 random (2026-12-15) outside the rows
above, Circuit Diagram's H-layout floor and Shakespeare's word cost:
Markont 31.5 (cut from 43.6 via run blocks activating several 4-row slot
patterns, ~5.9 chars/row),
Clockwise 33.5 (cut from 43.1 via a 14-row four-lane layout; ~10.6
chars/row, 4 of them lanes, since b-input chunks need 2^(2^b) lanes; keep
its execution-locality row).  OwO is 40.7 (cut from 46.5 via
three answer cells): no loops or multi-bit cells, and a test among a group's
leaves catches the miss path's flag hop, so each pair keeps two 7-cell laps
(~15.5 chars/row).

## Execution-locality gap

Clockwise, Tubes and Back ship `linear`-step generators against proved
`sqrt T` locality floors ([execution locality](proofs/index.md#execution-locality));
Cyclic tag sits at `T**(2/3)` against `sqrt T`. The jump/random-access
audit is closed: Subleq, S*bleq and Whitespace moved to `poly n` steps,
while the remaining nine (1 + i, 3x, 6-5, FALSE, Shakespeare, kxgxyo,
Pilas, Markont, Monotonic Boolfuck) require `O(T/n)`/`O(T)` steps to keep
their sharing or compression; FALSE's `poly n` split cost 1.36x at n=12.

## Scaling-removed languages

Six removed languages can return with an uncapped `O(T)` construction
([removed languages](limitations.md#removed-languages)): Backstroke
(`O(T log n)`), Vandevelo (`O(T log n)`), COD (`Theta(T log T)` area),
WII2D, ZTOALC L and Interprogck8 (40-input cap), plus deferred BitPush.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-17 00:53 UTC (revision 207444),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
