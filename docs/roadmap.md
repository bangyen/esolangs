# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## One result on every run path

A run with a step limit drives the machine; one without calls the language's
own runner. kxgxyo's `k 65 z g y g y r` prints `AAAA` without a limit and `AA`
with `max_steps=1000`, both ending as periodic. `test_run_bounded.py` compares
one halting sample in each of two languages. Compare output, completion and
errors in every language on random programs, above all loops that print, and
fix each mismatch.

## Every generator route executed

A generator that ships the smallest of several programs hides a broken route
until a table selects it. 2.7.0 shipped wrong answers in five generators; bit~
was wrong on 206 of the 65,536 four-input tables. Count the routes no test
selects, then run a table through each.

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
