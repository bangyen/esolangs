# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Line load time

On random 1847 tables Line generates in 1.2 s at n=9, 3.2 s at n=10 and
6.4 s at n=11, against a 22 ms median generator at n=10. A whole benchmark
run takes 16, 38 and 93 s for 29 to 35 commands, so loading the image
dominates. Find the rescan or rebuild and remove it, then time loading for
the other raster interpreters (Back, Bifunge, Circuit Diagram, Piet,
2D-Reverse).

## Kiss workspace

Kiss's shared route has the ledger's only `T**2` Workspace cell: its state
thunks are forced at the leaves, each holding a continuation. At n=16 it
ships 108,008 characters (the tree takes 357,532) and needs 924,657,555
bits. Force earlier or share the continuation at no source cost, or record
the floor that forces it.

## Superlinear execution

Bitwise Cyclic Tag runs `T log² T` steps against a linear locality floor;
Lorry, Whitespace and CreativeScript v2 run `T log T`; B-tapemark's
workspace is `T log T`. Look for size-neutral constructions that lower the
class. A gain that costs characters goes to the user, never ships by
default. Cyclic tag's `T**(2/3)` is excluded: its `sqrt T` split lost on
size.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Screened through 2026-12-06 22:05 UTC (revision 206150),
including uncategorized articles.
