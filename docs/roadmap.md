# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 15 scaling bounds still labelled `at most`. Bleh's worst source size
is proved over a finite range.

For each open row, prove the maximum across its stated arity range and
run a witness that attains it in each regime.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Counted symmetric tables

Fourteen generators give a symmetric table, whose output depends only on
how many inputs are set, no saving over a random one. At n=8 symmetric
tables average at least 0.95x random, and grow at least 2.5x from n=6:
Yayimhere-like esolang II, Monotonic Boolfuck, Pilas, Backstroke, Hot,
kxgxyo, !dragon!eater!67!loves!eating!children!, 1-866-025-4037, Kiss,
Retrograde, 1 + i, Painfuck, /// and Eval. For each, race a route indexed
by the set-input count (`counted_outputs`) against the shipped build,
ship it where it is smaller, and update the resource evidence in the same
commit. Where the language cannot count in fewer cells than the table,
say why in the generator docstring.

The combinator generators (Yayimhere-like esolang II, Hot, Kiss and
1-866-025-4037) can let-bind each level of the decision DAG by bracket
abstraction, one name per distinct subtree. That gives the counted route
and, on random tables, general subtree sharing, which Hot, Kiss and
1-866-025-4037 currently exempt. A Yayimhere prototype halves random
tables to n=8 (16,745 to 7,349 chars at n=6) and loses from n=9, so it
races the tree. First derive the step cost of a let-bound level: the
Yayimhere counted route's worst steps (16013, 16600, 17391, 18384 at
n=2..5) have no closed form, so its patch
(`notes/counted-scan-20261203/yayimhere/`) is held.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-03 is screened,
uncategorized articles included.
