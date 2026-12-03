# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 15 scaling bounds (15 languages) still
claimed `at most` in their `language.toml`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Outside-implementation conformance

Blind reimplementations cover first implementations only, so the 21 classic
generator languages (Befunge, Bitwise Cyclic Tag, Boolfuck, Brainfuck,
Chicken, Cyclic tag, FALSE, Fish, FRACTRAN, INTERCAL, Malbolge, Piet,
Shakespeare, ///, Smallfuck, Subleq, Thue, Unary, Underload, Unlambda,
Whitespace) have no recorded run on an outside interpreter. Run each
generated corpus through the canonical outside interpreter and diff the
answers, with a faulted copy as the positive control. Fix a generator form it
rejects; state a reading it resolves differently in the Decisions. Each
install is a download: name it and get an OK first.

## Canonical rules for lookup generators

At n=8, 14 of the 48 lookup generators emit parity and a one-hot AND within
5% of random seed 1847's size: Alight, B-tapemark, Bitwise Cyclic Tag,
Clockwise, Cyclic tag, HQ9+ with headers, Inject, LaserFuck, Onecode
(Fergusq), Parenthesys, SLOW ACV MAMMALIAN, Super SNUSP, Thue, Whitespace.
For each, apply the canonical constant- and repeated-subtree rules
([CONTRIBUTING](CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping))
or state in its docstring the measurement showing they do not apply.

## Distinctive-semantics re-audit

The 66 first implementations admitted before 2026-11-22 passed the
distinctive-semantics rule ([limitations](limitations.md#how-a-language-is-admitted))
in one retroactive pass (e181e7171) that kept no per-language reasoning.
For each, trace a worked example showing the constraint that changes how the
generator's algorithm is built, and record a one-line verdict. A failure is
removed with its membership diff in one commit.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included.
