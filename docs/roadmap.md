# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Heavy per-row constants

At n=12 (random 1847) the median generator emits about 5 chars per table
bit. Yayimhere-like esolang II emits 243, Quassaunt 26, Markont 24, Clockwise
23, Monotonic Boolfuck 20, Unlambda and LaserFuck 14, Shakespeare 13 and
Lorry 12. Cut each one's per-row encoding, or record the floor that forces
it (Church numerals in Yayimhere II may be one).

## Raster area waste

Back emits 13.3 cells per table bit at n=6, 6.1 at n=10 and 13.0 at n=12
(53,353 cells, about 2x the n=10 rate) where its layout regime changes.
Measure the drawn fraction of each raster generator's area (Back, Bifunge,
Circuit Diagram, Line) across n and repack the worst; Line exceeds 20 s at
n=12.

## Input polarity

Lorry complements its leading inputs so a constant run tops the index, where
its lookup chain drops it. Race the same flips in other generators whose
cost tracks table changes or a trailing run; it helps structured tables
only, never random ones.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-06 is screened,
uncategorized articles included.
