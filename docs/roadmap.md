# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 38 execution, workspace, and scaling bounds (25 languages) still
claimed `at most` in their `language.toml`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.
The [historical SStack proof](proofs/sstack-size.md) covers its retired generator.

## Cyclic tag execution floor

Cyclic tag's blocks run in `n+3+D+2B` steps, about `T**(2/3)`, against a
[locality floor](proofs/index.md#execution-locality) of `(K+1)**2 >= T`.
Splitting at `a = n/2` runs in `O(sqrt T)` but costs about `T/2` more
characters (25,441 against 18,577 at n = 14, measured 2026-11-28). Close
it with a `sqrt T`-step
construction no larger than the blocks, or a floor above `sqrt T`.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included. One passed and is parked:

- [BitPush](https://esolangs.org/w/index.php?oldid=174603): the only branch
  is an input bit executed as an opcode (0 jumps, 1 inserts and continues).
  With the halting block's parity as the answer, 14 of the 16 two-input
  tables were reached; XOR and XNOR were not, for any block 0 up to 18 bits
  or block 1 up to 13 bits. Revisit with an XOR gadget.
