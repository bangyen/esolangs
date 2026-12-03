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

## Outside-implementation conformance

Run the generated corpus on a canonical outside interpreter and diff the
answers, with a faulted copy as a positive control. Fix any generator form
the interpreter rejects and record differing readings in the Decisions.
Each install is a download: name it and get an OK first.

Befunge, Boolfuck, Brainfuck, and /// each matched stdout on 3,144 cases
at `9cb04f952`, with all four faulted programs detected. The corpus covered all truth tables
through three inputs and 64 sampled four-input tables, with every row run.
The outside runtimes were [bef 2.25](https://github.com/catseye/Befunge-93),
[Hughes's impl2](https://samuelhughes.com/boof/impl2.cpp),
[Müller's bfi](https://aminet.net/package/dev/lang/brainfuck-2), and
[Mota's Slashes](https://github.com/CarlosLunaMota/Slashes).

Still open: Bitwise Cyclic Tag, Chicken, Cyclic tag, FALSE, Fish,
FRACTRAN, INTERCAL, Malbolge, Piet, Shakespeare, Smallfuck, Subleq, Thue,
Unary, Underload, Unlambda, Whitespace.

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
