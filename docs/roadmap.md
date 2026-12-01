# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Generator linearity

For truth-table length `T`, target O(T) generation time and emitted size.
Generation includes input ordering and writing the program. Close a gap with
an executed, loop-less construction or a language-wide lower bound; measured
scaling alone does not prove linearity. Preserve totality, execution, and
workspace contracts.

The [scaling status](proofs/index.md#scaling-status) records current verdicts.
Edit `[resource_evidence.scaling]` and `[proof_status.audit]` in its
`language.toml` and run
`just docs` to update it. Proved limits remain
evidence, not optimization tasks.

Keep the registry-wide scaling regressions in `tests/proofs/deep/linearity.py`.
An unresolved bound stays open; it does not authorize removing its regression
check or weakening a contract.

## Exact worst-case resource bounds

Close the remaining gaps among the 119 execution, workspace, and scaling
bounds listed as `at most` at `5e4a72d69`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Cyclic tag execution floor

Cyclic tag's blocks run in `n+3+D+2B` steps, about `T**(2/3)`, against a
[locality floor](proofs/index.md#execution-locality) of `(K+1)**2 >= T`.
Splitting at `a = n/2` runs in `O(sqrt T)` but costs about `T/2` more
characters (25,441 against 18,577 at n = 14; script in
`notes/cyclic-tag-sqrt-20261128/`). Close it with a `sqrt T`-step
construction no larger than the blocks, or a floor above `sqrt T`.

## Wiki shortlist

- [kxgxyo](https://esolangs.org/wiki/Kxgxyo) (rev. 201297): stack, `x` adds,
  `z`/`r` loop on a nonzero top.  With no subtraction a nonzero value never
  returns to zero, so each node is `a z <one> r <zero>` and each leaf prints
  and spins; that also avoids the open reading (whether `z` pops the zero
  it skips on).  Inputs are bytes 0/1.
- [!dragon!eater!67!loves!eating!children!](https://esolangs.org/wiki/!dragon!eater!67!loves!eating!children!)
  (rev. 205414): queues of queues, `[` peeks whether the front queue is
  empty, no I/O.  Inputs build a chain W_i = [M_i, F_i, W_i+1] (pair `,`/`.`
  on M_i = [E]); each node is a flag if/else that descends one level; a tail
  leaves the start queue's front empty iff the answer is 1.  No `:`, so
  whether `:` copies or shares a queue never arises.

*Admission:* refresh the public-implementation check and apply the
[curation rules](limitations.md#curation). Verify the complete interpreter
and generator before adding each language.

### Parked

Each passes the spec rule and has no outside implementation; neither has a
construction yet.

- [VLLL](https://esolangs.org/wiki/VLLL) (rev. 205076): bit commands whose
  length is the current cell pair, self-modifying, halting on a `00` pair.
  Find a hand-built XOR before anything larger.
- [Yayimhere-like esolang II](https://esolangs.org/wiki/Yayimhere-like_esolang_II:_the_creature_named_%22you_are_all_destined_for_eternal_damnation%22_(aka_greg)_strikes_back!)
  (rev. 204161): {A, E, H, I, M, R, Y} combinators with Crazy J I/O and no
  cancellative combinator, so a decision cannot discard its other branch;
  leftovers would have to sit past the output list's terminator.

## Uncategorized wiki intake

esolangs.org main-namespace articles outside Category:Languages, redirects
excluded, numbered 2,537 on 2026-11-01; about 2,200 have never been
screened.  The set is re-derivable from the wiki API (all pages minus that
category's members).  Screen them on the
admission grounds in [limitations](limitations.md#curation): the strict
spec rule, token substitution, distinctive semantics (direct script or
register-machine translation fails; a branch mechanism alone does not)
and an outside-implementation check across every revision.  Pages created
since are covered through 2026-12-01 by the intake deltas.
