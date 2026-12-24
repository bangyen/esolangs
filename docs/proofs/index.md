# Boolean-generator coverage proofs

Construction summaries use `T = 2**n` table entries; logarithms have a
fixed base unless specified. Detailed derivations and research history are
archived in Git at `9c4d0b392:docs/proofs/`. Executable proof tests remain.

- FRACTRAN: <a id="fractran-bound"></a> worst-case Boolean source is `Theta(T)`.
  A packed exponent lookup handles dense tables and a shared decision diagram cheap
  residuals. Both halt at 1 or 2. The counting floor is
  `T/log2(15)-O(1)` characters.
- Malbolge: <a id="malbolge-bound"></a> every truth table through seventeen
  inputs has a program. The [source count](#exceptions-and-walls) excludes
  some eighteen-input tables. Through sixteen, the positional fold stores
  two answers per cell. At seventeen the first fifteen bits select a primary
  word. Suffixes `00`, `01` and `10` read its three slots. Suffix `11`
  replaces one base-nine digit of the address and selects a spill slot.
  The generator derives the spill markers from the slot geometry and
  the decoder's legal jump routes. A Latin rank assigns one point per
  line before the remaining paths and cycles are oriented. The
  131,072 (word, slot) pairs are distinct across 44,352 words.
  Each column marker maps the eight legal source bytes to eight output
  triples. Words shared with navigation have fewer legal bytes. The
  construction fills the decoder's two no-op lookup lanes from relations for
  ordinary permutations and independent navigation patterns. It projects
  color variables in dependency order, retaining the compatible printer
  polarities at each terminal. Inverse encodings map requested answers
  directly to legal operands. The
  [coverage certificate](../../src/esolangs/languages/malbolge/tests/proof_packed_decoder.py)
  projects eight physical right-operand slices. Printer polarity XORs
  the output axes. Their unions cover all 8,388,608 selector assignments.
  Each slice uses at most 400,000 projection nodes and 2,000,000
  witness nodes. Back substitution retains each requested output cofactor
  before the projection discards its bucket. Words 39,391 and 39,394 use the joint rule
  that a left `<` permits any right operand, while other left operands
  require a right operand other than `j` or `v`.
  Word 59,036 excludes `j` because pairing it with byte 67 at 29,530
  halts without output on row 89,100. The packed source occupies all
  59,049 cells. The [native verifier](../../src/esolangs/languages/malbolge/tests/verify_decoder.py)
  checks 3,948,427 payload and marker combinations. Its acyclic instruction
  graph bounds every packed run by 9,075 commands. Replay with
  `uv run python -m esolangs.languages.malbolge.tests.verify_decoder`.
  The native replay derives both allowed glyphs at each lookup tap and
  the prefix seed from the decoder, including three copies of the short
  printer body emitted by the same rule as the active printers. It checks order `012` and
  all three guard paths for rejoining. The guards share an entry that
  jumps through the glyph and walks six cells to its pointer operand.
  Both dispatch guards return via the encrypted all-ones operand and
  the first walked cell that points to the return. The startup fills
  three hub families by walking the low pointer cells in residue order.
  Each used column has a companion glyph that jumps through the short hub.
  The high operand bands derive their return glyphs from the same hub families.
  The reset constants use the encoding period while C and D advance together.
  The startup derives its input folds, hub setup and dispatch routes directly.
  Repeated rotations and readout writes derive their walks from pointer distances.
  The spill folds, payload selection and lookup returns use fixed pointer routes.

  Generation takes `O(T)` RAM work for `T` truth-table rows under the
  fixed 59,049-cell machine. Validation and constant detection scan the
  table. The positional route fills one cell per row pair. At seventeen,
  the essential-input analysis is linear and dropping one input copies
  alternate blocks once. The weight-class scan compares fixed-size blocks.
  The packed route reads four answers per prefix and writes each occupied
  payload word once. Its lookup relations and local operand choices have
  fixed machine dimensions and do not rescan the truth table. Layout
  setup and rendering add a machine-bounded cost, including on a cold
  build. The bound uses the fixed machine and word size.

  Through sixteen inputs, every nonconstant follows its arity’s fixed
  instruction sequence up to dispatch. At two through sixteen inputs a
  table and row attain the longest stub. At one input, exhausting all
  eight table/row combinations gives 8,013 commands. In the packed
  decoder, row 84,982 of seed 68002 attains the 9,075-command graph bound.

  Workspace is bounded by the interpreter's fixed memory: the short
  constant source leaves most of it to the fill recurrence, and a
  nonconstant source adds seven bits a glyph and sixteen a data write.

- Line: <a id="line-workspace"></a> Through four inputs the maxima are
  exhaustive. From five the lookup's written table is the peak: `T` cells of
  a value bit, or from eight `T/2` of two, each with an address and a sign,
  and two more bits in the marked one ([proof](line-sharing.md#execution-and-written-workspace)). Trees and
  folds write at most `n` bit cells.

The ledger records coverage of every `2**n`-bit table for every finite `n`.
“Total” means mathematical coverage. Ignore explicit digit, instruction,
line, tape, route-width, work and generation-time guards when lifting them
leaves the construction unchanged; invalid tables are outside the domain.

The exhaustive `n <= 3` and sampled `n <= 10` sweeps in
`tests/generators/test_boolean_contract.py` seek counterexamples; they do not prove
the coverage arguments.

In `tests/proofs/`, fast-band `test_ledger.py` checks registry consistency,
and `test_schemes.py` checks lookup and parameterized rows (`tree` and
`minterms` have no per-row check). Deeper checks live in `tests/proofs/deep/`.
`all_generators.py` checks every construction: flipping each table row
changes the emitted program at the tested arities, and each construction
completes an arity ladder on both table shapes. This checks the counting half
of each scheme.

- A Painter Ant also has construction-specific proofs.
- Container also has construction-specific proofs.

`python -m tests.proofs.deep <band>` selects declared cost bands: `verify`
for the local gate, `ci` for the registry battery, `by-hand` for expensive
checks, and `all` for everything, as with `just proofs`. The justfile,
workflow and `scripts/verify/gate.py` select bands; `test_bands.py` requires each
file's declaration and enforces its stated budget, not a measured runtime.

Coverage does not bound source size: the schemes count nodes and entries,
so a total generator can still emit super-linear text.  `linearity.py` is the
separate, registry-wide scaling contract the project enforces.  It measures
characters per table entry past each generator's last route change and holds
every generator to it except those the scaling audit or this
document's `cap` and `exception` rows already exempt. Exceeding the bound is
evidence against linearity; passing it is not a
proof.

A `linear` row is within a constant of the worst-case optimum. A language with `c`
source characters has fewer than `c**(L+1)` programs of length at most `L`,
against `2**T` tables of length `T`, so some table needs
`L >= T / log2(c)` characters -- `T/3` for brainfuck's eight commands.
A row of any other class may exceed that floor by more than a constant.

- Fargo:
  Fargo's build bound uses a word RAM with `Theta(log T)`-bit words; input and
  output characters are charged. It does not claim linear bit complexity.
  For `T = 2**n`, its packing width is `w = max(2, 2**floor(log2(n)))`.
  For `n >= 2`, `n/2 < w <= n`. The within-word butterfly takes
  `(T/w) log2(w)` word operations, and the remaining transform takes
  `(T/w) (n - log2(w))`: together `T*n/w < 2T`. Mask construction costs
  `O(w log w)` characters; packing and unpacking cost `O(T)`.

  The arm rule uses the same truth functions and coefficient counts as the
  unpacked emitter. Counts come from a derived table: start with `[0]` and
  append every existing count plus one, `w/2` times. Its `2**(w/2)` entries
  are at most `sqrt(T)`; two lookups count a word. Above word width, each
  logical level scans `O(T/w)` words, for `O(T*n/w)` work. Below it, scalar
  nodes use a fixed number of word operations and lookups; their binary tree
  has at most `2T-1` nodes. The bounded five-input alternatives add only
  constant-size work.

  Identity-order literal indices at height `k` need `O(log(k+1))` characters;
  at most `O(T/2**k)` nodes emit them. Their sum is `O(T)`. Other orders can
  repeat high indices at leaves and emit `Theta(T log n)` characters, so their
  append-only emitters stop as soon as they cannot beat the identity source.
  The best source only shrinks. Four named permutations cost `O(T)` by index
  doubling, and each reordered emitter writes at most that linear budget.
  Thus both order selection and the final join stay inside the build bound.

  For narrow output above five inputs, a bottom-up pass ranks prefix nodes
  using integer child IDs. Nodes are bucketed by syntax height, at most `2n+2`.
  Stable radix passes with `2**ceil(n/2)` bins intern each bucket by operator
  and child ranks. There are a constant number of passes per bucket, so total
  work is `O(T + n sqrt(T)) = O(T)`, without a hash-table assumption.
  At logical height `k` there are at most `T/2**k` occurrences
  and `2**(2**k)` truth functions. A deterministic arm/ANF rule produces only
  a constant number of wrapper nodes per function, plus `O(n)` literals.
  Split the height sum at `m = floor(log2(n/2))`: lower levels total
  `O(sqrt(T))` distinct nodes, upper levels `O(T/n)`. Since `sqrt(T)` and `n`
  are `O(T/n)`, there are `O(T/n)` definitions. Each label needs `O(n)`
  characters and is built with one final join, so both naming and definition
  text cost `O(T)`. Expanding a definition recovers the original expression;
  no source loop or additional input read is introduced. Default programs are
  unchanged; executed scaling regressions cover both layouts.

## Proof schemes

**Decision tree.**  Recursively split the table on an input.  A leaf emits its
table bit; an internal node reads or tests that input and selects the matching
child.  The recursion measure is the number of inputs left, so it terminates
after at most `2**(n+1)-1` nodes.  Folding equal children, permuting inputs, or
choosing a greedy order changes size, not coverage.  This proves every finite
table for the generators marked `tree`.

**Minterms.**  For each row whose output has the chosen polarity, emit the
conjunction of that row's literals, then combine the terms by the language's
Boolean sum/selection operation.  There are at most `2**n` terms of length
`n`; complements handle the opposite polarity.  This proves every finite
table for the generators marked `minterms`.

**Finite lookup.**  Encode the `n` input bits as their row number and emit the
finite table, or an equivalent chunked/DAG lookup.  Index formation takes `n`
steps and the stored lookup has at most `2**n` entries.  This proves every
finite table when the language's addresses or program integers are unbounded;
where this repository imposes a finite ceiling, the row is marked `cap`.

A generator carries a ceiling exactly when some table inside the contract's
arity range cannot finish under the suite's budget on an audited axis --
output size, build time or execution time -- by the shipped construction,
and a uniform lift (below) proves the program exists without it.  The
ceiling is one named constant; reaching it refuses, never truncates.  A
construction that is polynomial in the table and inside the budget gets no
ceiling: super-linear growth there is an open scaling-audit cell for the linearity
contract to hold, and a ceiling would hide it.  A refusal with no lift
argument is `exception`, not `cap`.  Audited across every one:
every other arity threshold is a route switch to a total construction or an
unreachable invariant guard.

**Parameterized tree.**  A no-input language receives each bit through an
equal-width replacement of its run.  Embedding the runs at the internal
nodes of a full decision tree gives the same induction as `tree`; equal width
prevents program length from becoming an extra input.  A generator may use a
smaller arithmetic construction, but the full tree is its coverage witness.

**Parameterized lookup.**  A no-input language embeds each bit once through
the same equal-width replacement, and the embedded bits address a finite
stored table instead of routing a tree.  Index formation is one embedding per
input and the table has `2**n` entries, so the `finite lookup` argument applies
unchanged.

**Parameterized construction.**  A language-specific arithmetic or geometric
construction that embeds each input once and is proved total by its own row's
qualification rather than by a scheme above.

**Linear lookup.**  A finite lookup whose emitted program is also linear in the
table length.  Coverage follows from `finite lookup`; the label only records
the size result.

**Reduction.**  `essential_inputs` projects away ignored inputs.  Solving the
smaller table and restoring the omitted, equal-width placeholders preserves
every row.  This is only an optimization unless the cited inner construction
is itself total.

**Size dispatch.** Some lookup rows ship a folded decision tree through a
fixed crossover (normally `n <= 4`) and a lookup above it. Each route is total
on its own domain; the lookup carries the universal claim, so the tree is a
size optimization rather than part of the proof. A width-constrained build
may take the tree at any arity.

- Container's default also races packed word differences from four inputs.
  Its workspace bound counts the emitted program's live values.
- BrainIf's tree counts only branched-on inputs. It also competes with its
  input-forgetting residual DAG, proved below.
- Suffolk competes with a NOR cofactor DAG within its workspace ledger.

- Befunge reads one grid cell per table entry with `g`, or walks a state machine's.

These generators keep no unconstrained tree route and have no subtree to fold:

- A Painter Ant: Its answer strip is smaller than a tree at every arity.
  Its corridor stops at the trailing run of equal answers (36.4% saving).
  An ignored input costs a bare `SN` through `input_weights`.
- B-tapemark: Copies one mark per row onto the blank grid and walks the pointer
  to it.
- bit~: Lands the pointer on one tape cell per entry and walks the bit home.
  Indexes the projected table it is handed.
- Bitwise Cyclic Tag: Has no branch to fold a tree into: commands run in a fixed
  cyclic sequence. Every table of a given arity whose inputs all matter emits
  the same length.
  An ignored input costs a bare `0` through `input_weights`.
- Circlefuck: Deletes entries before the indexed one and prints what remains
  under the pointer.
  Tabulates only essential inputs.
- Collatz Multiverse: Writes one cell per four table rows at every arity.
  Degenerate tables with few distinct nibbles need fewer cell constants and a
  shorter decoder; the fold discriminator in `test_schemes.py` records this
  exception.
- Cyclic tag: Alternating table-bit and empty productions select the indexed
  answer.
  An ignored input costs an empty rule through `input_weights`.
- ///: Through four inputs, one rewrite rule per row selects the indexed
  entry; the rule naming each repeated subtable ships from five, past the
  n=3 probe.
  An ignored input costs an `X`-deleted bit through `input_weights`.
- Subleq: A packed decoder selects the indexed table bit.
- Dimensional: Paints eight entries a `:` byte along dimension 1 (one a cell
  for sparse tables), or chains them, and halves the indexed byte to its bit; a bare `>`
  displaces the pointer by the bit it stands on. Painting only as far as the last
  essential input makes a constant-zero tail cheaper (6.9% on the best
  one-dependency table), without a subtree.
- EGL: Paints one cell per entry and walks a pointer to it.
- Emblema: Counts one test a row, or a cell of rows, up to the index its
  inputs build. A table symmetric in its essential inputs is tested by count,
  parity included. The shared route, taken only where strictly shorter, has a
  line a level and jumps on a code, so a one-dependency table folds without a
  tree.
- Fish: Reads one grid cell per table entry with `g`, or walks a state machine's.
  An ignored input is read and popped with `i~`.
- Forbin: The literal and suffix-mask lookups both select a register argument.
  An ignored input is read into the scratch name through `input_weights`.
- im a queue: Enqueues one word of the table whole and lets the low inputs' zeros
  pick its entry; an instruction cannot be jumped over.
  An ignored input costs a bare `;`.
- Inject: Halves one table string per input in a loop, 92 characters past the
  table, shorter than the tree on every one-dependency table through n=6; the
  tree ships from n=7 (172 against 220 characters). From n=8 a symbol of the
  string holds several rows.
- oBrainfuck: Lays the table on the tape and moves the head by each input
  bit across a zero block.
  `essential_inputs` drops ignored inputs; a constant table prints its bit.
- Q-BAL: Shifts the projected table integer by the row index or sums the
  selected inputs for parity. Both return the remainder modulo two.
- Shakespeare: Packs the table into one number by Horner's rule and divides it
  by the power of two its reads build.
- SLOW ACV MAMMALIAN: Its read chain emits one fixed-width leaf slot per row
  whatever the table says.
- Sonata: Doubles a unary row index and strips one table entry per unit.
  `essential_inputs` halves degenerate tables; the fold discriminator in
  `test_schemes.py` records this exception.
- Thue: Makes the table its starting state and rewrites every adjacent pair down
  to one per input.
- Turing Code: Lays the table on the tape and halves it with one sweep per
  input. An ignored input is erased unread behind a `3` cell.
- Unsquare: Pushes one stack cell per row and pops the row index off the top.
  Pushes only cells the essential inputs address.
  `essential_inputs` halves degenerate tables; the fold discriminator in
  `test_schemes.py` records this exception.
- Vertical bar: Writes one tape cell per entry and moves the pointer down by
  each set input's weight.
  An ignored input costs its write and a `0` through `input_weights`.
- Vines: Writes one memory cell per 1 row and reads the cell the inputs'
  hex digits address; a table few states answer walks its inputs instead.
  Tabulates only essential inputs.
- Whitespace: Pushes the table as one literal and divides it by `2**index`, or
  walks a state machine's moves in the heap.
  `essential_inputs` halves degenerate tables; the fold discriminator in
  `test_schemes.py` records this exception.

## Generator ledger

Names are the callable entries in `BY_BOOLEAN`. Proof names the coverage
witness, which may differ from the shipped route; Qualification supplies
the language-specific step or exception. Shared schemes use the proofs
above. `cap` means total after the stated resource ceiling is lifted.

The Scaling column is the worst-case cost of the construction in `T = 2**n`,
read from the code rather than measured (the size contract in
`tests/proofs/deep/linearity.py` cannot see a `log T` in twelve doublings).
Each cell is a growth class and its unit: `linear` (size and time O(T)
for every table), `T log T`, `T**2` or `2**T`; the Proof column's scheme is
its argument.  The Evidence column says what backs it:
`proved` (an argument for every table), `measured` (on the supported domain;
no invariant bounds it) or `lower bound` (the language forces it).  Exactly
the rows short of `proved` are open on size or time in the scaling audit.
Where a generator dispatches on table size, the cell describes the wide
route.  `tests/proofs/test_ledger.py` checks the grammar and
`tests/proofs/test_linearity.py` checks the column against the audit.

The Execution column is the generated program's commands to halt, worst
sampled row; the Workspace column is its peak written state in bits, every
top-level part of the VM snapshot the run ever changes, counted whole
(`scripts/benchmark.py`'s `WrittenState`), so read-only code is excluded and
a preallocated tape or a self-modified program counts.  `poly n` grows at
most x1.5 an input, `sqrt T` (`√T` up to a poly n factor)
at most x1.75, `T**(2/3)` (likewise) at most x1.9, `linear` at most x2.15, and `T log T` (T cells of
`log T`-bit values) at most x2.5.  [Locality](#execution-locality) bounds
the commands from below. A cap or exception row is held to
its Execution class up to its cap, and excused when fewer than five arities
halt there (Unary stops at n = 2).
`tests/proofs/deep/execution.py`
and `tests/proofs/deep/workspace.py` measure halting rows on parity tables,
and on a seeded dense table too: parity has n ANF terms and can hide a
generator's T-dependent work.
The worse reading counts. The dense series runs to n=12 (a Workspace cell
other than `poly n` stops at its parity ceiling); a `poly n` cell's
increments, which cancel fixed overhead, may grow at most x1.4 an input.
A cell's argument is the comment above its class in the language's
`language.toml`; a cell with none says `measured`, backed by the deep bands
alone.

- Fargo's T-dependent work was hidden by parity.
- INTERCAL's T-dependent work was hidden by parity.
- 6-5's T-dependent work was hidden by parity.

<!-- PROOF-STATUS:START -->

| Generator | Proof | Qualification | Scaling | Evidence | Execution | Workspace |
| --- | --- | --- | --- | --- | --- | --- |
| !dragon!eater!67!loves!eating!children! | parameterized tree | input setters leave each W_i = [M_i, F_i, W_i+1] with M_i empty iff the input is 0 and F_i = [E]; a node tests M, then F, runs one child inside W_i+1 and leaves W_i = [W_i+1]; a last-level node leaves W_n's front empty iff the answer is 0; the tail walks to W_n and leaves the start queue holding one empty queue iff its front is non-empty; a symmetric table instead drops one end of its outputs by count per input; no program emits : or ;, moves above the start queue or dequeues an empty queue; where shorter, a shared route keeps a one-hot queue a level, the input rotating it, and the hot position builds its child's queue; from four inputs a chunk's items turn into the next's while a count at the queue's front lasts; a table few states answer is one loop over the inputs, held as one queue beside the one-hot state, each pass rotating the state by its input and building the next; that queue is filled in any order that turns bring round | linear in characters | proved | poly n in steps | poly n in bits |
| /// | parameterized lookup | one rule a minority row rewrites the inputs to its answer through four inputs; beyond, binary-to-unary substitutions form the row index; nested rules and a fixed macro expand run sweeps before decoding one answer; a symmetric table counts its set inputs and sweeps the profile instead | linear in characters | proved | linear in steps | linear in bits |
| 1 + i | tree | a node pushes its two child functions and B? invokes one; essential-input projection interleaves ignored B$ reads; two-bit tails derive arithmetic, parity uses an exact sum/power, and constants drain remaining inputs; where shorter, inputs are summed at weights of either sign and the sum is compared with each change of its outputs; where shorter, a straight line keeps the index of the current distinct subtable and steps it by comparisons each level; from seven inputs a tree over the first inputs picks a Gaussian integer whose binary digits are the rows, and one loop doubles to the digit wanted | linear in characters | proved | linear in steps | linear in bits |
| 1-866-025-4037 | tree | ? selects a half, ? k k k discards the choice on equal halves, and a bare bit prints; or the tree is applied to shared arguments and a leaf is a short combinator that makes them read the last one or two inputs and print. Symmetric tables from five inputs use a [list indexed by set-bit count](phone-profile.md). Where shorter, the root's read is applied to one list a level of the distinct subtables, each read keeping a selector for the next list | linear in characters | proved | linear in rewrites | linear in bits |
| 2D-Reverse | parameterized lookup | the input row leaves each input's cell (1, 0) or (0, 0) in memory 1 and pointer 1 on a zero cell; the serpentine writes stored bit (r, c) into memory 2 at c west of the east column and r up, by + on that zero cell and a swap; each read input's block turns north on a nonzero cell and south on zero, moves pointer 2 on one path only, and its x turns the two paths back west together because pointer 1 still holds the input; so pointer 2 ends on the row's cell, the swap brings it under pointer 1, and X sends nonzero and zero to exits that leave (1, 0) and (0, 0) under pointer 1; or the diagram: level d's X sends input d's 0 north and 1 south, a child's edges meet on x heading north on a nonzero cell and south on a zero one (+ on the lowest edge, C on the rest, + between joins), the spent cell is never read again, and an edge into a constant halts with the answer under pointer 1 (as is, s from untouched memory 2, or +); or the sum: inputs embed on one cell, CC negating it between two of opposite signs, and a ring of two rows runs its payload once a unit of the count, its x telling the way in from a lap by the laps counted on the cell's horizontal value; payloads multiply the count onto memory 2's cell or step pointer 2 along the answers by sum, and the swap brings the answer in; or the walk: the inputs lie east of pointer 1 ahead of a (0, -1) marker, each state's test steps onto the next one, x then X sending a 1, a 0 and the marker apart, arrivals meet on x as the diagram's do (+ or C on one, C or 2s zeroing a merged cell first), a settled state halts where it is reached and the marker halts with the state's answer; a table of one essential input is that input's cell | linear in characters | proved | linear in steps | T log T in bits |
| 3x | finite lookup | Set inputs pop their row weights from the reversed table; past six inputs an entry packs two rows and loops pop whole blocks. Structured tables can use the shared tree. | linear in characters | proved | linear in commands | linear in bits |
| 6-5 | finite lookup | shared trees within the label budget race a walk over packed pairs whose first inputs run to a block's mark; plain or guarded walks past its labels; AND and NAND have one shared zero exit; a table symmetric in its essential inputs races a pointer counting their ones | linear in characters | proved | linear in commands | linear in bits |
| _@/" | finite lookup | each read moves the data pointer 0 or its own offset to the right, so the column is the row index and the last move lands on its table cell; past five inputs the last three pick one of eight cells in two rows; a steered constant half walks a lane where no read test fires; where the leading inputs leave two tables, one walk finds which, the pointer circles back to a backquote and a second walk starts there; a table few states answer is walked by one block a state over the inputs, read into a column in any named order | linear in cells | proved | linear in commands | poly n in bits |
| A Painter Ant | parameterized lookup | embedded inputs walk by weight; long lookups scan answers in source, folded over rows and columns, and short corridors clamp constant runs | linear in characters | proved | linear in commands | sqrt T in bits |
| Algebraic Programming Language | tree | bounded shared frames and arithmetic complement twins; base-26 names are unbounded | linear in characters | proved | linear in commands | poly n in bits |
| artppeice | linear lookup | the first pass routes w counter words per set input of weight w into a counter queue closed by P, beside a queue holding the essential inputs' table, a word an entry; each pass dequeues both in step, and only the closing P puts a word ahead of the entry's digit in the printed queue, whose first word is then dropped; an ignored input is a bare read | linear in characters | proved | linear in commands | linear in bits |
| B-tapemark | finite lookup | the table stays on the program grid, a cell for two rows or, from ten inputs, four; a stage per input writes the second grid's program, whose pipes move the program grid's marker to the cell; a table few states answer is a loop, a block of cells a state, that reads each input onto the second grid until it meets the end's mark; the bounds are the default swap_marker dialect's — the old dialect copies the table in strips, with each stage rebuilt for its own round-trip landing, and is verified by execution (each dialect over the generated corpus at n=1..4, plus a swap witness distinguishing the readings) rather than re-derived | linear in cells | proved | sqrt T in steps | T log T in bits |
| Back | parameterized tree | the last cell is the answer; the tree holds the last tested bit there; equal halves pass; pair finishers compute the answer; a table few states answer is walked by a grid with two or three rows a state, the inputs and their marks loaded on the tape in any named order, or the first beside the last | linear in cells | proved | linear in commands | linear in bits |
| Backstroke | parameterized tree | input i is the identity or a swap of the next two instructions, so one of two routers runs; the routers rotate and XOR the cell index of two regions of Fredkin bools and bury every block but the row's, one permutation of both regions; the last lifts both regions' cell 0 to run on the answers 0 and 1, so the first left is the XOR of the two bools; a block stores its rows as a bijection XOR an at-most-2-to-1 map, split by Euler orientations; a halving route, a shared diagram or a set-count profile ships when shorter | linear in characters | proved | poly n in steps | linear in bits |
| Befunge | exception | one-row nibbles through eight essential inputs, six-bit ASCII above; a table symmetric in its essential inputs adds them and indexes the count; inputs that interchange only within classes share a weight, each class one digit of the index; a table few states answer walks their cells, a state being its cells' column, two numbers' halves in step with the first's bits put in the grid; ships through thirteen inputs; the byte grid excludes some fourteen-input tables | linear in cells | proved | poly n in steps | poly n in bits |
| BFStack | minterms | zero-based byte index; a guarded decrement ladder applies the differences of answers, or of codes for 2 or 4 rows, on unwind | linear in characters | proved | poly n in commands | poly n in bits |
| Bifunge | tree | folds each ASCII digit to one bit, then walks an alternating-axis tree in reverse input order; from eight inputs two interleaved combs push a chunk of the table and a shared mux picks its bit; a table few states answer is walked, the state's code on the stack over a 1 an input left | linear in cells | proved | sqrt T in steps | linear in bits |
| Bitdeque | parameterized tree | the load stores each input on the deque; each node pops its bit and jumps to the selected child; from six inputs the tree competes with unary selectors dispatching to shared suffix words; a table few states answer is walked, a lane of commands a state and a 1 before each input to count them | linear in characters | proved | poly n in commands | poly n in bits |
| Bitwise Cyclic Tag | parameterized lookup | Cyclic tag's blocks, compiled one 1c a production bit and a 0 a production: the high inputs' zeros carry a marker to one block of answers, the low inputs' zeros delay its read, and one answer meets the only production that appends a 1; on few inputs, and on weighted or symmetric tables, zeros carry a marker to the production of the inputs' weighted sum; the Cyclic tag round-per-level diagram, compiled, ships where shorter | linear in characters | proved | T log**2 T in commands | linear in bits |
| bit~ | linear lookup | the first input partitions planting, then weighted jumps, the first of them runs to marks, and one selector address a three-cell pair; a table symmetric in its essential inputs moves the tested bit of one read window 3 cells a 1 onto its output by one-count | linear in characters | proved | linear in commands | linear in bits |
| Bleh | tree | nested lazy selectors over the reduced diagram race literals of four answers per byte. Both validate every input in order | linear in characters | proved | poly n in steps | linear in bits |
| Blindfolded Arithmetic | linear lookup | the table read at its essential inputs is one integer built from the top by shifts and signed register additions, and each essential bit of the row divides it by 1 or by 2^2^m, squared up from 2, so its low bit is the answer; reversing selected inputs changes only their divisors and races the plain build; a table few states answer reruns the program once an input, one remainder a step | linear in characters | proved | linear in commands | linear in bits |
| Boolfuck | tree | complete bytes feed a stored lookup walked by the inputs, a flip-only tree, normalized AND/XOR gates, an affine accumulator or a stream of the outputs by a count a class of interchangeable inputs, and one loop walks a small state machine over the inputs, their halves in step if shorter; zero subtrees omit dead flags | linear in characters | proved | sqrt T in commands | linear in bits |
| brainfuck | tree | a raw input sum walks over pairs of rows or counts, or tests parity; a zero-pruned tree and a chunk updated between two counters race, as does a small state machine walked over the inputs, their halves in step if shorter | linear in characters | proved | linear in commands | linear in bits |
| BrainIf | tree | equal cofactors share a layered DAG; from eight inputs it competes with a selector cell and shared suffix words, and with a small state machine walked a block of lines a state, the inputs' halves in step if shorter; width requests retain tree/spatial readers | linear in characters | proved | poly n in commands | poly n in bits |
| Bruijndejx | tree | decision tree of ? reads through a two-way read combinator Q and an ignoring read I; multi-parent residuals are named once, raced arithmetically against the inline tree; dense tables instead index a [flat list of residual names](bruijndejx-size.md), each level dropping half the entries left on input 1 | linear in characters | proved | linear in commands | T log T in bits |
| Caballo | tree | the inputs are the initial stack; where shorter, a shared route keeps the subtable index on top and sums one zero-filter per subtable; a lookup folds the inputs into the row r by Horner's rule and forks a +1 or -1 empty stack at each run boundary of the table, d-stepping between them, or leaves the last input under r and steps two rows at a time, or sums the inputs at weights of either sign and walks the runs of the answers by that sum; selectors `dp` (keeps a 1 and pops it), `(p+dp-)` (keeps a 0 and pops it) build a tree leaving an empty stack of weight 1 on each 1 row, a 0 subtable no branch and a constant 1 its pops; `(i+-)` beside n pops makes that `[1]` and the 0 rows `[]`; more ones than zeros builds the complement; equal halves pop untested; a table few states answer is walked instead, one loop round an input mapping the state on top, or one of each half | linear in characters | proved | linear in commands | linear in bits |
| cheeseburger | linear lookup | a pointer walks the table's cells and writes one copy a cell; each input, a character 48 or 49 that is itself the address of a cell just set to S or S + w, moves the index S by its weight w; a cell holds a pointer to a window of a de Bruijn string of 1, 2 or 4 answers; the first inputs name a chunk of the table in an array of pointers, so the weights add up to O(sqrt(T)) and equal chunks are stored once; inputs the table cannot tell apart add equal weights over the answers by count, or weights of either sign over the answers by their sum | linear in characters | proved | linear in steps | T log T in bits |
| Chicken | finite lookup | the essential input bits fold into a row number from a pushed base, and a load reads that row's chicken count back out of the program's own lines; where few weighted sums of the inputs decide the table, weights of either sign add up to the row of the sum | linear in characters | proved | poly n in commands | linear in bits |
| Circlefuck | linear lookup | the tape is the program, so the table is its tail past the `@` that stops the run, entry 0 abutting the index digits; `}` deletes the cell under the pointer and slides the digits down into it; from seven inputs a character holds six rows, halved out one a unit of the low digit, while the high digits delete whole blocks | linear in characters | proved | linear in commands | linear in bits |
| Circuit Diagram | tree | shared residual folds and a lookup halved once per input; a table of few weighted sums, or of interchangeable inputs, adds them up in binary and reads or looks up the total; or a walk: a stage an input, state t's wire 1 in t and never outside t or a state accepting all t does, next_t ORing the wires of the states moving into t (optionally above t) under the input's literal | linear in cells | proved | poly n in commands | linear in bits |
| Clockwise | linear lookup | the ring is the table: one `!` per entry in a countdown row, and the index in the accumulator picks which one it is zero on, turning the pointer along that entry's own column; seven `.` an input build the index by Horner's rule, doubled between inputs by a two-row gadget that spends the accumulator as distance and buys back two per unit | linear in cells | proved | linear in steps | poly n in bits |
| COD | tree | a pre-order read tree on one eastward wire whose small subtables stand once at its end; each cod carries its target's code and one-sided U-traps sieve it; with every subtable shared a block takes the least code no tap in its label's stretch holds | linear in cells | proved | linear in commands | poly n in bits |
| Collatz Multiverse | finite lookup | an array subscript may name `lineNumber`, so a cell is addressed by the number of the line that writes it; from nine essential inputs a longer cell is built in one register and shifted to its row by a computed jump; from five a cell of plain bits is spelled by quotients, N = a q + b with a and b any constants, and halved to its row through fresh array cells, t // 2 being what is left of t and t - 1 once the odd one is cleared; a table symmetric in its essential inputs reads each into its own register, 0 or 1, so w = w * 1 + v always multiplies and the last register is a captured line number plus the count, which indexes the answers by count; inputs that interchange only within classes share a weight, each class one digit of the index; a loop reads an input and steps a small machine's state or a count, and leaves by a cell that its counter reaches | linear in characters | proved | linear in lines | linear in bits |
| Combientièm | parameterized tree | each input is a or b; interpreting a node's name rebinds a and b to its children's names, so the next input runs the child it selects, and a leaf binds both to its bit, printed at exit; a stored table holds one symbol a block, each ticking a counter the first inputs set until the count runs out and the next symbol binds the last inputs; every N and L has a character after it, so no run removes from an empty continuation | linear in characters | proved | linear in steps | linear in bits |
| Container | finite lookup | a threshold sum races packed word differences; a table symmetric in its essential inputs sums unit weights to its one-count. A one-tick prefix selects the word and the low inputs select its answer. A table few states answer holds the state in one container, moved an input at a time or a bit of either half | linear in characters | proved | sqrt T in commands | linear in bits |
| CreativeScript v2 | linear lookup | the table read at its essential inputs is one integer literal, and each essential input, most significant first, squares a divisor and multiplies it by 1 + x, so the divisor is 2^row and the quotient's low bit is the answer. A complemented input multiplies by 2 - x. A table symmetric in its essential inputs skips the squaring, so the divisor is 2^count under the answers by count; parity sums the inputs mod 2. Inputs that interchange only within classes share a weight, each class one digit of the row. | linear in characters | proved | linear in commands | linear in bits |
| Cyclic tag | parameterized lookup | the high essential inputs pick a block of the table and the low ones shift its read phase, so one payload bit meets the only appending production; for short tables weighted zero padding advances the cyclic rule pointer to the indexed answer; the next empty rule deletes it; AND/NOR use a two-bit marker and a single one continuation; from two essential inputs a round-per-level diagram keeps each level's distinct subtables once and ships where shorter; so does a walk whose place in the cycle is a small machine's state | linear in characters | proved | T**(2/3) in steps | linear in bits |
| Decleq | tree | shared decision trees race packed word pages in a binary de Bruijn dictionary; a table symmetric in its essential inputs counts its set inputs down in one cell | linear in characters | proved | poly n in commands | linear in bits |
| Dimensional | linear lookup | weighted lookups double the input index on dimension 1; coordinate guards select a suffix block to paint or chain with a common reader | linear in characters | proved | linear in commands | linear in bits |
| EGL | finite lookup | a boustrophedon table has three rows per block; binary weights walk horizontally or down whole blocks; symmetric tables retain the count reader | linear in characters | proved | linear in commands | linear in bits |
| Emblema | parameterized lookup | each essential input adds 0 or 2 to an index that {+} doubles in place, so the index is 2^m + 2 row and never 0 at a block; {!+!r} halves it into the other register and the first counts up to it, one a row, from 2^(m-1); each non-default row jumps to its bit's halt line when the registers are equal; an index no jump catches falls to the default halt line; a halt line leaves both registers at its bit; up to three last inputs may wait until after the count, whose jumps then name cells of 2, 4 or 8 answers, each a place in a de Bruijn sequence that a shared line counts along; where shorter, a shared route keeps a code for the subtable in one register, adds 0 or 2 a level and counts the other up to it, jumping on equality to the child's line, or falls through to the child with most points; a table symmetric in its essential inputs skips the doubling, so a is twice the count, and b climbs by two past a test a count; inputs that interchange only within classes count by a weight a class, into one register or, for two classes with none ignored, one each | linear in characters | proved | linear in steps | poly n in bits |
| Eval | linear lookup | fixed reversed stack order selects the indexed row; a symmetric table drops one end of its outputs by count per input | linear in characters | proved | linear in commands | linear in bits |
| FALSE | tree | formulas split in the best of four named orders; 32-bit packets pushed side by side are picked by up to four bits, the rest by conditionals, and a signed multiplication extracts the answer; a table symmetric in its essential inputs folds the raw bytes; inputs that interchange only within classes share a weight, each class one digit of the index, or all take the least weights whose sum decides the table; a table few states answer is walked by one loop, two numbers' halves in step with the first in a variable, which picks each move from the stack by the bit read and, at the end of input, the answer by its -1; few ones, zeros or runs are a list of the gaps between their rows, taken off the row's index in turn | linear in characters | proved | linear in commands | linear in bits |
| Fargo | tree | factored expressions, their inputs in the best of four named orders, race a fixed-length mask lookup from eight inputs; or a word of answers halved once a set input, or a state machine's moves in a list, both applied by functions of 1, 2, 4, ... inputs | linear in characters | proved | linear in commands | linear in bits |
| Fish | finite lookup | the inputs form a Horner index and g fetches its table bit; six-bit packing is used only while float coordinates remain exact; a table few states answer walks their cells, a state being 48 under its cells' column, the first number's bytes waiting on the stack where two are read in step | linear in cells | proved | poly n in commands | poly n in bits |
| Flipscript | tree | shorter of the shared decision diagram and a projected lookup with 48-bit words; a Gray-order scan answers above 62 retained inputs; a table symmetric in up to 52 essential inputs multiplies D by X+1 an input and divides the answers by count by D; inputs that interchange only within classes share a weight, each class one digit of the row | linear in characters | proved | linear in commands | poly n in bits |
| Forbin | finite lookup | inputs fill the registers in the best of four named orders; the last ones compute shared suffix-mask values. A prefix branch chooses a block and the middle inputs halve its parameter window to select the answer; a table symmetric in its essential inputs passes its answers by count to a register that slides one place per set input; inputs that interchange only within classes share a weight, each class one digit of the index; a loop reads an input and steps a small machine's state | linear in characters | proved | poly n in commands | linear in bits |
| FRACTRAN | parameterized tree | input exponents select a shared decision diagram, over the best of four named input orders, or address a word of packed answers; inputs whose signed sum decides the table count on the prime 3 | linear in characters | proved | poly n in commands | linear in bits |
| Globe | parameterized lookup | every input is an A or B symbol; one level per essential input makes its B odd, so the table's blocks or rows see the bit and keep the half it selects, and the one row left prints from F | linear in characters | proved | poly n in steps | linear in bits |
| Hot | tree | AA0 branches on one framed input. Equal halves use A0A0, and interchangeable inputs can index a [list of outputs by their counts](hot-lookup.md#counts-by-class). Where shorter, the root's read is applied to one list a level of the distinct subtables, each read keeping a selector for the next list. A [stored lookup](hot-lookup.md) iterates one read-and-drop level per input over entries of two rows each; a table [few states answer](hot-lookup.md#states) repeats one row of reads over the states | linear in characters | proved | linear in rewrites | linear in bits |
| IEBEL | tree | shared chains race register banks from six inputs, eight rows a load, and banks of suffix words from seven | linear in characters | proved | poly n in commands | poly n in bits |
| im a queue | parameterized lookup | the table is the program, one cell of conditional enqueues per word of the table; the high inputs put their row in zeros before a marker 1, which is in front in that row's cell alone and so enqueues its word whole; zeros in the cell, or a run of ones ahead of the marker, cancel the row's shift; the low inputs' zeros, enqueued before the word, pick its entry; 0s that start a word are left out, as the queue then runs dry on a 0; the smallest split ships, and symmetric tables enqueue one entry per count outright; a table few states answer is a walk whose program loops: each pass a marker 11 finds the next input's cell and the state's marker its row, whose word puts it on the next state's, the zeros and removals of a pass keeping both in step | linear in characters | proved | linear in commands | linear in bits |
| Inject | finite lookup | one table block halved by `O(n)` conditional substitutions; from eight inputs a symbol holds several rows, expanded first; a table few states answer moves a state letter an input at a time, or by a bit of either half | linear in characters | proved | linear in commands | linear in bits |
| INTERCAL | parameterized tree | a shared expression competes with sixteen-row words selected by checkerboard masks | linear in characters | proved | linear in commands | linear in bits |
| Jumpless Language | linear lookup | input i is read into cell i, an absolute 48 or 49, and toggled so that it adds; the inputs fold into one index I = idx + 48(2^n - 1) in the first one's cell by doubling and adding; Copy +1 |0 1 runs table instruction I, a Move 1 for a minority entry, and Output prints the majority or minority character the pointer then names. A table symmetric in its essential inputs adds without doubling, so I is the count of ones over a table of the answers by count. From about n=7 a table instruction covers a block of 2^b entries (b up to 3): the cells hold a de Bruijn string of order 2^b, the instruction is Move to the block's window, and Output |*A adds the last b inputs' index L; a table few states answer walks them, the pointer being the state and Copy repeating an input's lines | linear in characters | proved | poly n in steps | linear in bits |
| Kiss | tree | S selects between halves, and SS(SKK) reads an ignored bit. Symmetric tables can share a level or use a [list indexed by set-bit count](kiss-profile.md). Where shorter, one term a level composes over the level's distinct subtables, its state a selector. A [stored lookup](kiss-lookup.md) absorbs the entries into two closures a level and reads between them | linear in characters | proved | linear in rewrites | T**2 in bits |
| kxgxyo | tree | a tree pushes a -48 for each test on its deepest path, so a node `a x z <one> r <zero>` tests its bit, and never leaves its one-branch, since each leaf prints its digit and spins in `z r` on a nonzero top; a stored lookup pushes the table first, in groups that sum to -1, so adding a group to the counter drops it and counts one down, then each further input drops half a group, and the last ones add to an entry that is a position in a de Bruijn string, read by a nested countdown; a shared route holds the subtable id on the stack and merges points with equal children by a loop adding w to every id but c; a table few states answer is walked instead, one loop round an input merging 2s + b into the next state's value | linear in characters | proved | linear in steps | linear in bits |
| LaserFuck | finite lookup | above six inputs the pruned tree races a weighted lookup; from eight a lookup rewriting one chunk of cells a grid row races both | linear in cells | proved | linear in steps | linear in bits |
| Line | linear lookup | the inputs move the pointer to their row, the first four of nine or more by strides a counter repeats; one strand writes the table and a scan finds the marked cell; small trees and complete ordered residual folds race it by area; a table symmetric in its essential inputs moves one cell an input and draws only its outputs by one-count; a small state machine is drawn once and looped over the inputs, held on the tape in any named order, where that is smaller | linear in pixels | proved | linear in commands | T log T in bits |
| Lorry | linear lookup | each input is depot k at 0 or 1; every test runs from depot 0, whose fuel is infinite, leaving exactly the bit in the tank; doubling loops fold the inputs into the row index in depot 1 and a nested chain withdraws each run of unchanged rows in one visit and adjusts the answer in depot 2 by each step of the table; the drained index then moves the answer to depot 1; a table few states answer is walked by one loop, whose pass looks the next state up and moves the inputs left down a depot in one round trip | linear in characters | proved | linear in steps | poly n in bits |
| Malbolge | exception | positional two-answer cells through sixteen inputs; at seventeen, each 15-bit prefix has a three-answer word and one shared spill slot; finite source space excludes some eighteen-input tables ([construction](#malbolge-bound)) | linear in characters | proved | poly n in commands | poly n in bits |
| Markont | parameterized lookup | an order's count is a decimal number holding 2^q rows; the inputs are the digits of three prices: B's picks the run of equal chunks whose block bids its slots' counts on A, a SELL's on A absorbs every slot above the selected one, and C's picks the row r, whose block pops 2^r bids a pass and leaves one on O; each count is the difference from the slot below mod 2^2^q, so the bids left are the selected rows plus a multiple no bit read sees; O's passes are popped by twos, so it ends at bit r, and two MARKET orders halt; a table symmetric in its essential inputs instead bids each input as a count through one SELL a run of equal outputs by one-count, and the last trade price picks the run's block; a table few states answer walks them, O's price being the state's code | linear in characters | proved | linear in steps | linear in bits |
| Minsky Swap | parameterized lookup | uniform ++/** runs; weighted stages index the higher essential inputs while the last one to three stay in scratch, and a cascade routes row pairs to four fixed leaves, or 4 or 8 rows into a ladder that adds their place in a shared sequence of answers to the scratch before a second cascade reads it; symmetric tables count set inputs; a table few states answer is walked, every input's stage entering one shared cascade and a second cascade returning to the next stage | linear in characters | proved | linear in commands | poly n in bits |
| moar cheese :3 | parameterized lookup | the queue holds pairs of answers, written as calls that re-enqueue themselves, with a name for each run of three used three times; doubling calls count dequeues while each input keeps one half, then the last bit decodes the remaining byte; interchangeable inputs drop entries of a count a class; a small state machine's states are named calls that redefine the inputs' own | linear in characters | proved | linear in commands | linear in bits |
| Monotonic Boolfuck | tree | shared subtables occupy tape blocks selected by the pointer; from five inputs a tree over the first inputs writes one word of rows and one reader jumps inside it; one loop walks a small state machine over the inputs, their halves in step if shorter | linear in characters | proved | linear in commands | linear in bits |
| Nandypants | tree | shared chains read and dispatch one bit at a time; from five inputs a competing layout stores the input bits, selects a shared suffix word by backward label and prints at a forward label | linear in characters | proved | sqrt T in commands | poly n in bits |
| Nybbleist | linear lookup | packs four answers per pushed nybble, jumps to the block the first inputs name, drops half the front per zero and shifts by the last two essential inputs; affine tables XOR selected inputs; a table symmetric in its essential inputs, the answer a function of their sum mod 16, adds them in X and jumps to the count's label; a table few states answer walks a labelled block a state, counting the inputs in the deque | linear in characters | proved | linear in steps | linear in bits |
| oBrainfuck | linear lookup | pairs of rows laid on the tape; a raw input sum walks to one under ordinal pairing, or over counts of ones, or tests parity; from eight a chunk updated between two counters races, as does a small state machine walked over the inputs, their halves in step if shorter | linear in characters | proved | linear in commands | linear in bits |
| OwO | linear lookup | four cells hold one chunk's answers and c0 the chunk index; laps joined by / each take one off c0 and add V[j+1] - V[j-1], and once c0 is 0 a / skips one lap and lands inside the next, so index i runs laps 1..i, i+2, i+4, ... and leaves V[i] plus a constant; the last two inputs then walk to the answer | linear in characters | proved | linear in steps | poly n in bits |
| Painfuck | tree | streaming branches read and halt at a leaf; from five inputs a word of four-answer values is walked to one, under forks on the leading inputs; shared residuals, affine sums and set counts cover structured tables, and a small state machine walks the inputs, their halves in step if shorter | linear in characters | proved | poly n in commands | poly n in bits |
| Piet | finite lookup | two-row strips of packed pairs; literal products; signed sums of the inputs; or a loop to the input's end over a wheel of three cells a state on the stack, rolled by the input and then by the turn that brings up, the third cell the answer; or, last inputs ignored, a counted walk: a ring of two cells a state on the stack, rolled by the input and then by the cell on top, the turn to the next state's pair, a whole lap added marking an answer; steps in a row, or one row looped by a pointer turn into the white row below | linear in codels | proved | linear in steps | linear in bits |
| Pilas | tree | a symmetric table sums its bits and one equality test per count prints that output; where shorter, a shared route holds the subtable id on line one's stack, adds each read byte times a stride to it, and merges points with equal children by a loop moving the id from c to its survivor; a stored lookup pushes the table as digits on line one, whose blocks a loop drops while line two, in lockstep, hands it one zero a block, and the last inputs add to a digit that is a position in a de Bruijn string; a table few states answer reads every byte onto the stack, and a loop folds each into the state until it meets the 0 below them | linear in characters | proved | linear in commands | linear in bits |
| Q-BAL | linear lookup | one attachment shifts the projected table integer by the row, shifts the answers by count by the count of ones for a table symmetric in its essential inputs (inputs that interchange only within classes share a weight, each class one digit of the row, and any table by the signed sum of its inputs where that is shorter), or sums the essential inputs for parity, then returns the remainder modulo two; complemented inputs can shift the contrasting prefix to the low end; a table few states answer walks them instead, one step's line queued an input in the program counter | linear in characters | proved | poly n in commands | poly n in bits |
| Qrain | tree | shared flag trees race a prefix that writes one word of answer flags; the suffix addresses a flag pair and supplies the ASCII tail; a table symmetric in its essential inputs walks 3 cells a 0 and 6 a 1 onto its output by one-count | linear in characters | proved | poly n in commands | poly n in bits |
| Quassaunt | tree | shared residuals read every input depth; a shared dispatcher selects child IDs from stored transition records; a table of few rows by weight is one answer string each set input tails by its weight | linear in characters | proved | linear in steps | linear in bits |
| REFRACTRAN | parameterized tree | the high inputs select a fraction whose numerator holds a chunk of rows, or three fractions select each child in a reduced decision DAG, whose levels test the inputs in the best of four named orders. Parity counts input exponents in pairs, and interchangeable inputs count on the prime 3, by a weight a class | linear in characters | proved | linear in commands | poly n in bits |
| Retrograde | parameterized tree | a single turn chooses one emitted child in either direction when its two functions match the siblings; backward ids are interned bottom-up; input bits and entry direction are restored, ordered setters precede the tree and the final cell carries the answer; a table symmetric in its essential inputs walks one cell a set input to its output by one-count | linear in characters | proved | sqrt T in commands | linear in bits |
| ROTfuck | finite lookup | every loop's cycle is 0 (mod 8), so its exit rotation is the same whatever its trip count | linear in characters | proved | linear in commands | linear in bits |
| S*bleq | finite lookup | projected bit or packed lookup against a hoisted tree in either polarity; where shorter, inputs are summed at weights of either sign through a cell a weight and the sum is tested against each change of its outputs; or each class of interchangeable inputs is counted in its own cell and tested class by class | linear in characters | proved | poly n in instructions | linear in bits |
| SendStuff | tree | distinct subtables share named nodes, with an anonymous single-use root; an Input node sends a 1 through `Subtract 49` and a 0 through `Divide 48`, `Subtract 1`; equal halves and constant chains read their bits unbranched; last-input identity/negation share the constant reader with a unary tail; from seven inputs one number may carry all of them, each digit turned into a factor of a power, and the table is one constant divided by it; a range of its remainders is tested by one division | linear in characters | proved | poly n in steps | T log T in bits |
| Shakespeare | linear lookup | parity sums retained inputs modulo two; a table is words of 2 to 9 rows on a character's stack, popped down to the row and halved to its bit, or, when shorter, one number packed by Horner's rule, divided by two to the row, mod 2; a table symmetric in its essential inputs packs its answers by count and divides by two to the count; inputs that interchange only within classes share a weight, each class one digit of the row | linear in characters | proved | linear in commands | linear in bits |
| SLOW ACV MAMMALIAN | linear lookup | a read chain banks each bit on array 16 and the dispatch's `DIGEST LEAPFROG` reads that sum as the slot address; up to eight pooled weights are CONSUMEd from planted cells, so they never read the sum and need not be multiples of the stride; from its slot every later slot runs (two tokens guarded, or one when packed for the known LEAPFROG reading, 512 rows per 765 slots at I/O 255), and the DIGESTs toggle the printed sum | linear in characters | proved | linear in commands | linear in bits |
| Smallfuck | parameterized tree | a pointer walk, whose flags step the pointer to the row's index, interchangeable inputs sharing a weight or all taking the least weights whose sum decides the table, a banded Davio tree and packed word lookup, its words walked back once, compete, as does one loop walking a small state machine over the inputs, two numbers' halves in step; suffix inputs fold the selected word down to one answer | linear in characters | proved | sqrt T in commands | linear in bits |
| Smu | tree | a node stores its halves under the input bit's own names and pushes the one the bit names as the next run's program, above seven skip runs except at the final byte, where the leaf takes the last bit; a node with equal halves is a pad; macros carry the repeated text, and a subtree two parents reach is one more when that is shorter; a fixed four-row dictionary races the shared tree from ten inputs; a small state machine is walked, a state a program, looping to one read at the input's end where every input matters | linear in characters | proved | poly n in commands | linear in bits |
| Sonata | finite lookup | one rule a minority row answers through four inputs, a constant the rest; beyond, the essential input bits double a unary row index in one rewrite each, and each index unit strips one entry of the table read at them; an entry may be a symbol that a rule rewrites to its four or eight rows, indexed the same way. At the Unicode name boundary, a fixed-name mask reads the same bits | linear in characters | proved | linear in steps | linear in bits |
| StackFlow | parameterized tree | a node pushes its 0 child on stack 1 and its 1 child on stack 2 and pops its input's stack, whose `0` pops 1 and `1` pops 2, so the child the input selects runs next; the subtable halves on each read, a leaf pushes its bit onto the never-popped output stack, which prints it, and pops an added halt-only stack; ignored inputs sit under garbage or a read input that is never popped past, or on the output stack, whose initial contents are not printed; from six essential inputs the table may instead be a stack's initial contents, popped once per unit of the high inputs' index, which a Horner counter builds in unary, doubling on each read, the last block's halves then picked by the low ones; a table few states answer has a rule a state, two numbers' inputs popped in turn from a stack each | linear in characters | proved | linear in steps | linear in bits |
| Stisp | parameterized tree | through four inputs minority-row equations may match the input list once; from six inputs the diagram races a fixed-size lookup, from eight one nested list of answer words a prefix; heads are named atoms or bounded literal pairs selected by native pattern equations; where two inputs interchange, or few weighted sums decide the table, a list of answers by class count or sum races them, one frame more | linear in characters | proved | poly n in rewrites | poly n in bits |
| Subleq | finite lookup | shared direct-jump residual DAG or projected bit or packed lookup; where shorter, inputs are summed at weights of either sign through a cell a weight and the sum is tested against each change of its outputs; or each class of interchangeable inputs is counted in its own cell and tested class by class | linear in characters | proved | poly n in steps | linear in bits |
| Suffolk | linear lookup | workspace-limited NOR cofactors share computed values; fallbacks count down from the row, in half or a quarter of the rows, or for a table symmetric in its essential inputs from their one-count over its outputs by count; a small state machine is walked a pass an input, the inputs' halves in step if shorter; a flag from the last byte suppresses incomplete records | linear in characters | proved | linear in commands | poly n in bits |
| Super SNUSP | linear lookup | all reads precede a finite literal/shift lookup; persistent stack operands survive the read and chunk phases; incrementing a read before its remainder complements that input; a table few states answer walks them in a loop, one remainder a step | linear in cells | proved | linear in commands | linear in bits |
| Taglate | linear lookup | each pass halves the packed leaves by one input; the last inputs shift the remaining leaf to its answer bit; a table of at most 39 subtables a level races a loop that drops the state's count of cells from the level's own | linear in characters | proved | linear in commands | linear in bits |
| Thue | linear lookup | one rule a row matches the read inputs through three; beyond, the table is the starting state, one character an entry, and the bit read rewrites every adjacent pair to one of its two members, so the state halves per essential input and the last character is the answer; an ignored input's round reads its line and deletes it; the rules never overlap, so the language's random rule choice has nothing to choose; a table few states answer is walked instead, two rules a state, one rewrite possible at a time | linear in characters | proved | linear in rewrites | linear in bits |
| Trml | tree | the bits follow a prefix tree whose root keeps one child per bit; a repeated subtree is a one-character name expanded at the root, a left fold of one two-bit operation needs only its rows, and through five inputs minority-row rules race both | linear in characters | proved | poly n in steps | linear in bits |
| Tubes | linear lookup | row 0 writes a cell per table entry. The double splitter exit starts the memory walk for a 1, with w - 1 double cells completing its weight w. Both arms set the cell to 1 before merging. An ignored input is a bare read; a table few states answer is walked, the pointer's lane being the state and the memory pointer the count | linear in cells | proved | linear in commands | T log T in bits |
| Turing Code | parameterized lookup | every input is a 1 or 2 cell on the tape; R erases the leftmost unread one and K or D sweeps the table with its bit, decoding each cell's block or keeping the rows at even or odd live places, so one row is left for C to print | linear in characters | proved | linear in steps | linear in bits |
| Unary | tree, cap | decision tree on reads less 48; constants loop on the final digit; a table of one input adds 2 to it until zero, which only an even code reaches | 2**T in characters | lower bound | poly n in commands | poly n in bits |
| Underload | parameterized tree | equal-width input programs leave one selector apiece; dense tables take a drop list whose selectors double into r drops over the essential inputs, an entry holding one answer or the code of four; a table symmetric in its essential inputs leaves the selectors undoubled and lists its outputs by one-count; in the promise tree each node stores both branches as strings and the selector evaluates exactly one, while a constant leaf discards unused selectors except in named AND/OR and threshold-2 tails; a repeated subtree is pushed once and carried above the next selector, and the plain tree stays a candidate; a table few states answer walks them from the last input, a state being its number of drops and one step's string repeated an input | linear in characters | proved | linear in commands | linear in bits |
| Unlambda | tree | each half is a `d` promise, forced by the `?` test that selects it, since an argument spelled inline would be evaluated before the application; the shipped node instead returns `s` over its selected promises, so a repeated subtree bound once as a promise reaches every half below, and the plain tree stays a candidate; dense tables ship a flat list of one-character row pairs, indexed by doubling; a table symmetric in its essential inputs ships its outputs by one-count, each one dropping an element | linear in characters | proved | linear in steps | linear in bits |
| Unsquare | linear lookup | the first (n-3)//2 essential reads branch on a half of the table, each branch pushes one O/I per row, reversed, and the remaining reads pop their bit's weight in cells off the top of it | linear in characters | proved | sqrt T in commands | linear in bits |
| Vertical bar | parameterized lookup | the table's complement is written one cell an index below the inputs' start; each input of weight w writes its bit and, on a 1, detours through the second row to move the pointer w cells down; the last ? reads the complement and enters a loop that writes the answer back and stands still; a table few states answer is walked by a grid with two or three rows a state, the inputs and an end mark loaded on the tape | linear in characters | proved | linear in commands | linear in bits |
| Very logical esolang | tree | a repeated subtree is bound once at its immediate dominator; the basis has no K, so the ? that drops a branch drops its copy. A [stored lookup](very-logical-esolang-lookup.md) packs each half of its entries into a closure a level and reads between them; a lookup's E and every V walk all rows. A table symmetric in a run of inputs keeps a window of its outputs by one-count, a read dropping one end. A walk keeps the state as a selector that puts its next state ahead of the entries it passed over; the answer prints and one read at the end of input erases what is left | linear in characters | proved | linear in rewrites | linear in bits |
| Vines | parameterized lookup | writer vines climb the table in paired columns and write F to each 1 row's cell; the inputs, seeds 0 or F, shift to their bit of the cell address, fold into hex digits by NOR merges and NOTs, and nudge the reader's pointer one digit each; the reader blooms its cell and writes it to the last cell, where the halt's plane dump shows it; a table that at most 15 states answer, the inputs read in order or their halves in step, from either end, races a walk: inputs and moves are written to cells, and a state digit reads its next value at (state, input) once an input | linear in characters | proved | linear in steps | linear in bits |
| Whitespace | linear lookup | inputs build 2**index; dividing one packed literal exposes its answer bit A complemented input multiplies by 2-x instead of 1+x; a table few states answer keeps their moves in the heap, a state being an address, and may hold inputs on the stack to take two numbers' halves in step. | linear in characters | proved | poly n in commands | linear in bits |
| Would you rather read IRC logs while dying in a trench or die in a trench while reading IRC logs? | linear lookup | each input that reads 1 resumes layer 1 for its weight in `^`, so layer 1 stops on the row's entry for `!` to push; the table is one line layer 0 runs as junk pushes or, in fewer cells, rows that layer 0's code winds around; a table few states answer walks them, layer 0's row being the state and layer 1 counting the inputs | linear in cells | proved | sqrt T in commands | poly n in bits |
| Yayimhere-like esolang II | tree | the input digit, Church 49 or 50, swaps the two continuations that many times; its sibling remains as an argument. The output leaf places unused arguments after Church 257. A nonconstant symmetric table from two inputs uses a [list indexed by set-bit count](yayimhere-profile.md); from three inputs a shorter [pair tree](yayimhere-profile.md#pair-tree) ships instead, from six with leaves that code two or four rows; a table [few states answer](yayimhere-profile.md#states) repeats one reading term | linear in characters | proved | poly n in steps | poly n in bits |
| ZTOALC L | linear lookup | the pointer walks line numbers that never repeat, by a local rule or by evenly spaced slots visited p apart modulo q, p/q just over log2(3/2), which [repeat none](ztoalc-l-walk.md); each line it steps from holds a command and any other jump if 1; the commands write one cell of t per sum of the first k inputs, whose v[input] += w weights are the row number or signed_sum, and shared arrays of 48 and 49 read the last n - k, 2^(n-k) growing like n, so T/n cells of O(n) characters are O(T) | linear in characters | proved | linear in lines | linear in bits |

<!-- PROOF-STATUS:END -->

## Exceptions and walls

- Befunge starts with an empty stack and a fixed 80×25 byte grid. Padding
  shorter source to the playfield gives at most `256**2000 = 2**16000`
  initial grids. With stdin restricted to the input bits and randomness
  fixed, each grid computes at most one truth table at a given arity.
  Fourteen inputs have `2**16384` tables, so some have no program.
  Unbounded stack integers and self-modification add no initial states.
  Thirteen is therefore the exact maximum total arity. The shipped
  six-bit printable-ASCII lookup meets the byte-source arity bound given in
  the [generator ledger](#generator-ledger). For row `r`, it reads cell `r//6`,
  subtracts 32 and divides by `2**(r%6)` before taking modulo two. The three
  binary digits of `u = r%6` build the divisor as
  `(1+u%2)*(1+3*((u//2)%2))*(1+15*(u//4))`, without a loop. Enlarging the torus
  or supplying the table as extra input changes the generator contract.

- Malbolge has 59,049 source cells and exactly eight valid decoded
  instructions at each occupied cell.  Including shorter programs gives fewer
  than `sum(8**k for k in range(59050)) < 2**177148` distinct programs, while
  the 18-input domain has `2**(2**18) = 2**262144` truth tables.  One program
  computes at most one table, so some 18-input tables have no Malbolge program;
  no generator can be total under this interpreter's language semantics.  The shipped
  construction is described in the [Malbolge summary](#malbolge-bound),
  which gives the collision-free packed address map.

The former exception, `%^2^-1`, left with its language. Every row outside
these exceptions is `Total`, or theoretically total past the resource
ceiling below.

### Resource-ceiling audit

The remaining `cap` rows do have a uniform lift argument.

- Unary's tree is finite at every arity. Removing the
  raw, work and gzip screens and this construction’s nine-input guard
  permits every encoding.

### Retired resource ceilings

- 6-5 left when its walk stopped
  spending a label per input.
  `8n` names the n-th `4` of the program and the operand characters stop at
  35, so a walk that branches every bit with its own jump ends at 35 inputs;
  the looped walk (`_six_five_looped`) marks each row with its 2-adic
  valuation in sixes, and a bit's advance is a loop to the first row past
  the pointer whose mark reads zero — the first row whose valuation is
  exactly `n-1-i`, which is the row `2**(n-1-i)` ahead, because the pointer
  stands on an even multiple of that stride.  The marks are kept at
  `6 * (v - (n-1-i))` by `n-1` decrement passes before the first bit and one
  increment pass after each, so every loop tests a sentinel or a zero and
  the label bill is the loop count, sixteen.  The marks sum to `2**n - n - 1`,
  so the program is linear; every row of every table at seven inputs and
  under has been executed, and the dispatch reaches the loop only past 35.

<!-- PROOF-TOTALS:START -->

Accordingly, this ledger records 105 theoretical totality arguments and
two exceptions under the source-embedded contract.

<!-- PROOF-TOTALS:END -->

Each exception is a proved obstruction of the language, not an open gap.
Every other row is `Total` or theoretically total past a resource ceiling.

## Ordered reads without retained inputs

Call a layered construction input-forgetting when, just before each read,
its data store and pointer depend only on depth; the control location carries
the residual function. Ordered reads alone do not imply this property:
`,>,>,<<.` reaches one cursor with four stores after two reads.

- BrainIf's ordinary residual DAG satisfies it. Its first input cell is zero;
  before each later read, `if 48 increment` maps the prior Boolean byte to 49.
  The next input overwrites it. OR with trailing ignored inputs instead keeps
  its answer beside a scratch input cell, outside this input-forgetting model.

After `k` reads, distinct residual functions require distinct states: equal
states would execute identically on every common suffix. At depth `k` there
are at most `min(2**k, 2**(2**(n-k)))` distinct residuals. Intern equal pairs
bottom-up to attain this bound level by level, with one node per distinct
cofactor. No order search is needed; all pairs visited number below `T`.

The worst-case total node count is `Theta(T/n)`. Let `r` be maximal with
`2**r+r<=n`. For remaining depths through `r`, the double-exponential counts
sum to at most `2*2**(2**r) <= 2T/2**r`. Larger remaining depths have at
most `T/2**s` nodes and sum below `T/2**r`. Since `2**r>n/4` for `n>=4`,
the total is below `12T/n`. For a matching lower bound, at remaining depth
`r+1` assign every prefix a different zero-padded rank as its residual table.
There are `T/2**(r+1) >= T/(2n)` prefixes and enough different residuals
by maximality of `r`; every input-forgetting realization needs that width.

- BrainIf's full-input DAG emits at most four lines per node, three at the
  root; placing a node before a child removes one goto. Destinations have
  `O(n)` digits, so the worst-case source is `O(T)`. Shared output tails add
  constant text. The ordinary zero tail builds 48 on a zero cell; OR prints
  its known zero byte directly. All gotos go forward.
  Interning and writing the labels cost `O(T)` in the repository's
  `Theta(n)`-bit table/index word model. This does not assert linear bit work.

  The public generator uses a read chain for constants. For other tables the
  DAG competes with the suffix-word layout from eight inputs;
  width requests use the tree/spatial construction. The
  [research tests](../../src/esolangs/languages/brainif/tests/test_brainif_research.py)
  pin the three-input savings in source characters and executed lines against
  the tree. They exhaust every row through three inputs and check constants,
  parity and seeded tables through six inputs. Full-store boundary checks
  confirm erasure before ordinary input-cell reuse. Every default run consumes
  `n` inputs. The [generator ledger](#generator-ledger) gives the command
  bound, and the [Boolean tests](../../src/esolangs/languages/brainif/tests/test_boolean_brainif.py)
  also check trailing ignored-input layouts.

## Execution locality

Let `B(k)` hold every source symbol a run of at most `k` commands can read,
on any input and any program. If `B(k)` is fixed by geometry, not content,
then the symbols outside `B(K)` never change an output, `K` being the most
commands any generated program takes. Each of the `2**T` tables then needs
its own contents in `B(K)`, so `|B(K)| log2(c) >= T` for `c` symbols.
Each language's own tests check its generator against its floor.

- Bitwise Cyclic Tag runs its program cyclically from the first bit, one or
  two bits a command, and deletes at most one data bit: `3K >= T`.
- Blindfolded Arithmetic runs its instructions cyclically from the first,
  one a command, without literals. That is 864 forms (`v0 = v1 op v2`):
  `K >= T/9.76`.
- Bifunge starts at the top-left corner and moves one cell a command.
  `K` commands reach `(K+1)(K+2)/2` cells of sixteen symbols, so
  `K >= sqrt(T/2) - 2`.

- A Painter Ant runs its instructions cyclically, one of ten letters a
  command: `K >= T/log2(10)`.
- Cyclic tag halts only on an empty queue, so every bit a run appends is
  deleted within it. A `K`-command run appends only productions `0..K-1` of
  length at most `K`, and its queue holds at most `K` bits: `(K+1)**2 >= T`.

Their ledger bounds match these up to a constant factor, except cyclic tag's
`T**(2/3)` blocks, which keep the smaller size: a split near `n/2` reaches
`sqrt T` at linear size ([limitations](../limitations.md)). Clockwise and Tubes
move one cell a command from one start, a ball of `2K(K+1)+1` cells of at
most `2**21` symbols: `K >= sqrt(T/42) - 1`. Back's beam wraps and `+` moves
two cells, halving that. These floors are `sqrt T`; their generators are
linear. The bound does not cover a far jump (matched brackets, goto, calls),
a command that reads an unbounded token, or data the source seeds without
a command (Taglate). Rewriting
has no such floor: one Sonata rule per row, `row->=answer`, answers in two
steps from `(n+5)T - 1` characters, so its linear steps buy linear source.
Thue ships these rules through n = 3. Sonata and /// write rules for
the minority answer only, then default to the other, through n = 4.

## Computational class

Every language has a proof of its class: 93 are
[Turing complete](turing-completeness.md), each with a compiler that runs, and 17 are
[weaker](weaker-classes.md). For those [halting costs](halting-cost.md) from logarithmic to
exponential memory: it is EXPSPACE-complete for Decleq and Vines, EXP-complete for Circuit Diagram with functions and PSPACE-complete for
Flipscript and Smallfuck. [80 of the 93](efficiency.md) run Turing machines with a polynomial slowdown, and
[some need only one number](fewest-resources.md).

Where that contradicts the wiki or answers a question it leaves open:

- !dragon!eater!67!loves!eating!children!, 2D-Reverse, Bleh, Collatz Multiverse,
  Combientièm, EGL, Fargo, IRC trench, Monotonic Boolfuck,
  SendStuff, Shakespeare, SLOW ACV MAMMALIAN and Very logical esolang are
  [Turing complete](turing-completeness.md): each runs every two-counter
  machine.
- Decleq is [not Turing complete](weaker-classes.md#decleq), though it is in that category:
  no value is ever above the greatest in the source and input, so it is a finite-state
  machine.
- Forbin is [Turing complete](turing-completeness.md#the-other-languages), not a
  bounded-storage machine: its functions are values. So is oBrainfuck, which its page has
  as a to-do.
- Vines is [finite-state but not total](weaker-classes.md#vines), which its talk page asks.
- IEBEL is a [finite-state machine](iebel-finite.md).
- im a queue is [Turing complete](turing-completeness.md#im-a-queue), which its page has as
  unknown.
- Vertical bar is [Turing complete](turing-completeness.md#vertical-bar), which its page has
  as unknown.
- kxgxyo is [Turing complete](turing-completeness.md#kxgxyo), which its page says is not
  established.
- Jumpless Language is [Turing complete](turing-completeness.md#jumpless-language), as
  its page says; the page's own Turing machine step also runs (revision 208246).
- cheeseburger is [Turing complete](turing-completeness.md#cheeseburger), which its page has as
  unknown, though whether it halts is decidable: what it prints is not.
- Qrain needs [one cell](turing-completeness.md#qrain) for that, which answers its
  page's question.
- Globe runs Turing machines [with a logarithmic slowdown](globe-turing.md), which
  its page conjectures.
- Lorry runs Turing machines [with a polynomial slowdown](lorry-turing.md).
- Circuit Diagram's halting is [decidable and ignores the
  input](circuit-diagram-halting.md) under this package's reading, in which
  functions do not recurse. Without functions a run halts within one generation more than it has
  wirings, or never. With them that still holds once a diagram parses, but whether it does is
  [EXP-complete](circuit-diagram-halting.md#with-functions): nested calls compute widths.
- COD's halting problem is [decidable](cod-halting-decidable.md) under this
  package's reading, in which cods that meet raise: each cod is a one-counter
  machine. [Its class](weaker-classes.md#cod) depends on the input: exactly
  finite-state on bits, and more than a one-stack machine in part on large numbers.
  It tells any semilinear relation of two numbers. Of three it tells those whose
  boundaries, for each residue of the first, fit one of three families: not `z = x + y` or `z = |x - y|`.
  Whether some input makes a program halt, or run forever, is [undecidable](cod-emptiness-undecidable.md).
- Clockwise is [weaker than a one-counter machine](weaker-classes.md#clockwise), which
  its page calls it. Whether some input makes a program halt is
  [decidable](halting-cost.md#some-input), though the input is read again and again. BFStack, Bifunge and Minsky Swap are as strong as their pages
  say.
- Backstroke has a [finite set of instructions](backstroke-open-problems.md) that is
  Turing complete, which its page asks for. Its other open problem, the longest run in
  a program without blanks around it, is 33 steps for five instructions.
- StackFlow is Turing complete with [three stacks](stackflow-stacks.md) and
  finite-state with two, which its page asks. If rules may push anywhere, two can
  grow, but [whether they halt is decidable](stackflow-stacks.md#halting-is-decidable). A
  run that halts can be [as long as Ackermann's function](stackflow-stacks.md#how-long-a-run-can-be).

## Scaling status

These verdicts describe shipped generators and exemptions from the measured
size regression. The `O(T)` target and how a gap closes are in
[limitations](../limitations.md#scaling).

<!-- SCALING-STATUS:START -->

| Language | Totality | Generation time | Output size |
| --- | --- | --- | --- |
| Befunge | Exception | Linear | Linear |
| Malbolge | Exception | Linear | Linear |
| Unary | Cap | Language lower bound | Language lower bound |

<!-- SCALING-STATUS:END -->
