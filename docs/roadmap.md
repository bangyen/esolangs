# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Linear generation time

The ledger's `linear` covers size and time, but
`tests/proofs/deep/linearity.py` measures only size. On random tables Eval
takes 0.24 s at n=12 and 15.2 s at n=15 (`_select` rebuilds the cell list per
entry), and Clockwise 0.14 s at n=12 and 18.7 s at n=16 (a `max` over a
growing list per node). LaserFuck and Piet also exceed 2x an input,
undiagnosed. Fix each with byte-identical programs, screen the other
generators, and check generation work by count, not wall clock.

## Interpreter time per row

A row's time should grow about 4x from n=14 to n=16, as its steps do. On
random tables Taglate takes 0.88 s then 12.0 s, `///` 0.80 then 11.3
(`str.find` rescans the source), Sonata 0.39 then 3.9 (`fullmatch` over the
whole string per rule) and EGL 0.21 then 3.0. kxgxyo takes 2.5 s and Line
18 s at n=14, mostly loading for Line; neither finished three rows in 60 s at
n=16. Taglate and kxgxyo vary by row and are undiagnosed. Bring each near 4x
or record why it cannot be.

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
