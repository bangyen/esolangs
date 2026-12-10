# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Ten ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Monotonic Boolfuck, Pilas and Retrograde; execution for Bifunge and
Whitespace; workspace for Yayimhere-like esolang II. Prove each exact or
show the bound is attained; a proof never gates a generator.

## Fresh readings

The independent models of 75 languages live in this repository and may share
our misreadings. Write blind interpreters for ten, starting with the nine whose
models draw fixed cases only (Bifunge, Fargo, Inject, Malbolge, Nybbleist,
Quassaunt, Shakespeare, Smallfuck, Unary), and compare each with ours on random
programs over the whole command set, with a faulted copy as the control. Stop
if the ten find no bug.

## Outside interpreters

Every model above was read by us or a blind agent; none is another reader's.
The 24 fame-route languages have public interpreters, often the author's own.
Run our generated programs and random programs over the whole command set
through each, sandboxed, and compare with ours, with a faulted copy as the
control. Stop if the first ten find no bug.

## Talk pages

Spec drift and intake read every revision of each main page, but no package
cites its Talk page, where authors settle ambiguities. Read each member's Talk
page and check every Specification decision against it.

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
