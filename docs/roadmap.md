# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the execution and workspace bounds still labelled `at most` for
Kiss, Hot, 1-866-025-4037 and Yayimhere-like esolang II.

For each open row, prove the maximum across its stated arity range and
run a witness that attains it in each regime.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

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
