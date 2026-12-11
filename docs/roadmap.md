# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Ten ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Monotonic Boolfuck, Pilas and Retrograde; execution for Bifunge and
Whitespace; workspace for Yayimhere-like esolang II. Prove each exact or
show the bound is attained; a proof never gates a generator.

## Cycle verdicts

A cycle verdict is sound only if `snapshot()` holds the whole machine
state; a missing field makes a halting program look non-halting.  The
contract tests check that snapshots hash, change and carry the input
cursor, not that a reported repeat is real.  Run every cycle verdict in
the tracediff corpus past the repeat with detection off: a real cycle
recurs exactly, prints nothing new and never halts.  Control: a copy with
one snapshot field dropped must be caught.

## Cross-language program pages

The wiki's Truth-machine, Hello world, Cat program, Quine and similar
pages hold programs by writers other than each language's author; 13
files cite them, ad hoc.  Sweep those pages for every member and pin each
program in one of our languages with its stated output.

## Counting-bound gap

Some table at n inputs needs at least 2^n / log2(A) characters over an
A-letter alphabet.  Rank each generator by its worst emitted size at its
largest n over that floor, to aim size work where the waste is largest.

## Shortest programs at small n

Size proofs bound our generators from above; nothing measures the gap to the
shortest program. For small alphabets, enumerate programs up to the emitted
length for every table at n=1 and n=2, with our own output as the positive
control. A shorter program is a size lead. Price it before launch.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-10 15:43 UTC (revision 206600),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
