# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Ten ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Monotonic Boolfuck, Pilas and Retrograde; execution for Bifunge and
Whitespace; workspace for Yayimhere-like esolang II. Prove each exact or
show the bound is attained; a proof never gates a generator.

## Spec drift

Wiki pages change after an interpreter is checked against them. Six of the 75
first implementations' pages were edited after their blind reimplementation,
and one edit changes a rule: since 2026-12-04 (revision 205893)
`!dragon!eater!67!loves!eating!children!` makes unknown commands no-ops, where
ours raises `ProgramError`. That page was also renamed and gained examples.
Of the 24 classics' pages, 15 were edited since 2026-09-01, diffs unread;
start with Malbolge's revision 202815, on execution order and EOF. Read each
diff, then fix the interpreter or record why not. Record the revision each
language was checked against, and compare revisions at every wiki intake.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-09 03:57 UTC (revision 206377),
including uncategorized articles.
