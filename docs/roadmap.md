# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Race candidates

Size races (`min(..., key=len)`, 77 sites in 52 files) ship their shortest
candidate unrun, so a candidate that rarely wins is rarely executed; the
Whitespace, CreativeScript v2 and APL wrong answers all sat in one.
Measure each candidate's wins over a fixed corpus. Delete candidates that
never win; give rare winners a check that runs them directly, win or not.

## Exact at-most cells

Ten ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Monotonic Boolfuck, Pilas and Retrograde; execution for Bifunge and
Whitespace; workspace for Yayimhere-like esolang II. Prove each exact or
show the bound is attained; a proof never gates a generator.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-09 03:57 UTC (revision 206377),
including uncategorized articles.
