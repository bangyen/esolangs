# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 18 execution, workspace, and scaling bounds (18 languages) still
claimed `at most` in their `language.toml`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## One-off audits for recent languages

Run the `plain_rewrite` and `trick_prototype` audits (`[audits]` in
`language.toml`) for the 11 generator languages that lack them; the other
88 have both. Re-measure every retirement on random and named tables before
it lands: these audit agents over-retire.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included.

BitPush is deferred on one missing gadget: no block 0 up to 18 bits or block 1
up to 13 bits reaches XOR or XNOR ([limitations](limitations.md#rejected-and-deferred-candidates)).
Find the gadget and admit it, or prove XOR unreachable and record the proof.
