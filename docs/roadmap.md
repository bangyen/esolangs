# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 15 scaling bounds still labelled `at most`. Bleh's worst source size
is proved over a finite range. Close the small tree cases below nine inputs
for Subleq and eleven for S*bleq. Their packed maxima hold from there on.

Derive exact emitted sizes for Nandypants and REFRACTRAN,
whose ledger entries currently bound node counts or asymptotic growth.
For each open row, prove the maximum across its stated arity range and
run a witness that attains it in each regime.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included.
