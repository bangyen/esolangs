# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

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
