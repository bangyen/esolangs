# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact at-most cells

Ten ledger cells claim an upper bound, not the attained worst case:
scaling for Caballo, Dragon eater 67 loves eating children, Hot, kxgxyo,
Monotonic Boolfuck, Pilas and Retrograde; execution for Bifunge and
Whitespace; workspace for Yayimhere-like esolang II. Prove each exact or
show the bound is attained; a proof never gates a generator.

## Commands no generator uses

Blind reimplementations were required to agree only on generated programs, so
a misread command that no generator emits can pass. Ten languages have neither
an independent model in their tests nor a saved blind interpreter:
!dragon!eater!67!loves!eating!children!, 2D-Reverse, Combientièm, Globe,
kxgxyo, Lorry, Markont, StackFlow, Turing Code and Yayimhere-like esolang II.
Write a blind interpreter of each and compare it with ours on random programs
over the whole command set, with a faulted copy as the control.

## Published examples

44 languages have no `[[examples]]` in their `cases.toml`, though some run
page examples in their own tests. Run every example on those pages that states
its output; pin it, or state in the Decisions why it fails.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-10 15:43 UTC (revision 206600),
including uncategorized articles.
At each intake, compare every language's pinned `oldid` with its page's latest
revision, and read what changed.
