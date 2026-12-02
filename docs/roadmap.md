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
characters (25,441 against 18,577 at n = 14, measured 2026-11-28). Close
it with a `sqrt T`-step
construction no larger than the blocks, or a floor above `sqrt T`.

## Wiki shortlist

*Admission:* refresh the public-implementation check and apply the
[curation rules](limitations.md#curation). Verify the complete interpreter
and generator before adding each language.

### Candidates

The 2026-12-01 uncategorized screen kept six. None has an outside
implementation in any revision. Each passed an executed probe the same day:
a scratch interpreter and an each-input-once generator gave 0 wrong rows on
every table through n = 3 plus sampled larger ones, a broken generator was
caught, and every reading whose flip changes answers is settled by a page
quote or example. Build the novel ones first.

- [2D-Reverse](https://esolangs.org/wiki/2D-Reverse) (rev. 68872):
  reversible mirror grid; `@` halting is settled only by examples.
  Reversibility forbids merging paths, so the generator is a decision tree
  (2^(n+1) - 1 rows) and needs `sharing_exempt` or a merge keyed on a
  stored bit.
- [Backstroke](https://esolangs.org/wiki/Backstroke) (rev. 203257): a
  reversible program that permutes its own instructions; the answer is the
  instruction left at a fixed position. The probe's multiplexer pulls
  operands from a storage block with n + 2^n + 3 wide neighborhoods, ~4^n
  characters (27,836 at n = 6); a build needs a smaller design.
- [Combientièm](https://esolangs.org/wiki/Combienti%C3%A8m) (rev. 109107):
  a (character, mode) dictionary rewritten Forth-style, no I/O; each input
  names the word it redefines. Each node rebinds the two input characters
  to its children.
- [HydraLoop](https://esolangs.org/wiki/HydraLoop) (rev. 72393): lists of
  lists whose only conditional is a loop over a possibly empty list; total,
  no I/O, no examples on the page. Novelty is weak: the probe generator is
  an ordinary flag program of item-loop `if`s and never uses the hydra
  loop (the IEBEL failure).
- [Markont](https://esolangs.org/wiki/Markont) (rev. 138325): order-book
  crossings gate `when` blocks; the answer channel, a symbol's last trade
  price, appears only in the example. The example settles the matching
  rules (trade at the resting order's price, best price first); the
  generator keeps exactly one block active, so the arbitrary choice never
  matters.
- [StackFlow](https://esolangs.org/wiki/StackFlow) (rev. 70334): popping a
  symbol runs its push rules; output is a never-popped stack the page says
  implementations "should" print. Only pushed symbols print (stated); each
  read stages both continuations on two stacks before popping the input.

Held on one unstated reading each: Longplayer (initial tape), Functress
and Tuesday (the result is the final expression; Tuesday's XOR also
collapses to string-rewriting rules).

### Parked

- [VLLL](https://esolangs.org/w/index.php?oldid=205076): the first command
  halts at `00` or leaves the cell pair at `10`. From `10`, every two-bit
  command preserves `10` or halts at `00`. I/O and pointer movement require
  three-bit commands and are unreachable. Revisit if the startup rules change.

## Wiki intake

Every Category:Languages page tagged neither Implemented nor Unimplemented
in the 2026-11-01 snapshot (2,537) has been screened, and pages created
since are covered through 2026-12-02. Screen new pages as they appear on the admission
grounds in [limitations](limitations.md#curation), with the
outside-implementation check across every revision.

Category:Implemented was never pooled, though the tag alone is not an
outside implementation. On 2026-12-02, 771 of its 3,691 pages had no
external link on the current revision. Across every revision of 752 of
those (19 already screened), 46 have a link, 271 embed interpreter source
and 33 link an implementation subpage. Of the remaining 402, 22 are
Brainfuck equivalents, 132 are Joke languages, and 112 have a code block
of 5 or more lines under an interpreter or implementation heading. That
leaves 136 to screen, including real-world languages such as C++, Batch
and dc. The expected yield is about one candidate. Screen them after the
current candidates are built.

Articles with no category were never pooled either; the deltas took only
new ones. On 2026-12-02, Special:UncategorizedPages listed 913 main-namespace
articles, 702 of them not subpages. 386 of those appear in no screen. Many
are languages (ADDJZ, AcroScript, BitPush, Brainqueue), and the rest are
programs, concepts and junk. Screen them with the Implemented pages.
