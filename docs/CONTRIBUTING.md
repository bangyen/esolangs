# Contributing

Add stable, deterministic languages verifiable through the repo's I/O model.
Each needs an interpreter and generator, except famous languages whose specs
preclude generation. Record rejections in [limitations](limitations.md).

## Start here

Use uv and Just 1.37 or later. Run `just install-dev` once, then
`just test-quick` to check the setup. The
[Scripts reference](../scripts/README.md) lists recipes and direct
invocations for contributors without Just.

For an existing language or a small fix, run `just test-quick` while editing
and `just test` before committing. For a new language, check the
[admission criteria](#what-makes-a-candidate-worth-adding) and follow the
[new-language checklist](#checklist).

Read [Code shape](#code-shape) before refactoring and the
[optimization gate](#what-makes-a-generator-optimization-worth-shipping)
before changing generated programs.

## Development

### Verify changes

Tests have fast, medium, slow, and weekly bands. Every run retains hard
hang deadlines. Correctness runs retain all selected witnesses. Use
`just test-costs` to check the fast and medium cost limits separately.
The dedicated weekly serial jobs record environment, timings, and completion.

Delete unused helpers or move test-only helpers under `tests/`.
`tests/tooling/test_file_sizes.py` enforces file and test-count budgets.

### Prepare commits and releases

Make focused commits with short imperative subjects. Use a full Git
checkout for audit archives and replays that pin earlier commits. Extend a
shallow checkout with `git fetch --unshallow`.

Run `just test-full` before a release, and `just platforms` on a Mac at the
release commit. CI also checks wheels on Linux and Windows, including
examples, CLI I/O, PNG execution, and installation with and without the image
extra; `just platforms` runs the same steps, since no workflow uses macOS.

## What makes a candidate worth adding

A candidate is admitted through the [fame threshold](limitations.md#how-a-language-is-admitted)
or as the repo's first implementation (no qualifying public implementation
at admission). Its spec must fix the core semantics, and, on the second route,
it must not be a token substitution, a translation, a [superset or a
subset](limitations.md#how-a-language-is-admitted) of a collected language or
of an older page it cites, its
generated answers may rest on no reading the page leaves open beyond the
[edge cases](limitations.md#how-a-language-is-admitted), and it needs a
linear generator and a page whose model constrains how any algorithm in it
is built ([distinctive semantics](limitations.md#how-a-language-is-admitted)).
Conventional variables, arithmetic and control flow are insufficient however
they are spelled. A shared construction or branch mechanism alone does not
disqualify a language.

A spec that precludes generation qualifies only through the fame threshold
under Curation in [limitations](limitations.md). Interpreter-only entries
show `int` in `esolangs list --details`. Curation governs removal
independently; generator audits do not remove languages.

## Layout

| Path | Contents |
| --- | --- |
| `src/esolangs/runtime/` | shared runtime |
| `src/esolangs/generation/` | shared generator helpers |
| `src/esolangs/languages/<id>/` | interpreter, generator, tests, fixtures, packaged examples |
| `src/esolangs/registry/` | public integration |
| `tests/` | shared contracts, infrastructure, proof runners |
| `scripts/` / `checks/` | development tools / gate checks |
| `snapshot.json` | collection dates and test durations |

### Language metadata

Each package's `language.toml` owns its data. Aggregators read only their
section and skip absent files or sections. Resource evidence can name an owned
`witnesses` provider, a replacement `corpus`, or bounded `sparse` row cases.

Optional `certification.py` owns its `CERTIFICATION = CertificationSpec(...)`
verification policy. Checks load it separately; runtime descriptors and
ordinary execution do not import certification modules.

| Kind | Sections | Meaning |
| --- | --- | --- |
| Gates | `proof_status`, `evidence`, `resource_evidence`, `generator_sizes`, `construction_boundaries`, `catalogue`, `schemes`, `deep_arities`, `semantic_evidence`, `balance_growth` | claims consumed by checks; wrong data fails |
| Reference | `curation` | census facts; no gate |
| Record | `ablations`, `interpreter_ablations`, `audits` | pinned historical records or measured replays; source cites `[ablations.<key>]` rather than duplicating figures (tested) |

Generator audits use `kind = "measurement"` for a first witness or `"replay"`
for a pinned baseline comparison. Replay baselines use `to_json` with the current
portable format. Declare rows, seed, units, scale and budget. Retirements also
measure balanced output. Historical `archive_refs` lists
load unchanged payloads from their group's pinned `archive_revision`; context
and source citations remain checked.

### Execution path

`Language` records names, interpreter, source shape, optional generator and
typed I/O contract. `resolve` normalizes names; the catalog selects whole-source
or split-line input. Each language declares `LANGUAGE = LanguageDeclaration(...)` in its `descriptor.py`,
including interpreter-only entries. Callable references load implementations
on use; generators import only descriptor definitions they use.
`scripts/docs/generate.py` derives documentation and examples from the registry
(`just docs`, `just examples`).

Execution follows this path:

```text
resolve name → Language → generator → source or template
                          instantiate → source + encode_inputs(stdin)
                                      → interpreter.run(code, io)
                                      → read_answer() → bit
```

Input-embedding generators return `$`-run templates for `instantiate`.
`read_answer` handles printed and state-dump answers; the evaluation harness
runs every row to read termination answers. `run` loads the language's
interpreter; `make_vm` exposes its step-capable machine for debugging and
hang proofs.

## Interpreter conventions

Start from `src/esolangs/runtime/_template.py`. Every interpreter:

- Exposes `run(code, io)` with required `IO`, using it for all I/O.
  Most grids use registry `split=True`.
- Raises `ValueError` for malformed source and `HaltError` for invalid runtime
  operations where specified. Declare spec-defined empty-program errors as
  `empty_program=` and EOF values as `eof=` in `LANGUAGE`. Divergence is legal;
  bound empty-program tests rather than requiring termination.
- Guards input lines before indexing (`if val:`). Empty lines are legal;
  exhausted input raises `EOFError` either way.
- Exposes `_Machine.step()`, `halted` and a complete `snapshot()`, including
  the input cursor. Diff snapshots directly without normalizing changes away.
  A declared `workspace_snapshot()` projects versioned semantic components for
  written-bit proofs; storage and cycle snapshots do not define its grouping.
- Treats public `_Machine` properties as debugger views. Declare `ip`,
  `memory` and `stack` only when meaningful; defaults are `ind`, empty, empty.
- Uses a pure `_advance` transition over immutable state, with `step` doing
  I/O. Stores too expensive to thread may return effects instead
  (`bitwise_cyclic_tag/interpreter.py`).
  Choose backing storage per interpreter. Require equivalent traces, isolated
  captures and resource peaks, plus native, cycle-snapshot and accounting
  timings under the existing 0.9 gate.
- Follows explicit spec rules. Examples resolve omissions only consistently
  with those rules; internal consistency does not establish author intent.
  Record contradictions, justify interpretations of conflicting rules, and
  document and test deviations. Documentation does not make a deviation
  conformant. Record spec gaps in the docstring; never define away invalid
  operations.
- Provides `__main__` calling `run(data, IO())`; A Painter Ant, B-tapemark
  and EGL receive whole source.

The interpreter module docstring is `describe().spec`. Use `Syntax:` and
`Execution:` when each needs its own section, or `Syntax and execution:`
when they read better together. Use `Commands:` for a separate command table
where it helps. Follow with applicable `Input/output:`, `Errors:`, and
`Decisions:` sections. Name public exceptions in `Errors:`. Each needs a
`[[spec_triggers]]` program and expected exception in `tests/cases.toml`.
Convention and trigger tests check these. Public API Google `Raises:`
sections are checked too.

Generator docstrings use prose, then `Size:`, `Raises:`, `Decisions:`.
`Size:` needs a measured anchor in the exact machine-read form
`n=10 random 1847: 1,118 chars` or `n=16 and: 1,443,471 chars`.
Store figures in `language.toml` evidence; `just docs` renders their docstring
views. Tests independently regenerate emitted programs and check the figures. Declare `GeneratorCapError` wherever generation may refuse a table,
as `[[evidence.raises]]` with a raising `table` or an `untriggerable` reason;
`just docs` renders the `Raises:` entry. Do not duplicate docstring figures
elsewhere in the generator; helper-specific figures belong beside the helper.

## What makes a generator optimization worth shipping

Generators guarantee their Scaling class in [proofs](proofs/index.md), not
their constant. Apply the canonical set or explain why it does not apply:
ignored inputs (`essential_inputs`, `read_at`), constant subtrees
(`constant_span_test`), repeated subtrees (`subtree_ids`). Canonical rules
ship at any saving unless inapplicable or larger on average for their target
at the largest measured arity; cite that measurement. Minimal spelling
(no redundant grouping or trailing no-op) also needs no percentage gate.

Shared analyses return decision layers/DAGs, `AffineForm` and `WeightedLookup`.
Analysis stays O(T); target emitters own reads, labels, layout and candidate
selection.

Size counts characters. Packed literals may carry at most 8 bits per
character or grid cell; code points above U+00FF merely hide wider UTF-8.

For each new or revised optimization, record added construction paths and
state in its ablation record and explain why each is necessary. Remove
superseded paths and state. Numerical qualification does not excuse
avoidable complexity.

Other size optimizations must meet all these rules:

- **Saving:** at least 10% by geometric mean over the 12 `benchmark` tables of
  `scripts/plain_audit.py` at n=8, 10 and 12, and at least two of the 12
  shorter; or at least 10% by geometric mean over its random tables (48 at n=8,
  12 at 10, three at 12 and 14) at whichever of those sizes saves most. Most
  tables look random, but only one of the 12 is, so a denser encoding of any
  table barely moves their mean, and it may pay only past n=12. Score before
  building; never edit either list to suit a change.
- **Speed comes second:** an optimization that misses both still counts if
  it makes none of the 36 programs longer, cuts their steps to the answer (the
  halt, or the repeat a non-halting answer is decided by) by at least
  10% by geometric mean, and at least two of the 12 tables run in fewer steps.
  Generation time never counts.
- **Kept only while it pays:** each optimization, switched off alone, has to
  clear one of the three, the canonical set apart. Two that cover for each other
  both fail: drop one and price the other again. One that fails all three stays
  if switching it off alone makes a program over 5% longer at any n from 5 to
  12 among the 12 tables, both constants and four ignored-input tables
  (`guard` in `scripts/plain_audit.py`), and the guard set's geomean, on over
  off, is below 1: a route that hurts the guard set more than it helps goes.
  Formatting for readability is not an
  optimization.
- **No exceptions by name:** no optimization or language is let off by a
  ruling. A rule that gives a wrong verdict is changed for every language.
- **Listed:** the package's `tests/plain.py` holds the simplest program and
  names every optimization in `ROUTES`; with all of them off the generator
  writes that program, character for character.
- **Metric:** the unit of the language's `[resource_evidence.scaling]`:
  characters, or cells for rows × longest row. Every 2D text language counts
  cells (raster ones pixels or codels), and its defaults race by `grid_rank`. Cite evidence beside the code
  or through its ablation record.
- **Scaling:** no size-class breaks. Keep an old candidate only if the new
  build alone would leave the class. A fallback that only saves scattered
  tables a few characters must itself clear the gate.
- **Execution:** run every table exhaustively through n=3 and sample n=4..6.
  Pin the n=3 totals before and after; update `just sizes` when its baseline
  changes.
- **Construction:** follow [Boolean-generator conventions](limitations.md):
  input-order reads and template runs, one uniform `(zero, one)` fill pair,
  at most four named reorder candidates, no open-ended search ([Code shape](#code-shape)),
  O(T) size and generation
  (`tests/proofs/deep/linearity.py`). Interpreter leniency, truncated keywords
  and missing operands cannot buy size savings.

Choose by size, then steps; bound each piece's upside before choosing it.

## Code shape

- Prefer a named rule to a frozen table, and either to search. A searched
  table stays only if no rule reproduces it; its comment names the search
  ([search policy](limitations.md#searches)).
- A generator may try candidates only from a list fixed in advance, or by a
  standard bounded method such as first fit, and must always finish or fall back
  to another route. No search without a fixed end, over programs, or by random
  tuning. A short list probably has a rule: each one is a
  [roadmap](roadmap.md#searches-to-replace-with-rules) item.
- Keep one path per semantics. A parallel fast/plain path needs a reader
  the other cannot serve.
- A race, candidate or arity branch cites its measured saving at its largest
  arity, jointly with siblings, and meets the optimization gate.
- Indexes, caches and batches need timings at three sizes; replacements
  must preserve growth rate.
- Derive state rather than storing redundant fields. Beyond three fields,
  use a NamedTuple instead of a repeatedly unpacked positional tuple.
  Measure constructor overhead with `just tracediff <language> --speed`;
  a justified type alias may avoid a regression (Piet measured 11%).
- Docstrings teach syntax, a step, halt/output and spec decisions;
  implementation notes sit beside the code.
- Above the complexity cap, split dispatch by spec sections, not `noqa`.
  Commands absent from the corpus need dedicated checks. Existing
  `C901_EXCUSED` counts may only decrease; lower them in the same commit
  when removing an excuse.
- Keep validators and debugger views beside the step, outside it.
- New CLI flags need a shell workflow; API parity alone is insufficient.

## Checklist

1. `just new-language "Name" --category <category>` (`--interpreter-only`
   requires fame admission) creates stubs and records
   `[curation] unassessed = true` in `language.toml`. Replace placeholders using
   the [interpreter conventions](#interpreter-conventions) and
   [Boolean I/O contract](#the-boolean-io-contract).
2. Repeat `just check-language "Name"` until no integration is missing.
   It names files and entries: registry, exports, contract, example, width
   policy, VM samples (derived for generators), curation and proof ledger.
   Registry tests enforce the same checklist. It also runs local tests, the
   committed example, generator shape and ledger fold checks, and lists
   regenerated files.
   `[semantic_evidence]` names owned pytest nodes and their interpreter contract.
   Derive expectations independently of production helpers and generators;
   retain unresolved readings in the contract’s Decisions. Admission runs
   clean and faulted copies in fresh processes, requiring executed assertions
   to detect an injected output byte (60 s total). Use `kind = "model"` for
   independent models; `"examples"` records bounded literal/arithmetic checks
   while model coverage remains open. Purity and snapshot gates still apply.
   `oldid` in `tests/cases.toml` is the wiki revision the interpreter was last
   checked against.
   Optional published examples belong in `tests/cases.toml` as `[[examples]]`
   with stated output (schema: `tests/interpreters/test_published_programs.py`).
   Bound potentially looping programs with `ExecutionLimits(max_steps=10_000)` or
   `ExecutionLimits(execution_timeout=5)`.
3. Use `just benchmark "Name" TABLE` to measure size and commands for a
   table and `just bounds "Name"` to collect resource bounds and witnesses.
   A bound in the ledger is a growth class, its unit and its evidence
   ([proofs](proofs/index.md)), never an exact, best or average figure.
   A figure about generated output, in docs or comments, is pinned by a
   test, derived in a proof, or dated as a measurement ("0.84 at n=12,
   2026-12-26"); one that is none of these goes stale silently.
4. A first implementation (no outside interpreter) gets a blind
   reimplementation: a clean-room interpreter written from the wiki page
   alone, diffed over the generated corpus with live controls. Fix a
   generator form the page does not license; state a reading the page leaves
   open in the Decisions, or fence it in [limitations](limitations.md) with
   its evidence. Record `[audits] blind_reimplementation = <date>`.
5. `just finish-language "Name"` regenerates examples, docs and size baseline,
   runs the whole-tree `--full` gate, then CI-only checks. Quick tests alone
   do not qualify. Run this minutes-long check in the background; it reruns
   failures alone and identifies load-only failures. Missing checklist items
   are reported and fail the run, but do not prevent the gate from running.

Keep language facts in their package: `LANGUAGE`, interpreter and own tests
(`test_<id>.py`, `test_boolean_<id>.py`, `test_integration_<id>.py` for
interpreter, generator and API/CLI/VM/debugger respectively). Shared tests
must not key facts by language name; use `Language` metadata or local tests.
`tests/api/test_language_coupling.py` rejects name lists, id branches and
prose comparisons that state another language's facts.

Comment cohorts may declare `# language-owners: ["Name", "Other"]`; removing
an owner requires deleting the contiguous block. Keep shared invariants outside it.
Language-specific Markdown uses canonical-name bullets and indented continuations.

Remove a language manually: delete its package, owned tests and fixtures,
then remove references and unused helpers. Regenerate examples and docs and
run `just test-full`. Brainfuck is the shared reference language and must stay.

### The Boolean I/O contract

Generated programs follow `LANGUAGE`'s `BooleanContract`: by default, one
`0`/`1` line per input and a printed bit. Read all n inputs in order, even
for constant or ignored-input tables. `input_shape="char_stream"` uses bare
characters and also covers byte-packed stdin: each bit is byte `'0'` (0x30)
or `'1'` (0x31). A low-bit-first reader must consume the other seven bits
before the next input (Boolfuck packs bits into bytes). `answer_mode`
covers state-dump and termination answers.

Contract tests must check answers and consumption together, including asymmetric
rows that expose input permutations. Fixed-frame readers leave a following record
untouched. Caballo, Clockwise, Lorry, SendStuff, Sonata and Suffolk
receive one record when run as artifacts with an input arity. The runtime
uses the Boolean input encoding to bound the read. Source alone keeps its
native input behavior. EOF probes are limited to one.
Crashes and timeouts are failures, never answers; divergence requires a proof
such as a repeated state.
Saved text, compressed source and PNGs execute independently of generator caches.
Width, wrapping and balancing preserve answers and input consumption.

Exercise constants, ignored inputs and every construction switch on both sides,
including the supported arity boundary. Keep expensive boundary witnesses in
language-owned tests; shared small-input checks do not establish their coverage.
Name their tables in `[construction_boundaries]`. Use `benchmark = true` for
tables also pinned by the default source-size sweep. Otherwise name the owned
pytest node in `test`. Run `uv run python -m checks.check_construction_witnesses`
to verify that every declared test executes and uses its tables.
