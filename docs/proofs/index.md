# Boolean-generator coverage proofs

Construction summaries use `T = 2**n` table entries; logarithms have a
fixed base unless specified. Detailed derivations and research history are
archived in Git at `0f581315a:docs/proofs/`. Executable proof tests remain.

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
  a value bit, or `T/2` of two, each with an address and a sign
  ([proof](line-sharing.md#execution-and-written-workspace)). Trees write two bit cells.

The ledger records coverage of every `2**n`-bit table for every finite `n`.
“Total” means mathematical coverage. Ignore explicit digit, instruction,
line, tape, route-width, work and generation-time guards when lifting them
leaves the construction unchanged; invalid tables are outside the domain.

The sweeps in `tests/generators/` seek counterexamples; they do not prove the
coverage arguments.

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
separate, registry-wide scaling contract the project enforces. It measures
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

## Proof schemes

**Decision tree.** Recursively split the table on an input. A leaf emits its
table bit; an internal node reads or tests that input and selects the matching
child. The recursion measure is the number of inputs left, so it terminates
after at most `2**(n+1)-1` nodes. Folding equal children, permuting inputs, or
choosing a greedy order changes size, not coverage. This proves every finite
table for the generators marked `tree`.

**Minterms.** For each row whose output has the chosen polarity, emit the
conjunction of that row's literals, then combine the terms by the language's
Boolean sum/selection operation. There are at most `2**n` terms of length
`n`; complements handle the opposite polarity. This proves every finite
table for the generators marked `minterms`.

**Finite lookup.** Encode the `n` input bits as their row number and emit the
finite table, or an equivalent chunked/DAG lookup. Index formation takes `n`
steps and the stored lookup has at most `2**n` entries. This proves every
finite table when the language's addresses or program integers are unbounded;
where this repository imposes a finite ceiling, the row is marked `cap`.

A generator carries a ceiling exactly when some table inside the contract's
arity range cannot finish under the suite's budget on an audited axis --
output size, build time or execution time -- by the shipped construction,
and a uniform lift (below) proves the program exists without it. The
ceiling is one named constant; reaching it refuses, never truncates. A
construction that is polynomial in the table and inside the budget gets no
ceiling: super-linear growth there is an open scaling-audit cell for the linearity
contract to hold, and a ceiling would hide it. A refusal with no lift
argument is `exception`, not `cap`. Audited across every one:
every other arity threshold is a route switch to a total construction or an
unreachable invariant guard.

**Parameterized tree.** A no-input language receives each bit through an
equal-width replacement of its run. Embedding the runs at the internal
nodes of a full decision tree gives the same induction as `tree`; equal width
prevents program length from becoming an extra input. A generator may use a
smaller arithmetic construction, but the full tree is its coverage witness.

**Parameterized lookup.** A no-input language embeds each bit once through
the same equal-width replacement, and the embedded bits address a finite
stored table instead of routing a tree. Index formation is one embedding per
input and the table has `2**n` entries, so the `finite lookup` argument applies
unchanged.

**Parameterized construction.** A language-specific arithmetic or geometric
construction that embeds each input once and is proved total by its own row's
qualification rather than by a scheme above.

**Linear lookup.** A finite lookup whose emitted program is also linear in the
table length. Coverage follows from `finite lookup`; the label only records
the size result.

**Reduction.**  `essential_inputs` projects away ignored inputs. Solving the
smaller table and restoring the omitted, equal-width placeholders preserves
every row. This is only an optimization unless the cited inner construction
is itself total.

**Size dispatch.** Some lookup rows ship a folded decision tree through a
fixed crossover (normally `n <= 4`) and a lookup above it. Each route is total
on its own domain; the lookup carries the universal claim, so the tree is a
size optimization rather than part of the proof. A width-constrained build
may take the tree at any arity.

- Container's default also races packed word differences from four inputs.
  Its workspace bound counts the emitted program's live values.
- Suffolk competes with a NOR cofactor DAG within its workspace ledger.

- Befunge reads one grid cell per table entry with `g`, or walks a state machine's.

These generators keep no unconstrained tree route and have no subtree to fold:

- 2D-Reverse: At three inputs parity ships a sum, smaller than the lookup a one-input table ships;
  the cleanup's fixed rows outweigh what the diagram saves there.
- A Painter Ant: Its answer strip is smaller than a tree at every arity.
  An ignored input costs a bare `SN` through `input_weights`.
- B-tapemark: Leaves the table on the program grid and moves the marker to its
  cell; the tree serves one input, and two in the `old` dialect.
- Bifunge: Two combs push a chunk of the table and a shared mux picks its bit.
  An ignored input costs sixteen commands through `input_weights`.
- bit~: Lands the pointer on one tape cell per entry and walks the bit home.
  Indexes the projected table it is handed.
- Bitwise Cyclic Tag: Has no branch to fold a tree into: commands run in a fixed
  cyclic sequence. Its blocks' length does not depend on the table's values.
  An ignored input costs a bare `0`.
- brainfuck: Lays the table on the tape and moves the head by a sum of the inputs.
- Circlefuck: Deletes entries before the indexed one and prints what remains
  under the pointer.
  Tabulates only essential inputs.
- Collatz Multiverse: Marks one line per table row, or per weighted sum where
  inputs interchange.
  Tabulates only essential inputs.
- Container: Times one read a pulse into a threshold sum, a packed word or a
  walk of the table's states; no rule branches on the inputs.
  Tabulates only essential inputs.
- Cyclic tag: Alternating table-bit and empty productions select the indexed
  answer.
  An ignored input costs an empty rule.
- ///: One rewrite rule per row that answers 1 turns the inputs into its
  answer, raced at every size; a repeated subtable gets a rule naming it once
  its spelling outweighs the rule.
  An ignored input costs an `X`-deleted bit through `input_weights`.
- Subleq: A packed decoder selects the indexed table bit.
- EGL: Paints one cell per entry and walks a pointer to it.
- Emblema: Counts one test a row, or a cell of rows, up to the index its
  inputs build. A table symmetric in its essential inputs is tested by count,
  parity included. The shared route, taken only where strictly shorter, has a
  line a level and jumps on a code, so a one-dependency table folds without a
  tree.
- Fish: Reads one grid cell per table entry with `g`, or walks a state machine's.
  An ignored input is read and popped with `i~`.
- Forbin: A loop over the suffix masks counts the other inputs down to the row's,
  or a walk steps a state.
  An ignored input is read into the scratch name through `input_weights`.
- im a queue: Enqueues one word of the table whole and lets the low inputs' zeros
  pick its entry; an instruction cannot be jumped over.
  An ignored input costs a bare `;`.
- Inject: Halves one table string per input in a loop, 92 characters past the
  table. From seven inputs a symbol of the string holds up to eight rows.
- Globe: Halves all the table's rows by one input at a time in one state, and
  prints from the row left.
- INTERCAL: Takes a bit of each two sixteen-row literals, then one of 32 such
  bits, with a mask for each five inputs.
- Jumpless Language: No instruction branches: it stores one cell a 1 row, or one
  line 32 rows, and adds each input's weight to the address.
- moar cheese :3: Queues the answers and lets each input keep one half; it has a
  tree too, but three inputs save too little on it to show.
- oBrainfuck: Lays the table on the tape and moves the head by each input's
  place, or rewrites a chunk of it in place a step at a time.
  `essential_inputs` drops ignored inputs; a constant table prints its bit.
- Piet: Packs row pairs into strips one pointer crosses, or compares one signed
  sum of the inputs.
- Shakespeare: Recalls the table from a stack, one entry a row, or six rows a
  word.
- SLOW ACV MAMMALIAN: Its sum names one fixed-width slot per row whatever the
  table says.
- Sonata: Counts the row in the 1s of a doubled index and strips one table
  entry per 1.
  `essential_inputs` halves degenerate tables; the fold discriminator in
  `test_schemes.py` records this exception.
- Thue: Makes the table its starting state and rewrites every adjacent pair down
  to one per input; [every order of the rewrites](thue-order.md) answers alike.
- Trill Gag: Keeps one cell per row, reached by its colex rank within its
  count's parity lane, or one cell per count where the count alone answers; an
  ignored input's weight still moves the pointer.
- Turing Code: Lays the table on the tape and halves it with one sweep per
  input. An ignored input is erased unread behind a `3` cell.
- Unlambda: Lists the outputs, one element for up to four rows, and each read drops
  those its input rules out.
- Unsquare: Pushes one stack cell per two rows and pops the row index off the top.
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
its argument. The Evidence column says what backs it:
`proved` (an argument for every table), `measured` (on the supported domain;
no invariant bounds it) or `lower bound` (the language forces it). Exactly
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
`log T`-bit values) at most x2.5; `T**2` (a pass over the table an entry)
must read above x2.5 and at most x4.5, so a linear or `T log T` reading
fails it as an overclaim. [Locality](#execution-locality) bounds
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

- INTERCAL's T-dependent work was hidden by parity.
- 6-5's T-dependent work was hidden by parity.

<!-- PROOF-STATUS:START -->

| Generator | Proof | Qualification | Scaling | Evidence | Execution | Workspace |
| --- | --- | --- | --- | --- | --- | --- |
| !dragon!eater!67!loves!eating!children! | parameterized tree | input setters leave each W_i = [M_i, F_i, W_i+1] with M_i empty iff the input is 0 and F_i = [E]; a node tests M, then F, runs one child inside W_i+1 and leaves W_i = [W_i+1]; a leaf leaves L empty iff the answer is 0; the tail walks to W_n and back to W_1, the start queue's front, leaving it empty iff the answer is 1, and every layout ends with the current queue there; no program enters a queue that : doubled, moves above the start queue or dequeues an empty queue; where shorter, a chunk's items, one an answer, are kept, dropped, swapped and doubled into the next's while a count at the queue's front lasts, the inputs set that count and a second beside the items, each input doubling its count and adding its bit, and one loop rotates the items by the second count, at most 2**7 each (past 14 inputs the first ones fork into chains and each input marks its unit or rotates by half the items left); a table few states answer is one loop over the inputs, held as one queue beside the one-hot state, each pass rotating the state by its input and building the next | linear in characters | proved | poly n in steps | poly n in bits |
| /// | parameterized lookup | one rule a row that answers 1 rewrites the inputs to its answer where they are few; elsewhere binary-to-unary substitutions form the row index; nested rules and a fixed macro expand run sweeps over one-character entries before decoding one answer; where few weighted sums of the inputs decide the table, set inputs leave their weights and the sweeps index the answers by the sum | linear in characters | proved | linear in steps | linear in bits |
| 1 + i | tree | a node pushes its two child functions and B? invokes one; a leaf reads the last input, and constants drain the remaining inputs; where shorter, a stack holds a number for every four rows, one of sixteen named words or, where shorter, a copy of the number before and up to three commands, every value held 0.04 clear of a sign change, under one loop that drops as many as the index of the other inputs, or inputs are summed at weights of either sign and the sum is compared with each change of its outputs, or one function steps a state machine once an input | linear in characters | proved | linear in steps | linear in bits |
| 1-866-025-4037 | tree | ? selects a half, ? k k k discards the choice on equal halves, and a bare bit prints; or, in a flat list of one combinator for two rows each, the inputs but the last drop those before the row's, and arguments put after it read the last and print. Where shorter, a list of answers is [indexed by set-bit count](phone-profile.md) or another weighted sum, or a state machine's step is applied once an input | linear in characters | proved | linear in rewrites | linear in bits |
| 2D-Reverse | parameterized lookup | from five inputs read also raced: four rows a cell of memory 1, two pairs, the first rotated into the vertical by C before the second is written in the horizontal by + and = (XOR with a (2, 0) mask under pointer 2); the second input read's block turns the cell by C on a 0, bringing the first pair back to the horizontal, and the first's X picks a lane whose x chain, + and CC shifting the value between tests, tells the pair's value apart; the input row leaves each input's cell (1, 0) or (0, 0) in memory 1 and pointer 1 on a zero cell; two interleaved serpentines, one climbing and one descending, write stored bit (r, c) into memory 2 at c west of the east column and r up, by + on that zero cell and a swap, each stepping over the other's turns; each read input's block turns north on a nonzero cell and south on zero, moves pointer 2 on one path only, and its x turns the two paths back west together because pointer 1 still holds the input; so pointer 2 ends on the row's cell; pointer 1 steps onto the fresh cell (-1, 0), and a loop under the drawing swaps the row's cell in, tells 0 from either sign of 1 by x, swaps a 1 back and marks the cell (1 + answer, 0); or two rows a cell of memory 1, as (0, 0), (0, -1), (2, 0) or (1, 0) up to sign, the inputs waiting in memory 2: an s swaps one in for its X, back out while pointer 1 walks, and in again for the x that joins the paths, a long walk north or south testing its input again; the last read input's walk crosses from one half of the memory to the other, the first read input's block comes last and its X picks one of two lanes, each swapping the input out and testing its own answer in the cell; or the diagram: level d's X sends input d's 0 north and 1 south, a child's edges meet on x heading north on a nonzero cell and south on a zero one (+ on the lowest edge, C on the rest, + between joins), the spent cell is never read again, and constants run on to the last level, whose two paths leave with pointer 1 on the fresh cell (n, 0); or the sum: each run of inputs of one size of weight embeds on one cell, CC negating it between two of opposite signs, and a ring of two rows runs its payload once a unit of the count, its x telling the way in from a lap by the laps counted on the cell's horizontal value; the payloads step pointer 2 along the answers by sum, and the swap brings the answer onto a fresh cell past the counts; every route then cleans up: each exit brings the answer onto a cell no command touched (pointer 1 onto a fresh cell, or s after pointer 2 steps onto a fresh one), a loop through X on that zero cell marks it by the answer and turns the pointer back; run backward, + heading west takes off what it added heading east, 1 and 2 step back, s and = are their own inverses, C turns the other way, mirrors send a reversed path back along itself, and X and x read the same cells both ways since the mark is on none they read, so the run returns to $ with both memories zero but the mark, and a route of its own west of $ leaves the answer on (-1, 0) of memory 1 with both pointers there, heading west, one dump an answer whatever the table | linear in cells | proved | linear in steps | T log T in bits |
| 3x | finite lookup | Set inputs pop their weights, the row's or a sum's a few of which decide the table, from the reversed answers, or from entries of two rows, where loops pop whole blocks; a table few states answer stores their moves as variables and walks them; raced after those, one character a row, 3 for a 0 and ^ for a 1, so a run of ones and the zero above it is one entry on a deref chain w1 = 3, w(k+1) = 3 - 3w(k) that a loop over the longest run sets, standing down where that run's square exceeds T; Horner over every input, key 3 holding -1/2, leaves -2 times the row number on the stack, and a walk of that many rows steps the top entry back by (3 - t) / 3 and pops it at 0, the answer 0 exactly when the top is 3; a weight-one input before any larger weight stores its entry under the bit instead of popping a pair. | linear in characters | proved | linear in commands | linear in bits |
| 6-5 | finite lookup | a walk over cells of four rows, adjacent and written leftward to where it starts or spaced past a home mark, whose first inputs run to a block's mark and whose last two add to the cell, by two fixed codebooks (a de Bruijn torus and a frozen one) and, adjacent, for the table with its last two inputs negated or swapped and its answers complemented, then a straight-line decoder with forward jumps only brings every value that answers 1 to one value, races a state machine's loop and a walk along the answers by weighted sum; past its labels, the same walk along the table, by conditional steps that need none | linear in characters | proved | linear in commands | linear in bits |
| 67tag | parameterized tree | shorter of the tree below and the tree over the first n-k inputs (k = 1 to 4) whose leaves each enqueue an even skip into one shared run of answer leaves, a de Bruijn run or the distinct sub-tables overlapped, the last k inputs' skips picking the leaf; the inputs fill the starting queue; pass 1 turns each 0 into a skip fixed per input and drops each 1, pass 2 walks a next-zero tree by those skips, one read per run of 1s, and once the queue is empty each leaf enqueues and dequeues its own hop to the next leaf of its answer, so the hops' digits sum to O(T); the answer regions make [0] and [1] fixed points | linear in characters | proved | linear in commands | poly n in bits |
| _@/" | finite lookup | each read moves the data pointer 0 or its own offset to the right, so the column is the row index and the last move lands on its table cell; from six inputs the last two pick one of four table rows, and from about nine the cell is a letter for four rows, carried to a decoder where they pick one (up to about ten inputs that code runs along four rows of an 11-row tile instead of two, raced and kept only where shorter; from thirteen, two stacked bands of four letter rows, the first input picking one by a fixed band step, also raced); a table few states answer is walked by a block a state | linear in cells | proved | linear in commands | poly n in bits |
| A Painter Ant | parameterized lookup | embedded inputs walk by weight in gadgets that erase what they paint; lookups scan the answers in source, one row or folded over rows and columns; the folded scan runs mirrored so its last pass, at a second white cell in the walls' rows, also walks every ant into one solid white wall; every route walks the box all rows reach and gathers both answers onto one cell, white for a one, which the next pass erases; a tour then erases every other white cell and walks n's box, the folded scan's | linear in cells | proved | linear in commands | sqrt T in bits |
| artppeice | linear lookup | the first pass routes w counter words per set input of weight w into a counter queue closed by P, beside a queue holding the essential inputs' table, a word an entry, or a word two or four, which names the queue that expands it, the last one or two inputs' words then being passes of their own that also pick the entry; each pass dequeues both in step, and only the closing P puts a word ahead of the entry's digit in the printed queue, whose first word is then dropped; an ignored input is a bare read | linear in characters | proved | linear in commands | linear in bits |
| B-tapemark | finite lookup | the table stays on the program grid, a cell a row or, for a table read by its count of 1s, a cell a count; a stage per input writes the second grid's program, whose pipes move the program grid's marker to the cell; every swap but the last swaps straight back and the last lands on a detour that undoes the other reading's step, so one program answers under both readings of the step after a swap; verified by execution of every table at n=1..3 and sampled tables at n=4..12, sparse ones included, under both readings | linear in cells | proved | linear in steps | T log T in bits |
| Back | parameterized tree | the last cell is the answer; the tree holds the last tested bit there and clears every other input it reads or skips; equal halves pass; pair finishers compute the answer; or each top leaf writes a chunk of the table, two rows a cell, on cells right of the tree's inputs that hold one more input or its inverse, by turns, and leaves the pointer past it, each of the last inputs, read there, moves the pointer on by its place for a 1, and a chunk's length back is the row's bit, after which each answer walks back over the 1s the slide left to two set past the chunk, clears the chunk and keeps the answer there; a table few states answer is walked by a grid with two or three rows a state, the inputs and their marks loaded on the tape from the last | linear in cells | proved | linear in commands | linear in bits |
| Backstroke | parameterized tree | input i is [(0) 1] for 0 and [1 (0)] for 1, which moves itself over the next instruction so the pointer skips it, so one of two routers runs; block routers bring the half that holds the row's block next to them and lift it to pairs of Fredkin bools, whose indices more routers rotate; the block permutes the pairs and steps over them, and the last routers pick a pair the same way and lift it to run on the answers 0, 1 and 0, so the first left is the XOR of the two bools; a block stores its rows as the XOR of two bijections, one row's taking a spare false cell so that the rows' parity is free, and two blocks may share one bijection found by a capped exact search; a weighted sum of the inputs or a shared diagram ships when shorter | linear in characters | proved | poly n in steps | linear in bits |
| Befunge | exception | a row below the code, or after it on its row, through eighty answers, then rows of eighty, an answer or seven or six a character; past two kept inputs four answers a cell, at @ to O, the last two dividing it by 1+a and (1+b)^2; where the table's bytes fit ASCII under an offset, eight answers a byte, the last three dividing it by 1+a, (1+b)^2 and (1+c)^4; every cell ASCII and no line break; where few weighted sums of the inputs decide the table, one answer a sum; a table few states answer walks their cells, a state being its cells' column; ships through thirteen inputs; the ASCII grid excludes some fourteen-input tables | linear in cells | proved | poly n in steps | poly n in bits |
| BFStack | minterms | zero-based byte index, where a guarded decrement ladder applies the differences of answers on unwind; or a push of a code for each 2 rows, of which each input pops its weight, by groups up to a marker for the first ones, and one fixed two-way test turns the code on top into the answer; or the first inputs share one read in a loop over a tree of such codes, where a 1 pops one subtree and its header by a run or a search for the header, and the leaf inputs may join that loop, a 1 popping its weight in codes behind a sentinel that skips the other leaf closes, each cell popped or searched once | linear in characters | proved | linear in commands | linear in bits |
| Bifunge | linear lookup | folds each ASCII digit to one bit; two interleaved combs, or one whose leaves run out and back, push a chunk of the table and a shared mux picks its bit, a run of drops ORed into one or folded by a dead-end stub run out and back; a table few states answer is walked, the state's code on the stack over a 1 an input left | linear in cells | proved | sqrt T in steps | linear in bits |
| Bitdeque | parameterized tree | each input's setter, the last digit of a GOTO operand, lands its jump on an INVERT for 0 or the INJECT after it for 1, storing it at the head as itself, and a 1 kept at the tail or a jump sets the register back to 1; the tree's root may be the last input's setter itself, and a constant table leaves every setter's jump untaken; each node pops its bit from either end and jumps to the selected child, a repeated subtree standing once; a table few states answer is walked, a lane of commands a state and a 1 before each input to count them; from five inputs a tree over some of them may lead into a run of jumps, four or eight rows each, that land in the run itself: the pops left from there count out the rows as a number, halved down to the row, or land in a strip of 19 pops, a de Bruijn sequence holding each four-row word once, which the row's zeros count into; from ten inputs a word may hold ten rows, seven inputs counted at the head and popped in tens, a ten moving the run a block of words on and the pops past the last ten the row | linear in characters | proved | linear in commands | linear in bits |
| Bitwise Cyclic Tag | parameterized lookup | Cyclic tag's blocks, compiled one 1c a production bit and a 0 a production: the high inputs' zeros carry a marker to one block of answers, the low inputs' zeros delay its read, and one answer meets a production that appends a 1, one every B phases, so no block pads to align, a payload ending one 0 after its last 1 and an all-zero block empty; on few inputs, and on weighted or symmetric tables, zeros carry a marker to the production of the inputs' weighted sum, or wrap it onto the inputs' own productions | linear in characters | proved | linear in commands | linear in bits |
| bit~ | linear lookup | a weighted sum of the inputs, few sums or the row number, moves the tested bit of one read window 3 cells a unit onto its output; blocks of two to sixteen rows beside a zero cell race it, the first inputs running to marks, the next stepping and the last folding the block onto one cell or, a block in row order, shifting the pointer onto its upper half, a block of eight or sixteen then printing in place; a table few states answer is walked by one loop | linear in characters | proved | linear in commands | linear in bits |
| Bleh | tree | nested lazy selectors over the reduced diagram race literals of six or seven answers a character, halved by a rule an input or by one loop that reads an input a pass, and, where few states answer, one transition an input. Each validates every input in order | linear in characters | proved | poly n in steps | linear in bits |
| Blindfolded Arithmetic | linear lookup | the table read at its inputs' weights is one integer built from the top by multiplying by a register and adding signed ones, and each weighted bit of the row divides it by 1 + bit squared up to its weight, or by 2 to the used bits read by Horner, so its low bit is the answer; or the program reruns once an input and once more, each run rebuilding the number and reading one bit of the row into the power of two it divides by, the run after the last bit halting on a zero divisor; a table few states answer reruns the program once an input, one remainder a step | linear in characters | proved | T log T in commands | linear in bits |
| Boolfuck | linear lookup | one tape cell a row, or a sum where inputs share weights; the first (n-3)//2 essential inputs branch on a half of the table and the rest walk to the answer over zeros past the entries, a byte read whole each; one loop walks a small state machine over the inputs if shorter; or, from five inputs where shorter, one loop reads the inputs into a binary counter on flags the writer set, stopping after exactly n, and a second sets the next table cell as its run flag, shifts the counter a cell and counts it down until the borrow clears the flag, so the cell beside it holds the row's entry, about n*2^n commands a row | linear in characters | proved | T log T in commands | T log T in bits |
| brainfuck | linear lookup | a row a cell, each input moving the head by its place, or a cell a pair of rows, counts of the inputs moving the head in strides that clear the cells they end on, the first ones read by one loop of a pass per two inputs; a table few values of a weighted sum settle is indexed by it, and one that few states answer is a loop over the inputs; from nine to sixteen inputs (both bytes of the row index at most 255) the rows may be written as words of a cell each (a zero, or a run of ones, its zero and the bit after) and scanned right to left, the two-byte row index carried a cell at a time and counted down a row, a bounded number of steps a cell, linear in T; constants may be added by a loop that runs until its helper wraps past 0 | linear in characters | proved | linear in commands | linear in bits |
| BrainIf | tree | one input cell and a decision tree whose equal subtrees stand once a level, a small state machine walked a block of lines a state, or two kept values and a tree over most inputs into a dictionary of four-row words, where a jump the next group repeats is left out; a word reads only for the first values that reach it, words sharing a 49-pair may stand above its code for a 49 to fall through, and a pair may fall into the ending it names | linear in characters | proved | poly n in commands | poly n in bits |
| Bruijndejx | finite lookup | a tree of ? reads through a two-way read combinator Q and an ignoring read I; past a few inputs a selector is applied to every answer's leaf in row order, by names for runs of four to six, and each read drops the half of the leaves the input rules out; interchangeable inputs drop answers by weight; a table few states answer declares each state once; from three inputs, raced, each block of four answers of the last two inputs is one argument of the same selector, with no dots, a constant block a bare primitive and the most used ones bound to digits; from two inputs, raced last, each two answers of the last input are one argument the same way, read after the last input, the two varying ones a binder and a name that pick by it, an ignored input before the last projected out, and STEP and K leave their leftmost 0s to the page | linear in characters | proved | linear in commands | T log T in bits |
| Caballo | tree | the inputs are the initial stack; selectors `dp` (keeps a 1 and pops it) and `(p+dp-)` (keeps a 0 and pops it) build a tree whose leaves are the empty stack or a 1, and a last `i` prints [1] or [2] (or the leaves write 1 or 2, a last-level 01 node one `i`, where that tree is shorter); where shorter, a lookup folds the inputs into a segment and a row r by Horner's rule, pushes that segment of the table as runs of ones and passes r rows in a loop (where the used inputs are the last ones, one counted loop runs the Horner step), or sums the inputs at weights of either sign and walks the runs of the answers by that sum, `(i+-)` beside n pops making the weight an answer, then `i`; a table few states answer is walked instead, one loop round an input mapping the state on top | linear in characters | proved | linear in commands | linear in bits |
| cheeseburger | linear lookup | a pointer walks the table's cells and writes one copy a cell; each input, a character 48 or 49 that is itself the address of a cell just set to S or S + w, moves the index S by its weight w; a cell holds a pointer to a window of a de Bruijn string of 4 or 8 answers, or of the blocks in use greedily overlapped, 4 to 32 answers a window, a string no longer than the table; the first inputs name a chunk of the table in an array of pointers, so the weights add up to O(sqrt(T)) and equal chunks are stored once; or weights of either sign index the answers by their sum | linear in characters | proved | linear in steps | T log T in bits |
| Chicken | finite lookup | the essential input bits fold into a row number from a pushed base, one by one or in a loop, and a load reads that row's chicken count back out of the program's own lines, or from ten inputs a loop pops the rows, packed in pairs of lines, until it reaches the row; a table few states answer is a loop moving a state through lines it jumps over | linear in characters | proved | linear in commands | linear in bits |
| Circlefuck | linear lookup | the tape is the program, so the table is its tail past the `@` that stops the run, entry 0 abutting the index digits; `}` deletes the cell under the pointer and slides the digits down into it, or in the simplest program it stands in front and a set input deletes its weight of it; from six inputs a character holds six rows, halved out one a unit of the low digit, while the high digits delete whole blocks; past eight inputs that all matter the high ones count passes of the eight-input walk instead, one stream over the whole table | linear in characters | proved | linear in commands | linear in bits |
| Circuit Diagram | tree | a tree of gates sharing repeated subtables; where smaller, a lookup whose steps take four entries for one, a quarter left per two inputs, or few weighted sums added up in binary whose total is read or looked up, or a walk of at most 12 states, a wire holding each one's answer | linear in cells | proved | poly n in commands | linear in bits |
| Clockwise | linear lookup | from n=10 also raced: quads, a countdown entry for four answers, the last two inputs read by a one-row router a lane that leaves 2x+y or 4+2(x+y) by the band's offset, eight lanes a half each holding a function of them at each offset; the ring is the table: one `!` per entry in a countdown row, and the index in the accumulator picks which one it is zero on, turning the pointer along that entry's own column; seven `.` an input build the index by Horner's rule, doubled between inputs by a two-row gadget that spends the accumulator as distance and buys back two per unit, one gadget an input or a ring of one entered an input a round | linear in cells | proved | linear in steps | poly n in bits |
| COD | tree | a pre-order read tree on one eastward wire whose subtables of one height may stand once at its end; each cod carries its target's code and one-sided U-traps sieve it; with every subtable shared a block takes the least code no tap in its label's stretch holds | linear in cells | proved | linear in commands | poly n in bits |
| Collatz Multiverse | finite lookup | an array subscript may name `lineNumber`, so a cell is addressed by the number of the line that writes it; each input keeps its register, 0 or 1, so w = w * k + v always multiplies and the last register is a captured line number plus the inputs' weighted sum, which indexes the answers by row, or by sum where inputs interchange; from five essential inputs a cell of plain bits is spelled by quotients, N = a q + b with a and b any constants, and halved to its row through fresh array cells, t // 2 being what is left of t and t - 1 once the odd one is cleared; up to eight essential inputs the table is one such cell, its constants the numbers of lines after the setup; a loop reads an input and steps a small machine's state, and leaves by a cell that its counter reaches | linear in characters | proved | linear in lines | linear in bits |
| Combientièm | parameterized tree | each input is a or b; interpreting a node's name rebinds a and b to its children's names, so the next input runs the child it selects, and a leaf binds a to its bit, printed at exit, and b to 0; a stored table holds one symbol a block of two or four answers, whose one Comp entry binds the last inputs and then ticks a counter the first inputs set; when the count runs out, R's Interp entry keeps Interp mode on, so the rest of the table does nothing, and each last input runs a leaf, which binds a to its bit, under the pointer, and b to 0; the machine's states write their answer's leaf in a held entry, fired after the inputs, whose leaf empties held's and b's entries and writes the answer in a's; then a tail empties every entry an N or M names but a's Comp entry (NxD, MxD, or Ry each once R's Interp entry is N), and the digits' entries, written last, rewrite a's entry to the bit a's firing runs, so every table ends on a's entry alone, its bit, under the pointer; a constant table runs its inputs as no-ops and writes Ma and the bit; every N and L has a character after it, so no run removes from an empty continuation | linear in characters | proved | linear in steps | linear in bits |
| Container | finite lookup | a threshold sum races packed word differences: a one-tick prefix selects the word, which loses its leading set bit a tick until it is under a power of two from the other inputs, and the ticks' parity is the answer, or a period decode of four- or eight-row words: the word is a stop time, the row sets an odd wrap period, and the parity of the first wrap past the stop time is the answer. A table few states answer holds the state in one container, moved an input at a time | linear in characters | proved | linear in commands | linear in bits |
| CreativeScript v2 | linear lookup | the table read at its essential inputs is one integer literal, and each essential input, most significant first, squares a divisor and multiplies it by 1 + x, so the divisor is 2^row and the quotient's low bit is the answer. Where a weighted count of the set inputs decides the answer, an input of weight w multiplies by 1 + (2^w - 1)x instead, under the answers by count. | linear in characters | proved | linear in commands | linear in bits |
| Cyclic tag | parameterized lookup | the high essential inputs pick a block of the table and the low ones shift its read phase; the blocks are read modulo their length with no pads, so a 1 every B phases meets only the payload bit at (c - Y - Z) mod B, a payload ending one 0 after its last 1 and an all-zero block empty; for short tables weighted zero padding advances the cyclic rule pointer to the indexed answer; the next empty rule deletes it, and weights of either sign that take fewer sums than rows do the same | linear in characters | proved | linear in steps | linear in bits |
| Decleq | tree | shared decision trees race words of sixteen rows held as plain numbers and counted down in chunks of 2**r, the word found by unrolled pointer decrements or by one loop that counts the pointer down 2**j for each set word input j, so that steps grow with the T/16 words; a signed sum of the inputs, or the state of a small machine, is counted down in one cell | linear in characters | proved | linear in commands | linear in bits |
| EGL | finite lookup | cells in blocks of three rows, a cell a weighted sum of the inputs, or of four rows, two cells one above the other for four table rows; each input that is 1 walks right or down by its weight, and the last two may add to the cells instead, which nested guards count down; or two-row cells in adjacent rows, up to six inputs' guards mirroring the row so that a read of 49 ends on the mirror, the rest walking right; a small state machine is one loop over the inputs if shorter | linear in cells | proved | linear in commands | linear in bits |
| Emblema | parameterized lookup | an input is one command read while both registers are equal, on a line that names the next line mid-line and ends there: ! (0) swaps the equal registers and jumps, + (1) then !+ leaves both one higher, and the other register current either way; the first one to three essential inputs weigh 4, 2, 1, then +!+ keeps the index above 0 and {+!+!} doubles both registers before each further one, so the index is 2^(m-g) + row in both; an ignored input leaves the register it was read on one ahead, set back by zeroing it and copying the other; a register is zeroed and counts up to the index, one a row, from the offset; each row that answers 1 jumps to that halt line when the registers are equal; an index no jump catches falls to the halt line of 0; a halt line leaves both registers at its bit, swapping once more where it would end with b current, so a is current on every table; the last one to three inputs may wait until after the count, whose jumps then name cells of 2, 4 or 8 answers, each a place in a de Bruijn sequence that a cell line, directly or through a chain of rises, leaves in one register, and a shared line copies to the other, reads the held inputs weighing 4, 2, 1 and counts along; where shorter, a shared route keeps a code for the subtable in both registers, reads an input onto it and counts one register up through the points code and code + 1, jumping on equality to the child's line, or falls through to the child at the largest point; a table symmetric in its essential inputs skips the doubling, so both registers hold the count; every route reads each input on its own frame, so every row halts with the same register current; the line ending at a halt label nothing else names zeroes or sets both registers and names itself, which halts | linear in characters | proved | linear in steps | poly n in bits |
| Eval | linear lookup | each input drops its weight of the answers from one end, the row's place values or the weights of a sum that decides the table, and leaves one, or keeps every second entry of two rows by a string that calls itself, and the last input picks a row; a table few states answer is walked by a string run once an input | linear in characters | proved | linear in commands | linear in bits |
| FALSE | linear lookup | the row's index picks one of the T answers pushed first; a table few states answer is walked by one loop, which picks each move from the stack by the bit read and, at the end of input, the answer by its -1; a table of a weighted sum pushes one answer a sum; or 8 rows are one character literal, which the inputs above them pick through conditionals and, the next four to six, side by side on the stack, summed on their raw bytes, and three factors c - 47 divide it to one bit | linear in characters | proved | linear in commands | linear in bits |
| Fish | finite lookup | the inputs' weighted sum, a count where they interchange, is an index and g fetches its table bit; eight entries pack a cell: past three kept inputs the others' raw bytes less one literal are the cell's integer column and the last three build the divisor 2^b, each 1 or 2 squared in turn, else the row splits at 8 only while float coordinates remain exact; a table few states answer walks their cells, a state being 48 under its cells' column | linear in cells | proved | poly n in commands | poly n in bits |
| Flipscript | tree | shorter of the shared decision diagram, a word of 8 to 48 answers a line read as T(Y) by the higher inputs, and a projected lookup with 48-bit words; a Gray-order scan answers above 57 retained inputs; inputs that interchange share a weight w and multiply D by 2^w, which divides the answers by sum, up to 53 of them; a loop reads an input and looks up a small machine's next state; raced against these, one loop reads the word array's or packed lookup's inputs, every input or those the table reads, the D inputs first, its D line ended by a decay; raced last, one loop divides the row by a fixed M, the word T(R%M) and D 2 to the quotient, and to n=10 one loop makes D=2^I, naming the word by D%N and the bit by D%(2^p-1), gcd(p,q)=1, exact as binary64 powers of two up to 2^1023 | linear in characters | proved | linear in commands | poly n in bits |
| Forbin | finite lookup | nested loops that run once or never branch on each input; the last inputs compute shared suffix-mask values, a mask of equal halves its half and a complement negated, and a loop over a list of them counts the other inputs down to the one that answers; a loop reads an input and steps a small machine's state, in a function or inline as one multiple assignment an input value | linear in characters | proved | linear in commands | linear in bits |
| FRACTRAN | parameterized tree | input exponents select a shared decision diagram, or address a word of packed answers, whose bit a fraction per chunk bit or one fixed 11-fraction halving loop reads, or put one 16-answer word straight on 3 by the high inputs counted on 7 for that loop; inputs whose weighted sum decides the table count on the prime 3 | linear in characters | proved | poly n in commands | linear in bits |
| Globe | linear lookup | a reader reads every input character with ?, whose skipped uses tell a 0 from a 1, and writes it as an A or B symbol, a count of the inputs left entering the main program after the last; one state halves the rows by the parity of the inputs, each B odd as every row is, and turns every input into the parity of those before it, whose n parities fix the row, or halves a weighted sum of the inputs and the answers together; a second state counts the rows left and goes back until one is, which prints from F | linear in characters | proved | poly n in steps | T log T in bits |
| Hot | tree | AA0 branches on one framed input. Equal halves use A0A0, and a sum of weighted inputs can index a [list of outputs](hot-lookup.md#sums). A [stored lookup](hot-lookup.md) iterates one read-and-drop level per input over entries of two rows each, or of three rows each as three readers turn, the eight atoms A among them, as A runs only after the end marker is read; a table [few states answer](hot-lookup.md#states) repeats one row of reads over its states | linear in characters | proved | linear in rewrites | linear in bits |
| IEBEL | tree | every input is read first, then a diagram of shared subtables jumps on the held bits, in any of four orders, or on the first of them to a bank of register loads, eight rows in a load's value and four in its jump, or eight in all where the inputs are few, each word after a bank's first loaded as its difference from it; a small state machine is walked a block of lines a state | linear in characters | proved | poly n in commands | poly n in bits |
| im a queue | parameterized lookup | the table is the program, one cell of conditional enqueues per word of the table; the first half of the inputs put their row in zeros before a marker 1, which is in front in that row's cell alone and so enqueues its word whole; zeros in the cell cancel the row's shift; the other inputs' zeros, enqueued before the word, pick its entry; where a sum of the inputs with positive weights decides the table, one word holds an entry a sum; a table few states answer is a walk whose program loops: each pass a marker 11 finds the next input's cell and the state's marker its row, whose word puts it on the next state's, the zeros and removals of a pass keeping both in step | linear in characters | proved | linear in commands | linear in bits |
| Inject | finite lookup | one table block halved by `O(n)` conditional substitutions; from seven inputs a symbol holds up to eight rows, expanded first; a table few states answer moves a state letter an input at a time | linear in characters | proved | linear in commands | linear in bits |
| INTERCAL | linear lookup | sixteen-row words, two mingled, of which a mask that five inputs build, two a select, takes one bit, and one mask for each five more takes one of 32 such bits, where a constant subtree is its answer and two literals mingled within 16 bits are one literal; raced against the same words with up to n repeated subtrees, greedy by the characters saved, each defined once in a variable; both raced against the masks taken five inputs from the first, the last read in the output statement; a table symmetric in the inputs it reads takes its answer off how many are set, and one that few states answer looks each move up in an array | linear in characters | proved | poly n in commands | poly n in bits |
| Jumpless Language | linear lookup | cell 49 holds an input's weight and cell 48 a 0, both relative, so the digit read names what to add to the index in cell 1, and the indexed cell, a 1 where the answer is one, is added to 48 and printed. A table line can answer a block of 32 entries: a loop that copies itself writes a string holding each block of 16, bit by bit as the xor of two before, and Copy 1 |*1 1 runs line I, a Move that holds the windows of both halves, one as whole hops above the other. A second loop hops down to the string and counts, the fifth last input picks the pointer or the count, and Output ||*5 adds the last four inputs. Inputs may weigh by a signed sum that decides the table; a table few states answer walks them, the pointer being the state and Copy repeating an input's lines | linear in characters | proved | poly n in steps | linear in bits |
| Kiss | tree | S selects between halves, and SS(SKK) reads an ignored bit. A [stored lookup](kiss-lookup.md) absorbs the entries into two closures a level and reads between them. Where few states answer, one reading term, its state a selector, is repeated by a numeral | linear in characters | proved | linear in rewrites | linear in bits |
| LaserFuck | finite lookup | the pruned tree races a lookup by a weighted sum of the inputs, few sums or the row number; from eight inputs a chunk of answers written as run lengths, which the index counts off, races both. Last, where a table of m sums has m^2 at most 4T, a lookup reads every input into one cell, rings it into an accumulator with its weight, takes the characters' 48s off by one multiply ring, and walks the accumulator along a table of answers spaced by preset -1s, O(m^2) steps | linear in cells | proved | linear in steps | linear in bits |
| Line | linear lookup | each input moves the pointer by its weight, a place value or one of either sign whose sum decides the table; one strand writes the table, a cell a row, two rows or a sum, and a scan finds the marked cell; or the strand writes the table's zero runs and a walk takes one count of the row past them, raced only under a fixed step cap; a decision tree races it by area; a small state machine is drawn once and looped over the inputs, held on the tape, where that is smaller | linear in pixels | proved | linear in commands | T log T in bits |
| Lorry | linear lookup | each input is depot k at 0 or 1; every test runs from depot 0, whose fuel is infinite, leaving exactly the bit in the tank; each input adds its unary weight to the row index in depot 1 and a nested chain withdraws each run of unchanged rows in one visit and adjusts the answer in depot 2 by each step of the table; the drained index then moves the answer to depot 1; from eight inputs a chunk of rows may be stored as digits of two rows, a depot each, which trips from end to end turn into the next chunk's while the units at the end they start from last, the second low input's test opens the stock loop so a 1 moves every digit read by one level, and the answer is whether the level read reaches 2; a table few states answer is walked by one loop, whose pass looks the next state up and moves the inputs left down a depot in one round trip | linear in characters | proved | linear in steps | poly n in bits |
| Malbolge | exception | positional two-answer cells through sixteen inputs; at seventeen, each 15-bit prefix has a three-answer word and one shared spill slot; finite source space excludes some eighteen-input tables ([construction](#malbolge-bound)) | linear in characters | proved | poly n in commands | poly n in bits |
| Markont | parameterized lookup | two routes, the shorter kept. Changes: a bid on O at each row where the answer changes, at its digits and a 0, then a sale of as many at the inputs' digits and a 1, which takes every bid above the row; the answers alternate between changes, and one block pops the bids left by twos down to bids at 1 and 0, so O ends at their parity; the sale's copies that took nothing rest as asks, one a bid left, and asks above every row's price, two and one for a first answer of 1, make them as many, so each pass buys two at market as it sells two: the book ends empty at 0, or on the bid at 0 and one ask at the top at 1; the first block, when(O<2), then runs again, and its head (buy at the top, sell at 1, sell at 0, buy at market) empties either book at O's answer and is a no-op at 0 on the start's empty book. Pair runs: rows 2k and 2k+1, split by the last input, share a count C_k, bid in steps of 1 to 3 at k's digits and a 0 where it moves; a sale at the run's digits and a 2 takes the steps above the run, and the last input's sale at 0 takes one bid more (C_k left) or rests above every bid (C_k + 1); the loop sells four a pass at 0 over two bids at 1 and two at 0, so O ends at 1 iff the count is 2 or 3 mod 4, and asks at the top make the asks as many as the bids on every row; the head (buy four at the top, sell three at 1, sell two at 0, buy one at 1) empties each of the four books left at O's answer and is a no-op at 0 on the start's empty book. On both, A's bid halts on the market ask the first run left on A, so every row ends on one book and only O's price differs; the two blocks test O below 2 and above 1, never active together, so the arbitrary choice of active block cannot change the answer | T log T in characters | proved | linear in steps | T log T in bits |
| Minsky Swap | parameterized lookup | one-command inputs (* a 0, + a 1) with the pointer on a count and the other register 0; stages add a weighted sum of the inputs, few sums or the row number, and a cascade jumps to a leaf for each, or for every four or eight rows into a ladder that leaves the place of their answers in one shared sequence, to which the first two or three inputs, whose stages run last, add their row (a constant text of those rows jumps to its leaf instead), and the last two pick one of four such cascades; a symmetric table with every input used takes one cascade over the count; the shared decision diagram, its node in the second register, races it; RMSN (any width) is the diagram with each input a jump to line 1 or 2 | linear in characters | proved | linear in commands | poly n in bits |
| moar cheese :3 | parameterized lookup | a tree nests each input's two calls, the last enqueuing the answer; or the queue holds the answers once, written as calls that re-enqueue themselves, with names for runs of two to seven and Re-Pair names for frequent adjacent pairs, and two states alternate keeping and dropping an answer, which needs no count, while a marker queued behind the table ends each pass and either calls the next input or queues itself again and returns, so each input after the first is a bare call that starts its own pass; or a small state machine's states are named calls that redefine the inputs' own, leaving out a set every path already leaves in force, spelling a state named once where it is named, and keeping the answer in o or in the queue | linear in characters | proved | linear in commands | linear in bits |
| Monotonic Boolfuck | tree | a decision tree over the inputs, a constant span a leaf; or the first inputs shift where a tree over the last writes one word of rows, whose fixed cell is then the row's; or a signed sum of the inputs jumps over a flat tape of the outputs; or one loop walks a small state machine over the inputs | linear in characters | proved | linear in commands | linear in bits |
| Nandypants | finite lookup | set inputs step tape a along a row of answers by their weights, the row's or a sum's, cut after its last answer change, or, where the sums' answers change once or differ at one sum, along a row of ones the pointer freezes on past the change, stepped by weights of one sign or one then the other; from five inputs a competing layout stores the input bits, scans the row of ones in from its end, or (raced, from eight) steps one marker over empty cells and scans for it, to a shared suffix word and prints at a forward label; a table few states answer loops a block a state under a counter of the inputs; the row of ones and, from six inputs, the counter may be built by one loop that toggles each cell back to a marker, run once, a pass a cell, so it takes steps in proportion to the cells its build would have written | linear in characters | proved | sqrt T in commands | poly n in bits |
| oBrainfuck | linear lookup | a row a cell, laid on the tape, each input moving the head by its place, or two rows a cell in groups, the first inputs counting strides to a group and the later ones picking a cell and its row; a table few weighted sums settle keeps an answer a sum, and one few states answer is a loop over the inputs; a sum may also be read with its weight-1 inputs straight onto the cells its walk lands on, or a run of halving weights as one doubling chain, both O(n) reads and a walk of under 256 strides; constants may be added by a loop that runs until its helper wraps past 0 | linear in characters | proved | linear in commands | linear in bits |
| OwO | linear lookup | four cells hold one chunk's answers and c0 the chunk index; laps joined by / each take one off c0 and add V[j+1] - V[j-1], and once c0 is 0 a / skips one lap and lands inside the next, so index i runs laps 1..i, i+2, i+4, ... and leaves V[i] plus a constant; the last two inputs then walk to the answer; long tables hold two rows a cell mod 4, which a ladder counts down once the last input has picked the row, and first run the source once without reading, which counts half the laps into the cell the index is then taken off; a signed sum of the inputs indexes one answer a lap, or two cells walk a small state machine | linear in characters | proved | linear in steps | poly n in bits |
| Piet | finite lookup | two-row strips of packed pairs, or three one-codel lanes of them, neighbours in opposite hue parities; a signed sum of the inputs read by one comparison or one remainder; or a loop to the input's end over a wheel of three cells a state on the stack, rolled by the input and then by the turn that brings up, the third cell the answer | linear in codels | proved | linear in steps | linear in bits |
| Pilas | tree | a stored lookup pushes the table as digits on line one, two rows a digit or eight rows three, whose blocks a loop drops while line two, in lockstep, hands it one zero a block or, in the Horner form, counts down one number folded from every input but the last, a digit a value, and the last input, or the last three, add to a digit that is a position in 00110 or in 00010111000; a table few states answer reads every byte onto the stack, and a loop folds each into the state until it meets the 0 below them | linear in characters | proved | linear in commands | linear in bits |
| Qrain | finite lookup | each input walks the pointer 2 cells, and 2 a unit of its weight more on a 1, onto the answer of the weighted sum, every second cell; a prefix may write one word of digits, each two rows as 0 to 3 `+`, for the suffix to address; a table few states answer walks them in one loop; also raced, a word of four rows a cell, each cell first `+++` (the queue 100) and then a fixed path of `+` and `-` whose queue, turned by `+-` 3 times plus 4 on the second last input's 1 and 2 on the last's, has the row's answer complemented at its front, or first `++` (the queue 10), by one loop from four cells on, turned 3 times plus 2 and 7; dead cells are emptied by `[-]`, m `+`, m `-` and `[-]`, m the longest queue a cell holds past its leading 1s | linear in characters | proved | poly n in commands | poly n in bits |
| Quassaunt | tree | a table of few rows by weight is one string of answers, from which each set input drops its weight in characters; any other is strings of a hex digit for four rows or a symbol for eight, each in the variable its high inputs name, that the low inputs index the same way, or, where every input counts, by a drop code each low input doubles and adds a tail to | linear in characters | proved | linear in steps | linear in bits |
| REFRACTRAN | parameterized tree | three fractions select each child in a reduced decision DAG, whose levels test the inputs in the best of four named orders; where shorter, the high inputs select a fraction whose numerator holds a chunk of rows, two or four a prime, or the inputs count on the prime 3 at positive weights | linear in characters | proved | linear in commands | poly n in bits |
| Retrograde | parameterized tree | a reversible circuit on fixed cells, the shortest of three: a tree of conditionals over the inputs; a lookup whose first inputs pick in code a block of the table written as its algebraic normal form, which the last inputs fold onto the block's first cell; a binary count each input adds its weight to, its low bits read by a tree onto one cell. Each conditional restores the pointer, so the answer lands on a fixed cell; a reflector copies it beside that cell and runs the circuit back, each setter undone leaving its cell 1, and the program walks to the copy, clearing each 1 it passes; the circuit starts west of the origin, so the copy lands on it | linear in characters | proved | linear in commands | linear in bits |
| ROTfuck | finite lookup | every loop's cycle is 0 (mod 8), so its exit rotation is the same whatever its trip count, the byte route's one doubling loop an input, the unbias loop of 4, 12 or 16 a trip and the carrier-free strip's clearing walk (at most 127 trips, each moving the count one cell) included | linear in characters | proved | linear in commands | linear in bits |
| S*bleq | finite lookup | a digit a row, the load pointed at the row's, or 32 rows a literal, the row number read by one loop, divided by 32 for the literal and the rest counting the doublings that bring the row's bit to the sign; or the table as one fraction whose binary digits the row's count of doublings brings to the sign, the simplest fraction by continued fractions in the table's interval, its halves or its quarters; where shorter, inputs summed at weights of either sign through a cell a weight and tested against each change of its outputs, each class of interchangeable inputs counted in its own cell and tested class by class, or a state machine looped over the inputs | linear in characters | proved | linear in instructions | linear in bits |
| SendStuff | tree | distinct subtables share named nodes, with an anonymous single-use root; an Input node sends a 1 through `Subtract 49` and a 0 through `Divide 48`, `Subtract 1`; equal halves read their bits unbranched; from seven inputs one number may carry all of them, each digit turned into a factor of a power, and the table is one constant divided by it; a range of its remainders, or of a weighted count of its ones, is tested by one division | linear in characters | proved | poly n in steps | T log T in bits |
| Shakespeare | linear lookup | a character recalls the table from his stack, one entry a row; a longer table is words of four rows or six, halved once a row down to the row's bit; a table few states answer is walked by a scene repeated for every input, or for every pair of two numbers' bits in step | linear in characters | proved | linear in commands | linear in bits |
| SLOW ACV MAMMALIAN | linear lookup | array 0's sum names the slot: `DIGEST EXCRETE` doubles it and `ACCEPT` at 48 adds the bit, for eight inputs; one past those moves the pointer to another array on a 0, so that a pool's sum, over 256 slots for each 256 rows in all, is added on a 1 alone; from its slot every later one runs, and the DIGESTs toggle the printed sum. A signed sum indexes modulo 255, and a small state machine is walked a pass an input. From ten to twelve inputs the high inputs instead pick how many SEEDs a jump passes; array 3 records that count and a second jump evens it out; a third jump enters a chain whose links each add one shared pool's sum to array 0, so a row's slot is its low byte plus twice that sum a high unit, and the slots run as before | linear in characters | proved | linear in commands | linear in bits |
| Smallfuck | tree | a pointer walk, whose input loops carry the later inputs right so the pointer stops past the row's index, the inputs weighing as the row's bits or as a sum a few values of which decide the table; the last inputs may branch instead, each arm walking past its own answers and off the tape; and one loop walking a small state machine over the inputs | linear in characters | proved | sqrt T in commands | linear in bits |
| Smu | tree | a node stores its halves under the input bit's own names and pushes the one the bit names as the next run's program, above seven skip runs except at the final byte, where the leaf takes the last bit; a node with equal halves is a pad; macros carry the repeated text, and a subtree two parents reach is one more when that is shorter; from ten inputs a tree without sharing, a macro every four rows, races it; a small state machine is walked, a state a program, looping to one read at the input's end | linear in characters | proved | poly n in commands | linear in bits |
| Sonata | finite lookup | one rule a row answering 1 and one for the rest; from three inputs one rule moves each essential input bit behind a doubled row index, whose count of 1s is the row, and each 1 strips one entry of the table read at them; an entry may be a symbol for two rows, the last input picking one, or for up to eight, renamed step by step to the first one, whose rule writes a string holding every symbol's rows, each step adding a unit; a table few states answer is rules that eat a bit each | linear in characters | proved | linear in steps | linear in bits |
| StackFlow | parameterized tree | a node pushes its 0 child on stack 1 and its 1 child on stack 2 and pops its input's stack, whose `0` pops 1 and `1` pops 2, so the child the input selects runs next; the subtable halves on each read, a leaf pushes its bit onto the never-popped output stack, which prints it, and pops an added halt-only stack; ignored inputs sit under garbage or a read input that is never popped past, or on the output stack, whose initial contents are not printed; from four essential inputs the table may instead be a stack's initial contents, popped once per unit of the high inputs' index, which a Horner counter builds in unary, doubling on each read, the last block's halves then picked by the low ones; a table few states answer has a rule a state; from twelve inputs a symbol may hold six rows, three halves of two on three stacks, the count over all inputs but the first popping the table every third unit through a three-state gate whose last marker picks the half, which the first input reads | linear in characters | proved | linear in steps | linear in bits |
| Stisp | parameterized tree | an equation per row that answers 1 matches the input list once; where shorter, one shared indexer selects by frames of input lists in nested lists of four-answer atoms, 2**7 a level, or, from n=10, the same levels select a chunk of 2**9 answers held as one-character five-answer atoms (0-9A-V) that one fixed loop of five equations flattens through up to 32 mask equations before the indexer takes the last nine inputs' entry, or, up to about nine inputs, the same indexer selects by the first n-1 inputs among two-answer atoms that name a one-bit function of the last input (1 identity, 0 negation, () and O or Z constants) and three fixed equations decode it, or a state machine rewrites a state atom, one equation a move (a fixed list of catch-alls: a self-loop or a fixed target per input bit) and one frame an input, its answer listed per state with a default or spelt by naming the states 0 and 1 | linear in characters | proved | poly n in rewrites | linear in bits |
| Subleq | finite lookup | a digit a row, the load pointed at it, or 32 rows a literal, the row number read by one loop, divided by 32 for the literal and the rest counting the doublings that bring the row's bit to the sign, or the table one fraction p/q of odd q in unbounded cells, the row's bit the last of 2^n - 47 plus the row doublings mod q from a start that folds the first 2^n - 48 in; where shorter, inputs summed at weights of either sign through a cell a weight and tested against each change of its outputs, or a state machine looped over the inputs | linear in characters | proved | linear in steps | linear in bits |
| Suffolk | linear lookup | a sweep counts down from the row, from its place in a quarter of the rows, or from a signed sum the table is a function of; a small state machine is walked a pass an input; a flag from the last byte suppresses incomplete records | linear in characters | proved | linear in commands | poly n in bits |
| Taglate | linear lookup | one loop halves the packed leaves by an input a lap, or, past three inputs, the others' digits are one count of leaves that a loop drops, each drop a lap of the leaves; the last inputs, a constant each, shift the remaining leaf to its answer bit; a table of at most 39 subtables a level races a loop that drops the state's count of cells from the level's own | linear in characters | proved | T**2 in commands | linear in bits |
| Thue | linear lookup | the table is the starting state, a symbol for up to eight rows, and the bit read rewrites every adjacent pair to one of its two members, so the state halves per essential input and the first letter left is the answer; an ignored input's digit is deleted; several rewrites may be possible at once but none overlap and one line at most waits to be read, so the language's random choice cannot change the answer; a table few states answer is walked instead, two rules a state; a table that depends only on how many inputs are 1 reads them into any of n markers and counts one digit by context-free rules, its classes or a stock of tokens, and prints once the end markers meet, after the last read, the same answer and number of rewrites in every order | linear in characters | proved | linear in rewrites | linear in bits |
| Trill Gag | parameterized lookup | the inputs are queue items 0 or 2; a 2 copies its weight from a band holding one copy for each count k of earlier 1s, 18 C(i, k + 1) at input i, and up to six more items of 2 copy c_K, zeros and a single 1 for the count K; the weights then move the pointer over odd zeros to the row's entry at B + 36 (colex rank + cum_K) + o_K, o_K = 0, 2, 18 or 20 by K mod 4 and cum_K the rows with fewer 1s in that lane, so no two rows share an entry; a table the count of 1s answers alone has no weights, one zero between inputs in place of a band, and one entry a count; the place of the 1 is 1 + (o_K - 2 K mod 12), which brings the entry, 6 or 7, at 2 or 4 mod 18 and read alone, to 6 mod 18, where it repeats as 0 0 0 0 0 0 6 or 1 0 0 0 0 0 6 at each lap boundary on even values fixed mod 18 (6 at 16, 0 at 0, 6, 8, 10, 12, 14), never reading an entry or an odd value | linear in characters | proved | linear in commands | linear in bits |
| Trml | tree | a rule a row that answers 1 and a default; where shorter, the bits follow a prefix tree of nodes over one bit, or over two or three above as many levels of one, whose root keeps one child or half per bit, a repeated subtree a one-character name expanded at the root, or a state machine walks them by one rule a move; a first rule may reorder the bits once, into one of a fixed list of orders | linear in characters | proved | poly n in steps | linear in bits |
| Tubes | linear lookup | a junction of the code holds two entries, or row 0 writes a cell per table entry. The double splitter exit starts the memory walk for a 1, with w - 1 double cells completing its weight w. Both arms set the cell to 1 before merging. An ignored input is a bare read; a table few states answer is walked, the pointer's lane being the state and the memory pointer the count; at n=8 a transposed block of junctions heading right, which pass a 0 and turn on a 3, is 22 by 24 cells whatever the table | linear in cells | proved | linear in commands | T log T in bits |
| Turing Code | parameterized lookup | every input is a 0 or 1 cell on the tape after a marker; W erases the marker and R reads the input after it, writing the marker over it, and K or D sweeps the table with its bit, decoding each cell's block or keeping the rows at even or odd live places, so one row is left for C to print; or the table comes first, B walking right to the next input and erasing it, a 2 ending the inputs, and K or D sweeping the table leftward to the blank before it | linear in characters | proved | linear in steps | linear in bits |
| Unary | tree, cap | decision tree on reads less 48; constants loop on the final digit; a table of one input adds 2 to it until zero, which only an even code reaches | 2**T in characters | lower bound | poly n in commands | poly n in bits |
| Underload | parameterized tree | equal-width input programs leave one selector apiece; a drop list's selectors are repeated their weight over into r drops over the essential inputs, an entry holding one answer or the code of four; a marked list runs a command for two rows over empty strings, the inputs placing the marker one command meets; inputs the table cannot tell apart share a weight, and the answers are listed by sum; a table few states answer walks them from the last input, a state being its number of drops and one step's string repeated an input | linear in characters | proved | linear in commands | linear in bits |
| Unlambda | finite lookup | the reads drop all outputs but one: each repeats k its weight over by a numeral, or the index doubles at each read, one level repeated by a numeral or a step per input, and meets one element of one to five characters per four rows; or a table few states answer repeats one step, a state picking its own entry | linear in characters | proved | linear in steps | linear in bits |
| Unsquare | linear lookup | the first essential read is doubled, the table is pushed one cell per two rows, reversed, and the remaining reads pop their bit's weight in cells off the top of it, a heavy weight by one counter, and a leading run of halving weights summed into one counter, written out or by one loop that runs the same doubling step once a read, at most n passes, and each run after an ignored read the same way | linear in characters | proved | linear in commands | linear in bits |
| Vertical bar | parameterized lookup | the outputs of a signed sum, written complemented, one cell each, below the inputs' start, or the page of the table that the next inputs pick among pairs of rows, written a cell a row, the other detours packed into bands the grid's width, or at seven to nine inputs pages of 32 rows one grid row each, whose two kinds of row each have a stem, picked by an input, that steps on the other kind's cells; each input of weight w, of either sign, writes its bit and, on a 1, detours through the second row to move the pointer w cells down, and the last ? reads the complement in a corner every program shares, whose two loops write the answer and stand still; a table few states answer is walked by a grid with two or three rows a state, the inputs and an end mark loaded on the tape; every route then leaves only the answer's cell set, so each answer's dump is one text at every table and n: before the last read a fixed sweep clears the table's cells on both sides of the one read, three characters a cell, and the walk clears each mark and input it leaves | linear in cells | proved | linear in commands | linear in bits |
| Very logical esolang | tree | a repeated subtree is bound once at its immediate dominator; the basis has no K, so the ? that drops a branch drops its copy. A [stored lookup](very-logical-esolang-lookup.md) selects from its entries, one every two rows, with one continuation-passing selector that reads between the halves a level; a lookup's E and every V walk all rows. A walk keeps the state as a selector that puts its next state ahead of the entries it passed over; the answer prints and one read at the end of input erases what is left | linear in characters | proved | linear in rewrites | linear in bits |
| Vines | parameterized lookup | two writer vines a cell rewrite a bank of 16 cells on every row, 16 entries of the table a row; eight phase readers, one a row of a cycle of nine, each read the bank cell the inputs' low hex digit names and write it to the last cell if a cell of a one-hot holds F, which only the reader of the row's phase bits nudged its pointer into and only in the cycle and band of its other bits, set by comparator vines and NOR merges; one memory of 98 cells serves every table, so the halt's plane dump is the same but for the answer | linear in cells | proved | linear in steps | poly n in bits |
| Whitespace | linear lookup | inputs build 2**index, or 2 to a weighted sum of the inputs; dividing one packed literal exposes its answer bit; a table few states answer keeps their moves in the heap, a state being an address | linear in characters | proved | poly n in commands | linear in bits |
| Would you rather read IRC logs while dying in a trench or die in a trench while reading IRC logs? | linear lookup | each input that reads 1 resumes layer 1 for its weight in `^`, so layer 1 stops on the entry for `!` to push; the table is one line layer 0 runs as junk pushes; a table few states answer walks them, layer 0's row being the state and layer 1 counting the inputs; or one cell on row 0 answers both rows of the last input (0, 1, the input or its negation, decoded by a fixed thirteen-cell suffix), the other inputs indexing the cells by weight; layer 0 runs the cells first as pushes and pops, then the reads right to left on row 1 | linear in cells | proved | linear in commands | linear in bits |

<!-- PROOF-STATUS:END -->

## Exceptions and walls

- Befunge starts with an empty stack and a fixed 80×25 grid of ASCII cells.
  Padding shorter source to the playfield gives at most `128**2000 = 2**14000`
  initial grids. With stdin restricted to the input bits and randomness
  fixed, each grid computes at most one truth table at a given arity.
  Fourteen inputs have `2**16384` tables, so some have no program.
  Unbounded stack integers and self-modification add no initial states.
  Thirteen is therefore the exact maximum total arity. The shipped
  lookup of seven answers a cell meets the byte-source arity bound given in
  the [generator ledger](#generator-ledger). For row `r`, it reads cell `r//7`
  and divides by a divisor before taking modulo two. The divisor, one of 1, 2,
  4, 8, 16, 64 and 128, is a cell too, read at `r%7`. Enlarging the torus
  or supplying the table as extra input changes the generator contract.

- Malbolge has 59,049 source cells and exactly eight valid decoded
  instructions at each occupied cell. Including shorter programs gives fewer
  than `sum(8**k for k in range(59050)) < 2**177148` distinct programs, while
  the 18-input domain has `2**(2**18) = 2**262144` truth tables. One program
  computes at most one table, so some 18-input tables have no Malbolge program;
  no generator can be total under this interpreter's language semantics. The shipped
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
  spending a label per input. Labels stop at 35 (`0..9A..Z`);
  `_six_five_walk` uses none: an input steps `7V1` once a unit of its
  weight, so the steps sum to under `T` and the program is linear at any
  arity.

<!-- PROOF-TOTALS:START -->

Accordingly, this ledger records 97 theoretical totality arguments and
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
  DAG competes with a state walk and, from six inputs, a word bank. The
  [research tests](../../src/esolangs/languages/brainif/tests/test_brainif_research.py)
  pin the three-input source characters and executed lines. They exhaust every
  row through three inputs and check constants, parity and seeded tables
  through six inputs. Full-store boundary checks confirm erasure before
  ordinary input-cell reuse. Every default run consumes `n` inputs. The
  [generator ledger](#generator-ledger) gives the command bound.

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

Their ledger bounds match these up to a constant factor, except cyclic tag's,
which is linear: a table of about `T/3` weighted sums passes one production an
answer. Its blocks take `T**(2/3)`, and a split near `n/2` reaches `sqrt T` at
linear size ([limitations](../limitations.md)). Clockwise and Tubes
move one cell a command from one start, a ball of `2K(K+1)+1` cells of at
most `2**21` symbols: `K >= sqrt(T/42) - 1`. Back's beam wraps and `+` moves
two cells, halving that. These floors are `sqrt T`; their generators are
linear. The bound does not cover a far jump (matched brackets, goto, calls),
a command that reads an unbounded token, or data the source seeds without
a command (Taglate). Rewriting
has no such floor: one Sonata rule per row, `row->=answer`, answers in two
steps from `(n+5)T - 1` characters, so its linear steps buy linear source.
Sonata and /// write rules for the rows that answer 1 only, then default
to 0, and race them at every size.

## Computational class

Every language has a proof of its class: 84 are
[Turing complete](turing-completeness.md), each with a compiler that runs, and 17 are
[weaker](weaker-classes.md). For those [halting costs](halting-cost.md) from constant (Malbolge)
to exponential memory: it is EXPSPACE-complete for Decleq and Vines, EXP-complete for Circuit Diagram with functions and PSPACE-complete for
Flipscript and Smallfuck. [71 of the 84](efficiency.md) run Turing machines with a polynomial slowdown, and
[some need only one number](fewest-resources.md).

Where that contradicts the wiki or answers a question it leaves open:

- !dragon!eater!67!loves!eating!children!, 2D-Reverse, Bleh, Collatz Multiverse,
  Combientièm, EGL, IRC trench, Monotonic Boolfuck,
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
