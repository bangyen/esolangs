# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 16 scaling bounds (16 languages) still
claimed `at most` in their `language.toml`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Canonical rules for lookup generators

At n=8, 10 of the lookup generators emit parity and a one-hot AND within
5% of random seed 1847's size: B-tapemark, Bitwise Cyclic Tag, Clockwise,
Cyclic tag, Inject, LaserFuck, SLOW ACV MAMMALIAN, Super SNUSP, Thue,
Whitespace.
For each, apply the canonical constant- and repeated-subtree rules
([CONTRIBUTING](CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping))
or state in its docstring the measurement showing they do not apply.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included.
