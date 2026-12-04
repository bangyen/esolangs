# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Best-case generator bounds

Start with 6-5. At each admitted input count, include constant tables and
minimize source length over tables, and execution steps and peak workspace
over complete runs on valid rows. Prove each minimum and exhibit a witness.

Exhausting all tables and rows at one, two and three inputs gives 6-5 minima
of 12, 13 and 14 characters (constant zero), 10, 11 and 12 commands, and
12, 13 and 13 workspace bits. The last-input projection on the all-zero row
attains both run minima at each arity. Extend the proof beyond three inputs
before deciding whether to cover the other generators.

## Shared subtables

Nine generators give a narrow table, with at most three distinct subtables
per input level and not symmetric, no saving over a random one. At n=8
narrow tables average at least 0.95x random, and grow at least 2.5x from
n=6: Clockwise, Backstroke, Bitwise Cyclic Tag, 2D-Reverse, Tubes, Minsky
Swap, ///, Eval and Cyclic tag. For each, race a route that emits each
distinct subtable once against the shipped build, ship it where it is
smaller, and update the resource evidence in the same commit. Where the
language cannot reach shared code in fewer cells than it saves, say why in
the generator docstring. Bifunge's reduced diagram is the template: it
cut narrow tables 77% at n=8. At n=6 and n=8 Bitwise Cyclic Tag and Cyclic
tag emit the same size for narrow, sparse (2n ones) and random tables;
only their counted route shrinks symmetric ones.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-03 is screened,
uncategorized articles included.
