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
The [historical SStack proof](proofs/sstack-size.md) covers its retired generator.

## Cyclic tag execution floor

Cyclic tag's blocks run in `n+3+D+2B` steps, about `T**(2/3)`, against a
[locality floor](proofs/index.md#execution-locality) of `(K+1)**2 >= T`.
Splitting at `a = n/2` runs in `O(sqrt T)` but costs about `T/2` more
characters (25,441 against 18,577 at n = 14, measured 2026-11-28). Close
it with a `sqrt T`-step
construction no larger than the blocks, or a floor above `sqrt T`.

## Wiki shortlist

*Admission:* refresh the public-implementation check and apply the
[curation rules](limitations.md#curation). Verify the complete interpreter
and generator before adding each language.

### Candidates

- [Lorry](https://esolangs.org/w/index.php?oldid=98960): a tape machine
  where every move and loop pass burns fuel from the head's tank, and an
  empty tank is the only conditional. Inputs and the answer are depots.
  Every test runs from depot 0, whose fuel is infinite: drain depot k so
  the tank holds exactly the bit back home, and `[` enters iff it is 1.
  Doubling loops fold the inputs into the row index in depot 1, and a
  nested chain of `-->-<[` steps, one per index up to the table's last
  change, adjusts the answer at each change. It was correct on every table
  to n = 4 and on random tables to n = 11, at 13,795 chars for a random
  n = 10 table and 19,145 for the largest (a change at every index, 178,238
  steps).

### Parked

- [VLLL](https://esolangs.org/w/index.php?oldid=205076): the first command
  halts at `00` or leaves the cell pair at `10`. From `10`, every two-bit
  command preserves `10` or halts at `00`. I/O and pointer movement require
  three-bit commands and are unreachable. Revisit if the startup rules change.
- [BitPush](https://esolangs.org/w/index.php?oldid=174603): the only branch
  is an input bit executed as an opcode (0 jumps, 1 inserts and continues).
  With the halting block's parity as the answer, 14 of the 16 two-input
  tables were reached; XOR and XNOR were not, for any block 0 up to 18 bits
  or block 1 up to 13 bits. Revisit with an XOR gadget.
- [Brainqueue](https://esolangs.org/w/index.php?oldid=182435): an integer
  queue with loops on the front. Whether cut moves or copies, and where dup
  places its copy, are unstated, and a decision tree over a rolled queue may
  port from a collected queue language.

## Wiki intake

Every Category:Languages page tagged neither Implemented nor Unimplemented
in the 2026-11-01 snapshot (2,537) has been screened, and pages created
since are covered through 2026-12-02. Screen new pages as they appear on the admission
grounds in [limitations](limitations.md#curation), with the
outside-implementation check across every revision.

Category:Implemented pages with no external link on any revision, no
embedded interpreter source and no implementation subpage were screened on
2026-12-02 (136 after dropping Brainfuck equivalents and Joke languages).
Three passed the screen. Lorry is a candidate; Or+3 and Shinjusō failed in
probes because Bitwise Cyclic Tag and Thue constructions port to them
unchanged.

Articles with no category were never pooled either; the deltas took only
new ones. On 2026-12-02, Special:UncategorizedPages listed 913 main-namespace
articles, 702 of them not subpages, and the 386 in no screen were screened.
BitPush and Binary Minsky machine passed the screen and Brainqueue was
parked. Binary Minsky machine failed: a pass that restarts fails again at the
same command with its registers doubled, so a halting program never branches
(checked on all 5,005,084 restarting programs to length 11).
