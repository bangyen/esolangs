# Changelog

Breaking changes are listed first. Before 2.0 a minor release may break the
public API; see [the compatibility policy](usage.md#compatibility).
Releases before 0.10.0 are described on the
[GitHub releases page](https://github.com/bangyen/esolangs/releases).

## 2.10.0

- Add `cheeseburger`, `im a queue`, `Jumpless Language` and `Vertical bar`, and
  readmit `ZTOALC L`, each with a Boolean generator.
- **Interpreter changes.** `Markont` needs whitespace between two words or
  numbers in a row, so `BUY1A` is no longer read as `BUY 1 A`. Generated
  `kxgxyo` programs read their inputs as the characters `0` and `1`, not as
  bytes 0 and 1.
- **Layout fixes.** A balanced program or one with a `width` that comes out no
  narrower than the default is no longer returned in its place. Every program at
  one width takes the same pair of inputs, so `Minsky Swap` with a `width` puts
  one instruction on a line, which is longer.
- Shrink generated programs on a random 12-input table at least 2x in 14
  languages: `OwO` 4.9x, `Vines` 4.2x, `Markont` 3.7x, `REFRACTRAN` 3.5x,
  `Bitwise Cyclic Tag` 2.8x, `Emblema` 2.5x, `Back` 2.5x, `2D-Reverse` 2.4x,
  `1 + i` 2.2x, `Bleh` 2.2x, `Caballo` 2.2x, `Collatz Multiverse` 2.1x,
  `Shakespeare` 2.1x, and `Minsky Swap` 2.1x.
- Shrink 45 more by 1.1x to 2x: `moar cheese :3`, `Backstroke`, `Circlefuck`,
  `BFStack`, `Yayimhere-like esolang II`,
  `!dragon!eater!67!loves!eating!children!`, `Subleq`, `Bitdeque`, `_@/"`,
  `Stisp`, `Piet`, `Smallfuck`, `Clockwise`, `Line`, `Lorry`, `BrainIf`,
  `1-866-025-4037`, `LaserFuck`, `A Painter Ant`, `Container`, `Qrain`,
  `FRACTRAN`, `StackFlow`, `Forbin`, `Monotonic Boolfuck`, `Trml`, `COD`,
  `ROTfuck`, `kxgxyo`, `B-tapemark`, `Eval`, `INTERCAL`, `CreativeScript v2`,
  `Chicken`, `Tubes`, `bit~`, `SLOW ACV MAMMALIAN`, `Blindfolded Arithmetic`,
  `Quassaunt`, `6-5`, `Bifunge`, `Dimensional`, `brainfuck`,
  `Algebraic Programming Language`, and `EGL`.
- **Some programs are longer.** Generators lost the optimizations that saved
  under 10%, so random 12-input tables grow in `IEBEL` (18%), `Combientièm`
  (9%), `Inject` and `Nandypants` (7%), `S*bleq` (6%), and `Bruijndejx` and
  `Suffolk` (5%). Small or sparse tables can grow in languages that shrank.
- **Slower programs.** Some smaller programs run more commands, among them
  `LaserFuck`, `Markont` and `Line`.
- Faster `Markont`, `COD`, `Container`, `Fargo`, `Thue`, `Underload` and `Trml`
  interpreters.

## 2.9.1

- **Generator fix.** `LaserFuck` programs for some tables of ten or more
  inputs, those whose neighbouring blocks of rows differ by at most a step,
  never halted.

## 2.9.0

- Add `Vines` and `Would you rather read IRC logs while dying in a trench or
  die in a trench while reading IRC logs?`, and readmit `Backstroke` and
  `COD`, each with a Boolean generator.
- **Interpreter fix.** `Qrain` reads nothing at end of input, as its page
  now says; it used to read byte 0.
- Shrink generated programs on a random 12-input table at least 2x in 39
  languages: `Circuit Diagram` 38.1x, `Taglate` 15.5x, `Hot` 13.4x, `Pilas`
  8.9x, `B-tapemark` 8.6x, `Line` 8.4x, `Unlambda` 7.6x, `Underload` 6.2x,
  `Kiss` 6.1x, `SendStuff` 5.8x, `Combientièm` 5.6x, `Inject` 5.0x, `kxgxyo`
  4.8x, `Boolfuck` 4.1x, `StackFlow` 4.0x, `Retrograde` 3.8x, `Very logical
  esolang` 3.6x, `brainfuck` 3.5x, `LaserFuck` 3.4x, `Painfuck` 3.3x,
  `artppeice` 3.2x, `6-5` 3.2x, `Tubes` 3.0x, `Dimensional` 2.9x,
  `Circlefuck` 2.9x, `Trml` 2.8x, `A Painter Ant` 2.8x, `Yayimhere-like
  esolang II` 2.8x, `oBrainfuck` 2.7x, `2D-Reverse` 2.6x, `Bifunge` 2.5x,
  `1-866-025-4037` 2.5x, `Nybbleist` 2.4x, `Back` 2.4x, `BFStack` 2.3x,
  `SLOW ACV MAMMALIAN` 2.3x, `IEBEL` 2.1x, `Caballo` 2.1x, and `Piet` 2.0x.
- Shrink 27 more by 1.2x to 2x: `!dragon!eater!67!loves!eating!children!`,
  `Qrain`, `_@/"`, `Markont`, `Smallfuck`, `Bruijndejx`, `moar cheese :3`,
  `///`, `Monotonic Boolfuck`, `ROTfuck`, `Suffolk`, `Thue`, `Sonata`, `3x`,
  `Collatz Multiverse`, `Eval`, `Emblema`, `Quassaunt`, `REFRACTRAN`, `EGL`,
  `1 + i`, `FALSE`, `Algebraic Programming Language`, `Lorry`, `bit~`,
  `Clockwise`, and `Malbolge`. From 16 inputs, `Fargo` 1.40x, `Subleq`
  1.22x, and `S*bleq` 1.20x.
- **Slower programs.** Some smaller programs run more commands, `brainfuck`,
  `IEBEL`, `Lorry` and `Combientièm` most of all.
- `SendStuff` programs read their inputs as one record.
- Faster `Circuit Diagram` interpreter on large programs.
- **Ledger corrections.** Fix resource bounds that some table exceeded, and
  mark more of them exact.
- **Proofs.** Classify all 105 languages: 88 are Turing complete, each with
  a compiler that runs, and 17 are weaker.

## 2.8.1

- **Fixes.** `B-tapemark`'s workspace bound understated its worst row
  (85,990 bits at `n=10` against 85,974), and its step bound missed the
  constant-half layout (912 commands at `n=7` against 762); both now
  equal the measured worst case.
- **Ledger corrections.** `Markont`'s workspace bound has been false from
  `n=7` since 2.8.0 (184 bits against 103); its workspace and execution
  claims now hold through `n=6` only. Ten `worst` claims no table attains
  one arity past their ledgers now read `at most`: `///`, `1 + i`,
  `Shakespeare`, `Minsky Swap`, `Chicken`, `Dimensional` (two), `Nybbleist`,
  `Piet`, and `Super SNUSP`.
- Shrink generated programs on random tables: `Quassaunt` 4.73x (`n=12`),
  `B-tapemark` 2.91x (`n=14`), `Piet` 2.40x in codels (`n=12`), `Lorry`
  2.39x (`n=12`), `!dragon!eater!67!loves!eating!children!` 2.23x (`n=12`),
  `OwO` 1.66x (`n=14`), `SLOW ACV MAMMALIAN` 1.66x (`n=12`), `LaserFuck`
  1.43x (`n=12`), `StackFlow` 1.28x (`n=12`), `Collatz Multiverse` 1.23x
  (`n=16`), and `Back` 1.22x (`n=12`).
- `Subleq`, `S*bleq`, and `Whitespace` programs run in `poly n` steps;
  `Subleq` and `S*bleq` also shrink 1.11x and 1.09x (`n=12`).
- Faster interpreters on large programs: `Sonata`, `B-tapemark`, `Super
  SNUSP`, `Shakespeare`, `CreativeScript v2`, `Q-BAL`, `Blindfolded
  Arithmetic`, and `Line`.

## 2.8.0

- Add `_@/"` and `OwO`, each with a Boolean generator.
- **Interpreter fixes.** `kxgxyo` stops at its first repeat and ends tokens
  at `#`; `Flipscript` truncates remainders; `Fish` jumps to negative columns
  and counts its stack in O(1); `Painfuck` retests `v` on enclosing repeats
  and keeps the leftmost `q`; `Artppeice` halts renames onto a taken name;
  `Fargo` evaluates conditional bodies as expressions; `dragon eater` skips
  unknown commands; `FALSE` uses a linked frame stack; `Underload` snapshots
  unrun text; `Container` prints nothing on `PRINT` with `OUT` undeclared.
- Shrink generated programs on random tables: `Yayimhere-like esolang II`
  11x (`n=12`), `Bifunge` 5.97x (`n=12`), `///` 4.5x (`n=14`), `Monotonic
  Boolfuck` 4.2x (`n=12`), `Line` 2.62x + 1.36x (`n=8`), `Markont` 2.26x
  (`n=16`), `SLOW ACV MAMMALIAN` 1.84x (`n=12`), `Shakespeare` 1.68x (`n=16`),
  `Unlambda` 1.59x (`n=12`), and `Clockwise` 1.55x (`n=12`).
- Linear-time generation in eleven languages, faster 16-input runs, and
  closed execution, workspace, and `Bifunge`/`Markont`/`Monotonic Boolfuck`
  scaling `at-most` cells (fixing `Unlambda`'s bound to `13T + 35n - 9`).

## 2.7.1

- **Correctness fix.** Five generators in 2.7.0 could emit programs with
  wrong answers; regenerate programs saved from it:
  - Algebraic Programming Language, when an ignored input follows an
    essential one.
  - bit~, on 206 of the 65,536 four-input tables.
  - Whitespace and CreativeScript v2, on some tables with a long run of
    ones between runs of zeros.
  - Unsquare, on some large tables with few distinct subtables (found at
    14 inputs).
- Shrink generated programs on a random 8-input table: Quassaunt 71%,
  Yayimhere-like esolang II 70%, Line 39%, LaserFuck 34%, Bifunge 33%,
  Lorry 19%, Circuit Diagram 17%, Markont 12%, and Clockwise, Unlambda,
  Monotonic Boolfuck and Shakespeare 3-8%.
- `balance=True` gives StackFlow a 22% smaller side on a random 12-input
  table.
- Speed up EGL on large programs (15x a row at 14 inputs) and loading
  Line images (19x at nine inputs).

## 2.7.0

### Breaking changes in 2.7.0

- **Curation.** Remove Alight, BracketOnly, Forþ, Freestajlo,
  Grapheme, HQ9+ with headers, Modulous, Onecode (Fergusq) and
  Parenthesys: their pages model conventional variables, arithmetic and
  control flow.

### Other changes

- Add 1-866-025-4037, 2D-Reverse, Combientièm, Emblema, Lorry, Markont,
  StackFlow, Very logical esolang and Yayimhere-like esolang II, each with
  a Boolean generator; readmit CreativeScript v2, Forbin, IEBEL and Minsky
  Swap.
- Shrink generated programs on a random 8-input table in 26 languages,
  among them REFRACTRAN 77%, 3x 76%, Algebraic Programming Language 76%,
  Flipscript 72%, Painfuck 71%, Pilas 66%, INTERCAL 62% and Bleh 60%.
- Fold tables with a constant half or quarter in more generators,
  including artppeice, B-tapemark, Chicken, Circlefuck, Lorry, moar cheese
  :3, oBrainfuck and ROTfuck (Lorry: a zero half at 16 inputs is 0.50x a
  random table).

## 2.6.0

### Breaking changes in 2.6.0

- **Curation.** Remove AddSubJump, Aprknia, ArrowQueue,
  Ascenic, Balik, Bytemap, Codesick, Crement, CV(N)(C), Fackward,
  Flowchart, GridScript, Home Row, Movesum, NOR machine, NQ, Object
  disoriented, Pointless, Rubic, SStack, Streetcode, and thisthat: their
  generated answers rested on readings their pages leave unsettled.

### Other changes

- **Correctness fix.** Befunge's stack holds 32-bit values on every host,
  as Befunge-93 specifies; values outside -2**31..2**31-1 raise a range
  error where macOS and Linux used to allow 64 bits.
- Add `!dragon!eater!67!loves!eating!children!`, Globe, kxgxyo and Turing
  Code, each with a Boolean generator.
- Shrink generated programs: Cyclic tag 35% at arity 8; Trml, ///, Thue,
  Sonata and Stisp emit one rule per row on small tables (20-65% at
  arity 3).
- Deeply nested programs no longer hit Python's recursion limit in
  INTERCAL, Freestajlo, Alight, Stisp, Bruijndejx, SendStuff, Caballo,
  Dimensional, Super SNUSP and HQ9+.
- Speed up Cyclic tag, 3x, Forþ, BFStack, Underload, Unsquare, Fish,
  FALSE, Super SNUSP, Collatz Multiverse, ROTfuck, Back, 6-5, Suffolk,
  Smallfuck, Pilas, Clockwise, Taglate, Modulous, Slashes, Piet and
  Mammalian on long runs.

## 2.5.0

### Breaking changes in 2.5.0

- **Minor-release exception.** `run` returns an
  `ExecutionOutcome` instead of raising; call `.unwrap()` for the old
  result or error. `execute` is removed. `PreparedProgram.run` matches.
- **Minor-release exception.** Remove `evaluate`,
  `instantiate`, `from_file`, `to_file`, `to_json`, `from_json`, `Catalog`
  and `LanguageDeclaration` from the package. Use `artifact.evaluate(bits)`
  or `artifact.bind(bits)`, `Language(name).instantiate`,
  `esolangs.serialization` and `esolangs.registry`.
- **Minor-release exception.** `Language.evaluate` and the
  language argument to row evaluation are removed. Planning returns
  `Ready` or `Unsupported` from `esolangs.planning`.

### Other changes

- `Language(name, dialect=settings)` and `catalog.bind` set dialect
  defaults; an artifact's retained choices override them. Copied
  artifacts keep their owning catalog.
- Malbolge generates every seventeen-input truth table.
- Shrink generated programs on large tables: BracketOnly about 54%,
  Bifunge about 39%, Nybbleist up to 74%, Onecode and moar cheese :3 up to
  72% and 49%, Bytemap 24-72% from arity 7. Sonata emits one rule per row
  through three inputs. Tubes, Trml, Q-BAL, GridScript and FALSE shrink
  parity or small tables. GridScript, Tubes, Bytemap and Bruijndejx drop
  tricks that saved under the audit bar.
- Speed up the Brainfuck, Whitespace, Line and Piet interpreters.
- Unary no longer treats a failed write as end of input.

## 2.4.0

### Breaking changes in 2.4.0

- **Minor-release exception.** `DialectSettings` requires a
  positional schema. `LanguageInfo` requires `well_known`.
  `TemplateArtifact` and `TemplateBindings.fill` require explicit `spans`.
- Older pickles with legacy catalog, template, or compressed
  text state no longer load. Portable template records require spans,
  saved integer settings require tagged hexadecimal values, and PNG source
  tags require the `language`, `settings`, and `scale` keys.
- **Curation.** Remove ABCDirection, BASICER, Basicfuck, Between,
  CARP, CreativeScript v2, DINAC, Dig, Forbin, Help., IEBEL, Interprogck8,
  lol waht i cant edit talk pages, Minsky Swap, NB, Packlang, Qoibl, RAM0,
  SwitchCase, and What!?.

### Other changes

- Add Trml with a source-bound Boolean generator.
- List well-known languages first and expose that classification in
  `LanguageInfo`.
- Frame generated Boolean input to one record for Caballo, Clockwise,
  Codesick, NOR machine, Sonata, and Suffolk, including on reused streams.
- Derive Malbolge dispatch tables, stub seeds, and continuation placement
  from the machine's encoding and trit constraints.
- Correct native Boolean output for several generators, including BFStack,
  Bifunge, BrainIf, Codesick, GridScript, and Mammalian, and add a Bytemap
  fallback for tables beyond the page-header limit.

## 2.3.0

- Add artppeice, Bruijndejx, Bytemap, Flipscript, GridScript,
  moar cheese :3, oBrainfuck, Q-BAL, and Tubes.
- The truth-table harness rejects a loaded artifact whose retained input
  arity differs from the table's before running any row.
- Painfuck stores its tape sparsely, so a long repeated move no longer
  exhausts memory.
- The debugger shows cell values for Movesum, Help., BracketOnly and
  Onecode (Fergusq), and accepts an empty-tuple instruction breakpoint.
- Gzip exports keep the same bytes on Python 3.15, whose default
  compression level changed.
- PNG export reports an invalid RGB shape or pixel as a program error.
- Malbolge's input-cap refusal explains its conditional arity.
- Retained artifact ownership keeps accents and meaningful punctuation
  distinct.
- Replayed input rejections keep their cause, and the CLI's malformed
  UTF-8 offset counts already decoded input.

## 2.2.0

- **Compatibility:** Historical artifact pickle payloads that rely on removed
  reconstruction helpers no longer load. Export them to portable JSON with
  a version that can still read them before upgrading.
- Add Bifunge, BracketOnly, Help., Onecode (Fergusq), NB, and Nybbleist.
- Resolve unambiguous display-name slugs in public language lookup.
- Retain template layout widths and verify balanced and wrapped layouts when
  loading portable templates.
- Apply deadlines during source acquisition and preparation, including
  UTF-8 decoding and gzip decompression.
- Preserve buffered input, accepted output, and fault evidence across
  interpreter retries and isolated execution.

## 2.1.0

### Breaking changes in 2.1.0

- The registry's declaration class is `LanguageDeclaration`,
  not a second `Language`; `esolangs` exports it for `Catalog` and
  `Catalog.with_language`. Its optional fields are keyword-only.
- `esolangs run --timeout` is `--execution-timeout`, the
  `ExecutionLimits` field it sets. `--total-timeout` and
  `--preparation-timeout` are new.
- Optional fields are keyword-only in `ProgramArtifact`
  (`settings`, `scale`, `input_arity`), `TemplateArtifact` (`settings`),
  `TemplateBindings` (`char`, `setters`), `ExecutionResult` (`completion`,
  `steps`), `ExecutionOutcome` (`error`) and `BooleanEvaluation`
  (`termination`).
- `Debugger.run` takes `limits=ExecutionLimits(...)` in place
  of `max_steps` and `timeout`, and returns `"execution_timeout"`, not
  `"timeout"`. It honours `max_steps` and `execution_timeout` and refuses
  the limits that need a worker.
- `BooleanEvaluation.bit` is `.answer`, as in `read_answer`.
- `PreparedProgram` no longer takes the interpreter module as
  a constructor argument.
- `generate`'s `scale` defaults to `None`, as `run`'s does;
  `scale=1` still means native output.
- `max_steps` running out raises `ExecutionCapError`, not
  `ExecutionTimeoutError`, so it is no longer a `TimeoutError`.
  `ExecutionTimeoutError` now means a deadline elapsed. Catch
  `ExecutionBudgetError` for either.
- `ExecutionCapError` is no longer an `InterpreterLimitError`,
  which now means only the interpreter's own limits. `max_output` and
  `max_memory` need `except ExecutionCapError`.
- The `esolangs encode` command is `esolangs encode-inputs`,
  as the API's `encode_inputs` is.
- `LanguageInfo.examples` is a tuple, not a list.
- `ExecutionLimits` and `TextLimits` take keyword arguments
  only.
- `ExecutionResult` and `BooleanEvaluation` are frozen
  dataclasses, not tuples: no unpacking, indexing or `_replace`; use the
  field names and `dataclasses.replace`.
- `CompressedText.save` is `CompressedText.to_file`.
- `DialectSettings.options()` takes no language argument.
- `bound` is never `"timeout"`: the value is gone from its
  type, and a bare `ExecutionTimeoutError` defaults to `"total_timeout"`.
- `run`, `Language.run` and `PreparedProgram.run` take
  `limits=ExecutionLimits(...)`, as `execute` and `evaluate` do, in place of
  `timeout`, `max_steps`, `max_output` and `max_memory`. `timeout=t` is
  `ExecutionLimits(execution_timeout=t)`, and its `bound` is
  `"execution_timeout"`, not `"timeout"`.
- `describe` returns a frozen `LanguageInfo` dataclass, not a
  dict: `describe(name).answer_mode`. `dataclasses.asdict` gives the record
  `describe --json` prints, which is unchanged.
- `save_program` is `to_file`, `dump_program` is `to_json` and
  `load_program` is `from_json`, beside `from_file` and `from_source`.
- `esolangs run` exits 124, not 1, when `--max-output` or
  `--max-memory` runs out, as it does for `--timeout` and `--max-steps`.
  A worker killed before it reports the memory cap still exits 1.

### Other changes

- `DialectSchema` is exported, so `DialectSettings(schema, ...)` can be built
  from the public surface.
- Every `Language` method but `settings` is also a module-level function
  taking the language first: `evaluate`, `execute`, `prepare`, `from_file`
  and `from_source` are new. `Language` gains `make_vm` and `make_debugger`,
  and `PreparedProgram` gains `make_debugger`.
- `to_file` takes `settings=`, recorded in PNG metadata.
- `max_output` and `max_memory` raise `ExecutionCapError`, with `bound`
  naming the cap. It shares the new
  base `ExecutionBudgetError` with `ExecutionTimeoutError`, and
  `ExecutionOutcome.bound` now names every caller-set budget.
- `run(max_output=...)` and `run(max_memory=...)` select isolation, as
  `ExecutionLimits` does, instead of raising `ArgumentError` without
  `isolated=True`; `--max-output` and `--max-memory` imply `--isolated`.
- `esolangs generate` notes on stderr that an unfilled template needs
  `--bits`, and `esolangs run` notes a template language's unfilled slot
  character in its source; both still exit 0.
- `list --json --details` reports `input_shape` as `"template"` for template
  languages, the value `--input-shape` filters on; `describe` is unchanged.
- The CLI timeout hint names the flag to raise (`--timeout` or
  `--max-steps`); `generate --plain` notes it has no effect on a raster.
- `load_program` given non-JSON points to `Language.from_file`;
  `read_answer` given an `ExecutionResult` says to pass `.output`; Unary's
  cap error says which tables fit.

## 2.0.0

- **Breaking:** `generate`, `instantiate` and `load_program` return explicit
  program/template artifacts. Use `.source` for native code; retain the artifact
  when binding inputs or executing to preserve provenance and dialect settings.
- **Breaking:** `run` returns `ExecutionResult`; use `.output` for printed text.
- **Breaking:** Unfilled templates require explicit bindings and cannot execute.
  Tagged-string wrappers, inferred bindings and temporary compatibility aliases
  are removed. Fill a template with `template.fill(bits)` or `instantiate`.
  Use `dump_program` to save dialect settings and template bindings.
- **Breaking:** Portable template records require `spans`, so template JSON
  written by 1.x no longer loads; regenerate it. Gzip records require `limits`
  (which may be null); unknown PNG metadata versions are rejected. Other
  version-1 JSON, PNG and native source files written by 1.x still load.
- **Breaking:** Strings passed to `run` are literal source. Pass a `Path` or
  use `Language.from_file(path)` to load a file. Both preserve decoded text,
  including line endings. `save_program` preserves text by default too.
  Pass `normalize=True` to `from_file` for native newline handling or to
  `save_program` to append a native terminator where permitted. The CLI
  selects native file handling.
- **Breaking:** A timed `run` uses a worker instead of a Unix signal, including
  when combined with a step bound; it works from worker threads and pays worker
  startup on each call. Use `max_steps` alone for an in-process bound.
  `run(timeout=)` (and `Language.run`, `PreparedProgram.run`) budgets
  execution, as `ExecutionLimits.execution_timeout` does; with `isolated=True`
  it used to bound the whole call. It still bounds reading the program and
  stdin, but not worker startup. Without a total deadline, a worker gets 30
  seconds plus the execution budget, reported as `bound="total_timeout"`.
- **Breaking:** Construct dialect overrides with `Language(name).settings(...)`;
  settings are immutable and validated against that language's schema. A
  generated artifact retains its settings, defaults included; explicit
  settings may add a choice it does not retain, but contradicting a retained
  one raises `ProgramError`.
- **Breaking:** `save_program` takes the language first, as every other
  operation does, and refuses another language's artifact;
  `Language.save_program` binds it. Raw Whitespace text saved with
  `normalize=True` no longer gains a trailing newline.  It now loads bytes, paths and streams as `run` and `dump_program` do.
- **Breaking:** A bit count that does not match a template's inputs raises
  `ArgumentError` from `instantiate` and `fill`, as it does from `evaluate`;
  it was `TemplateError`. `Language(5)` raises `ArgumentError`, not
  `UnknownLanguageError`. `save_program` refuses an unfilled template: its
  native file would run with the placeholders. `read-answer` exits 1 when the
  output holds no readable answer.
- **Breaking:** `describe()` drops `proof_status` and `list` drops
  `--proof-status`: the category is proof bookkeeping (109 of 114
  generators read `linear`), and ledger changes should not change the API.
  `generator_scaling` keeps the statement itself.
- **Breaking:** `describe()`'s `shape` key is `generator_shape`, beside the
  other `generator_*` facts; `list --json --details` follows.
- **Breaking:** Raw `Raster` and `CompressedText` payloads no longer carry
  language, dialect or scale metadata; retain their enclosing artifact.
- **Breaking:** Whitespace numeric input reads one whole line, as the
  reference `getLine` does; a blank line, several values or trailing text
  raise `ArgumentError`. Whitespace character output emits Unicode code points
  (0..0x10FFFF) instead of a byte, and Super SNUSP's emits the cell modulo 256.
- Add immutable `Catalog` scopes through `catalog=` and `Language` bindings.
  Subprocess isolation requires runtime declarations matching the installed
  catalog; native and cooperative execution use the supplied declarations.
- Add `Language.prepare(...)` returning `PreparedProgram` for repeated native
  runs or VM construction, with fresh IO, machine state and randomness per call.
  Source decoding is shared; parsing remains language-owned.
- Use `Language.execute` or `PreparedProgram.execute` for an
  `ExecutionOutcome` that retains the original error and any partial
  observation. `ExecutionLimits.execution_timeout` budgets acquisition and
  execution.
  `total_timeout` includes acquisition and worker startup. Bounded runs
  and the debugger share execution control.
- Add `Language.evaluate(artifact, bits)`, returning `BooleanEvaluation`: the
  answer bit with its execution evidence. Add `Language.from_source`.
- Every `EsolangError` carries `observation`, the `ExecutionResult` up to the
  failure where one exists.
- `make_vm` and `make_debugger` accept `seed=`; `Debugger.observation` returns
  the `ExecutionResult` so far.
- Add `run --max-steps N` to the CLI; exit status 124 now means the time or
  step budget ran out.
- Add optional gzip text export through `save_program(..., gzip=True)` and
  `generate --gzip`. Raster exports retain PNG; compressed bytes do not redefine
  expanded program size or workspace accounting.
- Standalone text interpreter entry points also accept gzip with their original
  newline handling.
- Fix generated programs:
  - Befunge programs at widths 10-11 compute every row of eight-input tables.
  - SLOW ACV MAMMALIAN programs no longer loop forever on some eight-input
    rows.
  - Bleh programs reject missing input instead of printing a valid-looking
    answer, and no longer emit a duplicate `main`.
  - REFRACTRAN and Circuit Diagram meet their strict balanced-growth
    construction.
- DINAC keeps a variable's declared type across `snuval` assignments; later
  same-type assignments and input no longer raise `HaltError`.
- Preserve large numeric inputs and deep cycle evidence across execution modes.
- Correct missing native completion-phase accounting in affected languages.
- Tighten worker, snapshot and persistence validation.
- `read-answer` accepts an answer that is a single space; an unknown language
  in `--set` exits 2 instead of reporting an internal error.
- Generated programs change:
  - Basicfuck programs are up to 51% smaller for some tables.
  - Blindfolded Arithmetic programs are 6 characters smaller (1-5%).
  - Bleh programs are 20 characters larger (2-29%), for the input check.

## 1.6.0

- **Breaking:** Remove Minifuck. Pin `esolangs==1.5.1` to generate or run
  Minifuck programs.
- Add NQ, REFRACTRAN and Retrograde (117 languages).
- Add `save_program(program, path)` for native text, PNG and gzip files.

## 1.5.1

- Add Basicfuck, Between, DINAC, Monotonic Boolfuck, Movesum, Nandypants
  and Qrain (115 languages).

## 1.5.0

- **Breaking:** Remove Polynomial and Tiangou; their names no longer
  resolve. Each had an outside implementation before the repo's, so
  neither was a first implementation.
- **Breaking:** Remove the `math` extra; no language needs it.
- Add CARP, Chicken, CreativeScript v2, HQ9+ with headers, IEBEL,
  Parenthesys, Shakespeare and Whitespace (108 languages).
- Generated programs change:
  - Dig programs are 43% smaller at n = 7 and 63% at n = 9.
  - Forbin programs are 12-50% smaller from n = 4.
  - What!? programs are 11-34% smaller.
  - Minifuck programs are up to 58% smaller at n = 2..3.
  - Smallfuck, Packlang, A Painter Ant, Blindfolded Arithmetic,
    Super SNUSP and Boolfuck programs are smaller for some tables, by up
    to 21%.
  - B-tapemark programs are 12-41% larger up to n = 5, FALSE programs
    2-17% larger, and BFStack programs up to 6% larger: tricks that won
    little were retired. Painfuck moves up to 9% either way; one 3-input
    Container table grows 21%.
- `balance=True` area is `O(T)` for ABCDirection, Container, Fargo,
  Flowchart, Freestajlo, Inject, Packlang and Streetcode, and
  `O(T log n)` for LaserFuck.

## 1.4.0

- **Breaking:** `snapshot` leaves the public `VM` protocol; step through
  `Debugger.snapshot()`, which now returns `Hashable`.
- **Breaking:** `describe()` drops `width_aware`; read `width_effect`.
- **Breaking:** `esolangs list --json --details` gives `examples` (the
  paths `describe` gives) instead of the boolean `has_example`.
- **Breaking:** `UnknownLanguageError(suggestions=)` and
  `InputExhaustedError(unit=)` are keyword-only.
- **Breaking:** `read_answer` given non-string output raises
  `ArgumentError`, not `ProgramError`.
- Export `TextLimits`.
- `describe()`'s `source_kind`, `state_model` (never `None`) and `shape`,
  `ExecutionTimeoutError.bound` and `ip_shape` are `Literal` types, and
  `esolangs.<typo>` no longer type-checks.
- A debugger fault carries `partial_output`, as `run`'s does.
- Clean errors for a lone surrogate in `CompressedText` and `dump_program`,
  non-bytes `Raster.from_png` and bad PNG settings metadata. One-line
  source without a letter (Befunge's `/`) is no longer refused as a path.
- `DialectSettings` reprs as the call that builds it.
- Generated programs change:
  - Boolfuck programs are 6-11% smaller at n = 4..7, unchanged from
    n = 10.
  - 3x programs are 14% smaller at n = 3 and 4% at n = 6, 3% larger at
    n = 8 and 8% at n = 12.

## 1.3.0

- **Breaking:** `encode_inputs("Taglate", bits)` no longer prepends a `0`
  for odd n > 1: `[1, 0, 1]` gives `'101'`, not `'0101'`. A Taglate
  program generated by 1.2.0 for odd n needs that stdin; regenerate it.
- Add Aprknia, Balik, BASICER, lol waht i cant edit talk pages, NOR
  machine, Pilas and Tiangou (102 languages).
- An unknown language name suggests the names it begins:
  `lol` asks "did you mean lol waht i cant edit talk pages?".
- Generated programs change:
  - Taglate programs for odd n are 37-49% smaller (n = 3..9).
  - ROTfuck programs from n = 7 are smaller: 41% at n = 7, 13% at
    n = 10.
  - 6-5 programs from n = 8 are 36-39% smaller.
  - Interprogck8 programs run about a third fewer commands.
- `esolangs run --seed` on a language that draws no random values is
  refused before stdin is read; with stdin held open it hung.
- INTERCAL, Interprogck8, 1 + i, Polynomial and S*bleq interpreters load or
  run faster on large programs; S*bleq rows took time quadratic in the
  program.

## 1.2.0

- **Breaking:** Remove Vandevelo; its name no longer resolves. Its
  generator's linearity was unproved, and an open scaling bound removes a
  language.
- Add Bleh, Freestajlo, Stisp, Kiss, Sonata and SwitchCase (95 languages).
- Generated programs change:
  - Piet, ArrowQueue, B-tapemark and Fish default to the least-area layout.
  - Symmetric and affine tables take count or fold builds in Boolfuck,
    BFStack, Circlefuck, EGL, Fish, Minsky Swap, Modulous, Painfuck,
    ROTfuck, Smallfuck and bit~.
  - Interprogck8 programs grow linearly in the table, about a third of
    the old size at n = 10; they run more commands.
- Forþ runs in time linear in its scopes; a program with S scopes took
  O(S^2).

## 1.1.0

- **Breaking:** Remove `esolangs debug`. The stepping API,
  `esolangs.debugger`, is unchanged.
- **Breaking:** Remove `--portable` and `-p` from `generate` and `run`.
  `dump_program` and `load_program` still save and restore dialect choices
  and template setters.
- **Breaking:** `list` keeps `--generator`, `--interpreter-only` and
  `--grep`; filter on every other capability with `list --json --details`.
- Until 2.0, a minor release may remove CLI options and commands.
- Add Hot and Blindfolded Arithmetic (90 languages).
- Fix: Packlang `balance=True` programs with a 0- or 1-digit loop bound ran
  wrong (n=5); Interprogck8 treats an unclosed `[` line as an unknown
  instruction, not a range.

## 1.0.0

- **Breaking:** `balance=True` picks the text layout fitting the smallest
  on-screen square, max(columns, 2 x rows), then the shortest.  It minimized
  |columns - rows| first, which rendered about twice as tall as wide and
  could pick a far longer program to shave one column.  Most balanced text
  programs change shape.  Rasters likewise rank by max(width, height) in
  pixels, then area; Piet no longer returns a packed layout larger than its
  default.
- **Breaking:** A name resolves punctuation-insensitively only by dropping
  punctuation the language's own name has.  `Piet++`, `Brainfuck++` and
  `hq9++` ran Piet, brainfuck and HQ9+; they now raise
  `UnknownLanguageError`, which 0.15.0 claimed for Piet++.
- **Breaking:** CPython's 4300-digit int/str cap and `OverflowError` raise
  `InterpreterLimitError` (CLI exit 1).  The cap raised `ProgramError` (exit
  2) on valid programs; Fackward's `$` past `sys.maxsize` escaped bare.
- **Breaking:** `CompressedText`'s optional arguments (`language`,
  `settings`, `limits`) are keyword-only, as usage.md promises.
- Fix: `balance=True` fits SendStuff, Pointless, Fackward and What!? by whole
  tokens, exactly; it estimated, and SendStuff `0010` missed a squarer width.

## 0.15.0

- **Breaking:** Remove Factor and Piet++; their names no longer resolve.
  Their generators re-spelled brainfuck's and Piet's.
- **Breaking:** `DialectSettings` refuses a value outside its key's choices
  (`None` included) when constructed; it was accepted until first use.
- **Breaking (CLI):** `generate` refuses to write PNG or gzip to a terminal
  (exit 2); redirect, or pass `--plain` for gzip.
- `ExecutionTimeoutError.bound` names the bound that fired: `"timeout"` or
  `"max_steps"`.
- Add SendStuff, Quassaunt, Codesick, Object disoriented, 1 + i, Pointless,
  Ascenic, Fackward and What!? (88 languages).

## 0.14.0

- **Breaking:** `describe()["input_shape"]` and `["input_encoding"]` are
  `None` unless `reads_input` (templates and Deadfish, HQ9+, Nope.); the CLI
  list filters agree.  `encode_inputs` refuses Deadfish, HQ9+ and Nope.
- **Breaking:** `run(isolated=)` and `generate(balance=)` must be `bool`.
- **Breaking:** a program object's language tag must name a registered
  language and is stored canonically; its settings need a language and must
  be valid for it.  Generated programs are immutable.  `Raster` and
  `CompressedText` refuse bad arguments with `ProgramError`/`ArgumentError`
  (they raised `TypeError`, `AttributeError` or bare `ValueError`).
- **Breaking:** `eof_is_a_value` is true for Fish, thisthat, Piet, Piet++ and
  Unary; `VM.memory` is integer cells only (`[]` for Caballo, Crement and
  B-tapemark).
- **Breaking:** numeric input reads ASCII decimal only (`1_0` and `٣` were
  accepted).  An upscaled raster over 2^28 pixels raises `ArgumentError`.
- **Breaking (CLI):** `help <unknown>` exits 2; a failed run's partial
  output gets no added newline on a pipe; `describe --spec --json` prints the
  spec as a JSON string.
- Add `Debugger.eof_is_a_value`; `Debugger.break_at` and `--break-at` take
  negative positions.
- Fix: an isolated worker exits when its parent is killed (SIGTERM/SIGHUP
  left it running); the CLI with closed stdin, stdout or stderr, or an ASCII
  locale, no longer exits 70; `instantiate(truth_table=)` accepts every
  width-aware template; scaled rasters, `InputExhaustedError` and
  `UnknownLanguageError` pickle intact; `typing.get_type_hints` resolves on
  `Raster` and `CompressedText`; isolated and stepped timeouts share one
  message; bit~ reads input as a byte; Piet and Piet++ drop surrogates.
- Docs: corrected example sizes, counts, and the spec text of 13 languages
  against their behaviour; a dialect-settings section in usage.md.

## 0.13.0

- **Breaking:** Remove 123, BF-PDA, BIO, Jaune, NoComment and Sophie; their
  names no longer resolve.
- **Breaking:** `describe()["state_model"]` adds `program` and `variables`:
  ///, Crement, Inject, Malbolge and Thue report `program`; Algebraic
  Programming Language, Container, Forbin, INTERCAL, Packlang and Vandevelo
  report `variables`; FRACTRAN reports `register`.
- Add ABCDirection, Interprogck8, Caballo and Rubic (81 languages).
- Add `list` filters `--template`, `--reads-input`, `--input-shape`,
  `--random`, `--width-effect` and `--grep`, with matching
  `list --json --details` fields.
- Remove the termination-answer notes from `run` and `debug`; a timeout is a
  plain timeout (exit status unchanged).
- Fix hang detection for random languages: a program that never draws is now
  proven to hang (Befunge `>v`/`^<` raised `TypeError`).
- Simplify internals; split large interpreters into modules.

## 0.12.0

- **Breaking:** `generate("Unary", ...)` returns a gzip-backed `CompressedText`
  (new in `esolangs.__all__`) instead of `str`; `run` accepts it, gzip bytes
  or plain source. CLI generation writes gzip; `--plain` writes source text.
- Fix Piet++ sliding across white with the pre-search dp/cc after the exit
  search turned them; it now follows Piet's rules.
- Change Streetcode, Dig, Alight, 6-5 and Boolfuck generator constructions.
- Simplify internals across generators and trim the test suite.

## 0.11.1

- Fix release archive normalization in build environments without an installed package.

## 0.11.0

- Keep public API exports and signatures unchanged; internal import paths changed.
- Flatten interpreter and generator modules by language; group the CLI into a package.
- Improve generator constructions and raster layouts, including Vandevelo fallback work.
- Preserve caller alarm deadlines during bounded execution and compact isolated raster transport.
- Consolidate language metadata and reorganize tests and developer tooling.
- Move release history and the complete language catalog into `docs/`.

## 0.10.0

Covers everything since 0.8.0, including 0.9.1, which shipped without notes.

### Breaking changes

The public API is settled ahead of 1.0:

- **Optional arguments are keyword-only** everywhere in `esolangs.__all__`,
  `esolangs.debugger.__all__` and the `Language` methods. Required ones stay
  positional.
  - `generate(language, truth_table, *, width, balance, scale, settings)`
  - `instantiate(language, template, bits, *, width, truth_table, settings)`
  - `encode_inputs(language, bits, *, truth_table)`
  - `run(language, program, *, stdin, timeout, seed, isolated, max_steps,
    scale, max_output, max_memory, settings)`: `stdin` is keyword-only too.
  - `make_vm` / `make_debugger(language, program, *, stdin, scale, settings)`
  - `Debugger.run(*, max_steps, timeout)`
  - `Raster(rows, *, language, settings)`: `rows` is required;
    `Raster.upscaled(scale)` takes a required scale.
- **`run(..., timeout=None)`** is the default. With `isolated=True` it now
  means the 30-second default instead of being refused.
- **`run(..., seed=...)`** must be an `int`; a `str`, `float` or `bool` raises
  `ArgumentError`.
- **`instantiate`** accepts what `generate` returns and raises
  `TemplateError` for a raster, so the documented flow type-checks under
  `mypy --strict`.
- **`ProgramSource` / `InputSource`** use `typing.IO` instead of a private
  protocol.
- **Removed** `InputMismatchWarning` (never emitted) and `complete_vm` from
  `esolangs.debugger.__all__` (still in the internal `esolangs.vm`).
- **`describe()`**: the `interpreter` (an internal module path) and
  `proof_status` fields are gone; `examples` are paths relative to the
  package (`importlib.resources.files("esolangs") / path`); an absent value
  is always `None` (`generator_restrictions` and `answer_pattern` were `""`).
- **Public scope**: `esolangs.__all__`, `esolangs.debugger.__all__` and the
  documented CLI are public; every other module is internal.

Language removed (already absent from 0.9.1):

- **3D Brainfuck**: its specification leaves the core undefined.

Interpreter behaviour that changed to match the specification or the wiki's
examples:

- **Tape-based languages** grow the tape left instead of clamping at cell 0
  (Minifuck still clamps: its tape is right-infinite and the wiki cat opens
  with `<`).
- **Flowchart** does Boolfuck byte I/O; its generated programs read 8 bits an
  input and print an ASCII answer.
- **ROTfuck** rotation is a dialect setting (`backward`|`forward`, default
  `backward`); a jump seeks before rotating.
- **Alight** three-argument `at` is a dialect setting (`list_update`
  `in_place`|`copy`, default `in_place`).
- **Bitdeque** `GOTO N` counts from 1; past the end halts; a taken `GOTO 0`
  raises.
- **RAM0** `goto 0` raises; **Dimensional** rejects a malformed literal before
  running.
- **SLOW ACV MAMMALIAN** `EXCRETE`/`PRONOUNCE` default to the page's modulo 255.
- **INTERCAL** implements INTERCAL-72 plus single-threaded C-INTERCAL;
  `READ OUT` prints zero as a lone overbar; foreign digit words, `COMING FROM`
  gerund labels, and `COME FROM` re-fires.
- **Piet** numeric input accepts only `[+-]digits`; a depth-0 roll pops its
  operands.
- **Sophie** `;` and `:` at end of input read 0.
- **Inject** `readto` keeps blank lines and empties the block at EOF.
- **thisthat** takes newline-separated input sets and the readings the wiki
  examples force.
- **Super SNUSP** without `"` starts rightward on the last line's last
  character.
- **Painfuck** `v` skips on a nonzero cell; a repeated `j` reads each time.
- **6-5**, **3x**, **Collatz Multiverse**, **bit~**, **Forbin**, **Home Row**,
  **Grapheme**, **EGL**, **Fish**, **Thue**, **Befunge**, **Container**,
  **Dig**, **Qoibl**, **Jaune**, **Unlambda** and **Decleq**: smaller semantic
  corrections, each described in the language's docstring.

### Fixes

- All 80 languages were diffed on random programs against an independent
  implementation (a clean-room reimplementation from the esolangs.org page, or
  a reference interpreter such as npiet or C-INTERCAL); the disagreements
  were resolved in favour of the wiki's examples.
- The Line and 3x generators are thread-safe; concurrent use could return a
  corrupt Line program or crash 3x.
- An in-process `MemoryError` raises `InterpreterLimitError`, as isolated
  execution already did.
- Unlambda and Thue run in linear time; deep continuations and long Thue
  states were quadratic (an Unlambda program taking about five minutes now
  takes about a second).

### Packaging and docs

- The `dev` extra is now a `dev` dependency group (`uv sync --group dev`), so
  it no longer appears in the published metadata.
- Repository-only tooling moved out of the package into `scripts/`; the sdist
  no longer carries a partial test suite.
- The wheel is reproducible; CI smoke-tests it on Python 3.12 and 3.14 on
  Linux, macOS and Windows.
- `Typing :: Typed` classifier.
- `describe()` gains `random`: whether the interpreter draws at random, so
  `run(seed=...)` applies. `run --help` points to it for `--seed`.
- `run --help` lists every exit status (0, 1, 2, 70, 120, 124, 130).
- Docs: untrusted programs need `isolated=True`, a `timeout` and, on Linux,
  `max_memory`.
