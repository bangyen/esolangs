# Boolean-generator coverage proofs

Construction summaries use `T = 2**n` table entries; logarithms have a
fixed base unless specified. Detailed derivations and research history are
archived in Git at `9c4d0b392:docs/proofs/`. Executable proof tests remain.

- FRACTRAN: <a id="fractran-bound"></a> worst-case Boolean source is `Theta(T)`.
  The [exact character maximum](fractran-size.md) is the price of the packed
  exponent lookup from five inputs. A shared decision diagram handles cheap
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

  Constant one attains the workspace maximum at every supported arity,
  from 639,391 bits at one input to 639,401 at seventeen. The short
  constant source leaves most memory to the interpreter’s fill recurrence.
  Both input glyphs occupy six bits, and the rotation after the reads
  overwrites the accumulator. One trace per constant therefore gives
  every component’s peak width for every row.

  For nonconstants, charge seven bits per source glyph. Through fourteen
  inputs all answer cells precede the last two glyphs, so all tables share
  the same fill. Beyond fourteen, charge sixteen bits per unfilled word.
  Add one bit per instruction encryption and sixteen per possible data
  write, plus 49 bits for the registers and stop flag and `bl(n)` for the
  input cursor. [The arity checks](../../src/esolangs/languages/malbolge/tests/test_workspace_maximum.py)
  compare this ceiling with the executed constant witness at all seventeen arities.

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

- Befunge reads one grid cell per table entry with `g`.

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
- Fish: Reads one grid cell per table entry with `g`.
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
  hex digits address.
  Tabulates only essential inputs.
- Whitespace: Pushes the table as one literal and divides it by `2**index`.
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
Each cell is a growth class and its argument: `linear` (size and time O(T)
for every table; the clause names the argument in twelve words or fewer),
`T log T`, `T**2` or `2**T`.  The Evidence column says what backs it:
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
halt there (Unary stops at n = 2); formula tests check its stated bound
either way.
`tests/proofs/deep/execution.py`
and `tests/proofs/deep/workspace.py` measure halting rows on parity tables,
and on a seeded dense table too: parity has n ANF terms and can hide a
generator's T-dependent work.
The worse reading counts. The dense series runs to n=12 (a Workspace cell
other than `poly n` stops at its parity ceiling); a `poly n` cell's
increments, which cancel fixed overhead, may grow at most x1.4 an input.
A `poly n` cell also names its mechanism, read from the generator. A cell
that opens `worst` gives a formula derived from the code whose largest claim
over the witnesses is reached; `at most`, one never exceeded; `race`, one never exceeded that is
the least exact worst case among raced routes pinned at its `race=` arities. `bl(x)` is the bit length of x, `L`
the program's length and `T` is 2^n. `residuals(n)` sums the distinct
subtable caps across the internal levels. `residuals_without_constants(n)`
excludes the constant subtables. See [ordered reads](#ordered-reads-without-retained-inputs)
for the level counts. `tests/proofs/test_execution_formulas.py` and
`tests/proofs/test_workspace_formulas.py` run the bounds at small n.

- Fargo's T-dependent work was hidden by parity.
- INTERCAL's T-dependent work was hidden by parity.
- 6-5's T-dependent work was hidden by parity.
- Painfuck's [streaming size proof](painfuck-size.md) covers every input count.

<!-- PROOF-STATUS:START -->

| Generator | Proof | Qualification | Scaling | Evidence | Execution | Workspace |
| --- | --- | --- | --- | --- | --- | --- |
| !dragon!eater!67!loves!eating!children! | parameterized tree | input setters leave each W_i = [M_i, F_i, W_i+1] with M_i empty iff the input is 0 and F_i = [E]; a node tests M, then F, runs one child inside W_i+1 and leaves W_i = [W_i+1]; a last-level node leaves W_n's front empty iff the answer is 0; the tail walks to W_n and leaves the start queue holding one empty queue iff its front is non-empty; a symmetric table instead drops one end of its outputs by count per input; no program emits : or ;, moves above the start queue or dequeues an empty queue; where shorter, a shared route keeps a one-hot queue a level, the input rotating it, and the hot position builds its child's queue; from four inputs a chunk's items turn into the next's while a count at the queue's front lasts | linear: at most 25 (n=1), 11T+19n-18 (n=2..3), 198 (n=4), R (n≥5) characters. R the shorter of tree and chunk lookup (exact≤7) | proved | poly n: worst max(32n-9,X) (n=1..3), X (n≥4) steps; X shared, counted or chunk lookup | poly n: worst max(198,W) (n=1), max(328,W) (n=2), max(161n+5,W) (n=3), W (n≥4) bits; W shared, counted or chunk lookup |
| /// | parameterized lookup | one rule a minority row rewrites the inputs to its answer through four inputs; beyond, binary-to-unary substitutions form the row index; nested rules and a fixed macro expand run sweeps before decoding one answer; a symmetric table counts its set inputs and sweeps the profile instead | linear: race (n+5)T/2+n+9 (n=1..4), 5T/2+n+83 (n≥5) characters (exact≤4) (race=5..7) | proved | linear: worst T+n+5 (n=1..4), D*(2S+5K+n+21+4min(1,P))+(1-D)*(9T/2+n+21)+X (n≥5) steps: D decodes S entries in K sweeps after X rule steps | linear: worst (1-D-Q-C)*(16n+32)+8*Q*((n+5)*R+2n+11)+D*(8(L+G+max(E,S-15-P-2X,M*(S-bl(S)-P-2X+17K-48)))+56+120M)+C*(8L+40+136*M*(K-1)) bits |
| 1 + i | tree | a node pushes its two child functions and B? invokes one; essential-input projection interleaves ignored B$ reads; two-bit tails derive arithmetic, parity uses an exact sum/power, and constants drain remaining inputs; a symmetric table compares the input sum with each change of its outputs by count; where shorter, a straight line keeps the index of the current distinct subtable and steps it by comparisons each level; from seven inputs a tree over the first inputs picks a Gaussian integer whose binary digits are the rows, and one loop doubles to the digit wanted | linear: at most 9T/2 - 6 (n=2..6), 7T/2 + 4B + 6K + 44 (n≥7) characters past n = 1 (exact≤6) | proved | linear: worst 7 (n=1), E (n≥2) steps: 4n+4 in trees, L on straight lines, O(n) with words | linear: worst max(24,W) (n=2), max(64,W) (n=3), max(112,W) (n=4), max(2n²+34n-61+bl(2n-1),W) (n=5), max(2n²+34n-62+bl(2n-1),W) (n=6), W (n≥7) bits: default frame, stack and input position |
| 1-866-025-4037 | tree | ? selects a half, ? k k k discards the choice on equal halves, and a bare bit prints; or the tree is applied to shared arguments and a leaf is a short combinator that makes them read the last one or two inputs and print. Symmetric tables from five inputs use a [list indexed by set-bit count](phone-profile.md). Where shorter, the root's read is applied to one list a level of the distinct subtables, each read keeping a selector for the next list | linear: worst 4T - 3 (n=1..2), 2T + 11 (n≥3) characters; a skip is never longer | proved | linear: worst max(2n,K) (n=1..4), max(7n+5,K) (n≥5) rewrites | linear: worst max(16T-8+2bl(n),W) (n=1..2), max(8T+48+2bl(n),W) (n≥3) bits |
| 2D-Reverse | parameterized lookup | the input row leaves each input's cell (1, 0) or (0, 0) in memory 1 and pointer 1 on a zero cell; the serpentine writes stored bit (r, c) into memory 2 at c west of the east column and r up, by + on that zero cell and a swap; each read input's block turns north on a nonzero cell and south on zero, moves pointer 2 on one path only, and its x turns the two paths back west together because pointer 1 still holds the input; so pointer 2 ends on the row's cell, the swap brings it under pointer 1, and X sends nonzero and zero to exits that leave (1, 0) and (0, 0) under pointer 1; or the diagram: level d's X sends input d's 0 north and 1 south, a child's edges meet on x heading north on a nonzero cell and south on a zero one (+ on the lowest edge, C on the rest, + between joins), the spent cell is never read again, and an edge into a constant halts with the answer under pointer 1 (as is, s from untouched memory 2, or +) | linear: race 25 (n=1), 69 (n=2), 2R+(B-1)*(3A+3)+8n+2A+14+B*(3+3V)/2 (n=3..6), T+(B-1)*(A+3)+10A+8n+B*(5+3V)/2+70 (n=7..8), T+(B-1)*(A+3)+10A+8n+B*(5+3V)/2+60 (n=9..10), T+(B-1)*(A+3)+10A+8n+B*(5+3V)/2+27 (n=11..12), T+(B-1)*(A+3)+10A+8n+B*(5+3V)/2+10 (n≥13) characters (exact=1..4,7..16) (race=5,6) | proved | linear: worst 14 (n=1), 65 (n=2), 87 (n=3), 121 (n=4), max((B+2)*R+13B/2+2n+E,D) (n≥5) steps | T log T: worst 21 (n=1), W (n≥2) bits |
| 3x | finite lookup | Set inputs pop their row weights from the reversed table; past six inputs an entry packs two rows and loops pop whole blocks. Structured tables can use the shared tree. | linear: worst 24 (n=1), 40 (n=2), 2T+11n+11 (n=3..6), 5T/4+K (n≥7) characters | proved | linear: worst L+R commands: the all-ones row enters every guard | linear: worst P + bl(L) + bl(2n-1) bits. P counts operand, return and variable peaks |
| 6-5 | finite lookup | shared trees within the label budget race a walk over packed pairs whose first inputs run to a block's mark; plain or guarded walks past its labels; AND has one shared zero exit | linear: worst F (n=1..5), 7T/8+M (n=6..29), 4T+15n+11 (n=30..34), 6T+17n+2 (n=35), 7T+4n+12 (n≥36) characters | proved | linear: worst E commands. E counts the longest tree or walk path | linear: worst 2T+5n+15 plus the marks, pointer, cursor and instruction bits past n = 6 (exact≤9) |
| _@/" | finite lookup | each read moves the data pointer 0 or its own offset to the right, so the column is the row index and the last move lands on its table cell; past five inputs the last three pick one of eight cells in two rows; a steered constant half walks a lane where no read test fires | linear: worst 12 (n=1), 4T+40n-16 (n=2..5), 2T+56n-20 (n≥6) cells | proved | linear: worst 6 (n=1), T+10n-4 (n=2..5), T/2+14n-5 (n≥6) commands | poly n: at most 20 (n=1), n^2+11n+6+bl(T+10n-5)+bl(n) (n=2..4), 102 (n=5), n^2+22n+34+bl(T/2+14n-6)+bl(n) (n≥6) bits (exact≤5) |
| A Painter Ant | parameterized lookup | embedded inputs walk by weight; long lookups scan answers in source, folded over rows and columns, and short corridors clamp constant runs, including prefix blocks moved to the corridor entrance by reversed setters | linear: worst 13T/2 + 3n - 2 (n=1..4), 3T + 11n + 37 (n=5..6), 3T/2 + B (n≥7) characters; B overhead | proved | linear: worst 2S commands: two passes over the S non-whitespace characters | sqrt T: at most 25 (n=1), 43 (n=2), 83 (n=3), (3n+7)T/2+2n+13 (n=4), 300 (n=5), 203 (n=6), W (n≥7) bits (exact≤6) |
| Algebraic Programming Language | tree | bounded shared frames and arithmetic complement twins; base-26 names are unbounded | linear: worst F. F prices the fixed-length lookup from five inputs | proved | linear: worst E commands: the dearest assignment; a lookup walks one path | poly n: worst 9n + P + bl(D) + bl(2n-1) bits. P is peak frame storage, D logical lines |
| artppeice | linear lookup | the first pass routes w counter words per set input of weight w into a counter queue closed by P, beside a queue holding the essential inputs' table, a word an entry; each pass dequeues both in step, and only the closing P puts a word ahead of the entry's digit in the printed queue, whose first word is then dropped; an ignored input is a bare read | linear: worst 6T+59n+113ceil(n/4)+208 (n=1..5), 2T+2^(n-floor((n-2)/2)+1)+2^(floor((n-2)/2)+1)+13·2^floor((n-2)/2)+59n+587+4(26digits_sum(floor(n/26))+(n-26floor(n/26))digits(floor(n/26))-min(n,26)) (n=6..9), T+2^(n-floor((n-3)/2))+15·2^floor((n-3)/2)+59n+1175+4(26digits_sum(floor(n/26))+(n-26floor(n/26))digits(floor(n/26))-min(n,26)) (n=10..11), T/2+2^(n-1-floor((n-4)/2))+15·2^floor((n-4)/2)+59n+2397+4(26digits_sum(floor(n/26))+(n-26floor(n/26))digits(floor(n/26))-min(n,26)) (n≥12) characters; full positional lookup | proved | linear: at most (3n+8)floor(T/ceil(n/4))+6T+3n+8 (n=1..5), 2^(n-floor((n-2)/2))(3n+23+2^floor((n-2)/2))+3n+15 (n=6..7), 3166 (n=8), 2^(n-floor((n-2)/2))(3n+23+2^floor((n-2)/2))+3n+15 (n=9), max(2^(n-floor((n-2)/2))(3n+23+2^floor((n-2)/2))+3n+15, 2^(n-1-floor((n-3)/2))(3n+2^floor((n-3)/2)+46)+3n+24, 2^(n-2-floor((n-4)/2))(3n+2^floor((n-4)/2)+96)+3n+36) (n≥10) commands (exact≤9) | linear: worst W bits: queues, line and cursor over every row |
| B-tapemark | finite lookup | the table stays on the program grid, a cell for two rows or, from ten inputs, four; a stage per input writes the second grid's program, whose pipes move the program grid's marker to the cell; the bounds are the default swap_marker dialect's — the old dialect copies the table in strips, with each stage rebuilt for its own round-trip landing, and is verified by execution (each dialect over the generated corpus at n=1..4, plus a swap witness distinguishing the readings) rather than re-derived | linear: worst A cells. Counted staircase at one input, in-place lookup with the longest chain thereafter (exact≤16) | proved | sqrt T: worst steps: longest row over the boxes the race can ship (exact≤6) | T log T: worst W bits. Counted lookup at n=1, in-place lookup thereafter (exact≤8) |
| Back | parameterized tree | last tested bit held in cell n; equal halves pass; pair finishers compute the answer | linear: race ((25+15(n-2⌊n/2⌋))·2^⌊(n-6)/2⌋-4)((40+10(n-2⌊n/2⌋))·2^⌊(n-6)/2⌋-8) (n≥8) cells: pair comb through n=7 (exact=1) (race=2..17) | proved | linear: worst E commands: the beam's longest path | linear: worst max(n+bl(n)+7+max(bl(6n-2),n)+bl(3n+4),P) (n=1..6), max(2n+11+bl(n),P) (n=7..9), max(2n+12+bl(n),P) (n≥10) bits |
| Backstroke | parameterized tree | input i is the identity or a swap of the next two instructions, so one of two routers runs; the routers rotate and XOR the cell index of two regions of Fredkin bools and bury every block but the row's, one permutation of both regions; the last lifts both regions' cell 0 to run on the answers 0 and 1, so the first left is the XOR of the two bools; a block stores its rows as a bijection XOR an at-most-2-to-1 map, split by Euler orientations; a halving route, a shared diagram or a set-count profile ships when shorter | linear: race S characters. S is the shorter of the worst halving route and the block route (exact=1..3,6..9) (race=4,5) | proved | poly n: worst E steps: input routers, then the halt | linear: worst W bits. W prices the tape IDs and pointer |
| Befunge | exception | one-row nibbles through eight essential inputs, six-bit ASCII above; ships through thirteen inputs; the byte grid excludes some fourteen-input tables | linear: worst 80(⌈(5n+64)/78⌉+⌈T/480⌉) (n≥9) cells; six-bit packed | proved | poly n: worst max(2n+23,4n+10) (n=2..8), 5n+102 (n=9..10), 5n+108 (n=11), 5n+116 (n≥12) steps; a fixed decode per input, packed through n = 13 | poly n: worst 18+bl(max(2n+18,4n+10))+bl(2n-1) (n=2..8), 2n+bl(2n-1)+23 (n≥9) bits |
| BFStack | minterms | zero-based byte index; a guarded decrement ladder applies the differences of answers, or of codes for 2 or 4 rows, on unwind | linear: at most 261 (n=3), 356 (n=4), 9T/2 + 54n + 70 (n=5..8), 2799T/512 + 61 (n≥9) characters (exact≤4) | proved | poly n: at most 117 (n=1), 55n+8T+43 (n=2), 269 (n=3), 372 (n=4), 55n+8T+43 (n=5..8), 61n+5705 (n≥9) commands (exact≤4) | poly n: at most D+12+n+bl(n)+bl(7T+54n+46) (n=1..8), (n+247)*bl(2799T/512+61)+22+bl(n) (n≥9) bits, with D the total decoder opener width (exact≤4) |
| Bifunge | tree | folds each ASCII digit to one bit, then walks an alternating-axis tree in reverse input order; from eight inputs two interleaved combs push a chunk of the table and a shared mux picks its bit | linear: worst the chunk program's area (n≥8; table n≤7) text cells | proved | sqrt T: worst 35 (n=1), E (n≥2) steps | linear: worst 37 (n=1), 39 (n=2), 41 (n=3), 43 (n=4), I+S+18+bl(n) (n≥5) bits; I the instruction pointer, S the deepest stack |
| Bitdeque | parameterized tree | the load stores each input on the deque; each node pops its bit and jumps to the selected child; from six inputs the tree competes with unary selectors dispatching to shared suffix words | linear: worst 98 (n=1), 155 (n=2), 266 (n=3), 372 (n=4), 564 (n=5), F (n≥6) characters | proved | poly n: worst 16 (n=1), 20 (n=2), 7n + 10 (n=3..11), E (n≥12) commands | poly n: worst 7 (n=1), 9 (n=2), V (n≥3) bits |
| Bitwise Cyclic Tag | parameterized lookup | Cyclic tag's blocks, compiled one 1c a production bit and a 0 a production: the high inputs' zeros carry a marker to one block of answers, the low inputs' zeros delay its read, and one answer meets the only production that appends a 1; below three inputs, and by the count of set inputs on symmetric tables, zeros carry the program pointer to a seven-bit cell of two rows; the Cyclic tag round-per-level diagram, compiled, ships where shorter | linear: worst 13T/2+2n+3 (n=1..2), 2T+D^2+6D+4B+2n+6 (n≥3) characters: two a row, then D blocks of B rows | proved | T log**2 T: worst max(T+D*(D+1)/2+3D+3B+n+3, K) commands past n = 2: D blocks of B rows, or K diagram passes | linear: worst 12T+17+bl(13T/2+n) (n=1..2), max(8D+16B+17+bl(2T+D^2+6D+4B+n+4), W) (n≥3) bits: queue, answer, head, latch; W another route |
| bit~ | linear lookup | the first input partitions planting, then weighted jumps, the first of them runs to marks, and one selector address a three-cell pair | linear: worst 3T+19n+106-D characters past n = 3: minority planting | proved | linear: worst 19T/4+18n+124+M commands past n = 3: planting and two walks | linear: worst 3T/2+6G+50+bl(3T/2+6G+42)+bl(L)+bl(n) bits past n = 3: tape and cursors |
| Bleh | tree | nested lazy selectors over the reduced diagram race literals of four answers per byte. Both validate every input in order | linear: worst 79 (n=1), 89 (n=2), 109 (n=3), 149 (n=4), P (n≥5) characters. P counts the packed lookup | proved | poly n: at most 18 (n=1), 30 (n=2), 43 (n=3), 16n+2K (n≥4) steps (exact≤3) | linear: at most 351 (n=1), 458 (n=2), 776 (n=3), 56T+3*K*K+700n (n≥4) bits (exact≤3) |
| Blindfolded Arithmetic | linear lookup | the table read at its essential inputs is one integer built from the top by shifts and signed register additions, and each essential bit of the row divides it by 1 or by 2^2^m, squared up from 2, so its low bit is the answer; reversing selected inputs changes only their divisors and races the plain build | linear: at most 3T+6⌈T/3⌉+48n+47 (n=1..5), 6⌊25T/36⌋+48n+101 (n≥6) characters: six an instruction (exact≤4) | proved | linear: worst E commands: each assignment runs once | linear: at most 2T+6+bl(⌊T/2⌋+⌈T/3⌉+8n+5) (n=3..5), 2T+6+bl(⌊25T/36⌋+8n+14) (n≥6) bits past n = 2: b and its even copy (exact≤6) |
| Boolfuck | tree | complete bytes feed a stored lookup walked by the inputs, a flip-only tree, normalized AND/XOR gates, an affine accumulator or unary population count; zero subtrees omit dead flags | linear: worst 3T/2+23·2^B+2^(M+1)+11M-9 | proved | sqrt T: worst E commands: count build, then the lookup's walk | linear: worst (1-Q)*(bl(L-1)+(1-C)*bit_sum(n)+S*(12+bl(n))+13C+(1-S-C)*(max(12,bl(2n-3)+11)+n+bl(2n)))+W+bl(n): C drains, S counts symmetrically, W a lookup's leaf |
| brainfuck | tree | a raw input sum walks over pairs of rows or counts, or tests parity; a zero-pruned tree and a chunk updated between two counters race | linear: at most F (exact≤4) | proved | linear: at most 389 (n=1), 942 (n=2), 229577 (n=3), E (n≥4) commands (exact≤3) | linear: at most 23 (n=1), 30 (n=2), 548 (n=3), V+bl(P)+bl(n)+bl(L) (n≥4) bits (exact≤3) |
| BrainIf | tree | equal cofactors share a layered DAG; from eight inputs it competes with a selector cell and shared suffix words; width requests retain tree/spatial readers | linear: worst 885 (n=1), 983 (n=2), 1166 (n=3), 1361 (n=4), 1755 (n=5), 2548 (n=6), 3357 (n=7), F (n≥8) characters | proved | poly n: worst 55 (n=1), 58 (n=2), 62 (n=3), 4n+49 (n=4..7), E (n≥8) commands for the default layout | poly n: at most 20 (n=1), 22 (n=2..3), 23 (n=4..5), 24 (n=6..7), V (n≥8) bits (exact≤9) |
| Bruijndejx | tree | decision tree of ? reads through a two-way read combinator Q and an ignoring read I; multi-parent residuals are named once, raced arithmetically against the inline tree; dense tables instead index a [flat list of residual names](bruijndejx-size.md), each level dropping half the entries left on input 1 | linear: worst 20n+3 (n=1..2), 32n-34 (n=3..4), 132 (n=5), T+2n+106 (n=6..8), T/2+2n+240 (n=9..14), 359T/1024+2n+3260 (n≥15) characters | proved | linear: worst max(10n+3+max(0,n-2),K) commands | linear: worst P + bl(n) bits. P sums the component peaks along one path |
| Caballo | tree | the inputs are the initial stack; where shorter, a shared route keeps the subtable index on top and sums one zero-filter per subtable; a lookup folds the inputs into the row r by Horner's rule and forks a +1 or -1 empty stack at each run boundary of the table, d-stepping between them, or leaves the last input under r and steps two rows at a time; selectors `dp` (keeps a 1 and pops it), `(p+dp-)` (keeps a 0 and pops it) build a tree leaving an empty stack of weight 1 on each 1 row, a 0 subtable no branch and a constant 1 its pops; `(i+-)` beside n pops makes that `[1]` and the 0 rows `[]`; more ones than zeros builds the complement; equal halves pop untested | linear: at most 31 (n=2), 59 (n=3), 105 (n=4), min(27T/8+16n-14,U) (n≥5) characters (exact≤9) | proved | linear: worst max(n^2 + 12n + 6,E) commands past n = 2: a dp chain; E walked | linear: worst max(151,W) (n=1), max(217,W) (n=2), max(296,W) (n=3), max(383,W) (n=4), max((7n^2+123n)/2+80,W) (n≥5) bits; nested frames, W walked |
| Chicken | finite lookup | the essential input bits fold into a row number from a pushed base, and a load reads that row's chicken count back out of the program's own lines | linear: worst 366n-2+4n(n-1)+ceil((20n+8)/T)(8+T/2)+T+7min(T-1,T/2+8) (n=1..5), 8n+11T/2+1952 (n=6), 2778 (n=7), 3552 (n=8), 8n+11T/2+1952 (n≥9) characters | proved | poly n: worst 9n+1 (n=1..4), 9n+3 (n=5), 24n+8 (n=6..9), 10n+14M+28 (n≥10) commands: M, the widest winning input loop | linear: worst 19n+T+bit_stride(10,1,n)+T/2*ceil((20n+8)/T)+bl(10+ceil((20n+8)/T))+116+bl(T/2*ceil((20n+8)/T)+T-2)+bl(10n+4) (n=1..4), 19n+T+bit_stride(10,1,n)+T/2*ceil((20n+12)/T)+bl(10+ceil((20n+12)/T))+121+bl(T/2*ceil((20n+12)/T)+T-2)+bl(10n+6) (n=5), 2T+9n+189+bl(n-1)+bl(n+10) (n≥6) bits |
| Circlefuck | linear lookup | the tape is the program, so the table is its tail past the `@` that stops the run, entry 0 abutting the index digits; `}` deletes the cell under the pointer and slides the digits down into it; from seven inputs a character holds six rows, halved out one a unit of the low digit, while the high digits delete whole blocks | linear: worst T+33 (n=1), T+50 (n=2..6), T/4+D (n≥7) characters: table, one input loop, digit code | proved | linear: at most 93 (n=1), 10T+283n-3 (n=2..6), T+400n+77000 (n≥7) commands (exact≤6) | linear: at most 244 (n=1), 346 (n=2), 370 (n=3), B+2bl(R)+bl(n)+8n+66 (n≥4) bits; B initial tape bits, R their extent (exact≤3) |
| Circuit Diagram | tree | shared residual folds and a lookup halved once per input | linear: worst F cells. F is the cheapest block length's full lookup from four inputs | proved | poly n: worst G commands. G counts generations through quiescence | linear: worst W bits: widest generation, latches and stop flag |
| Clockwise | linear lookup | the ring is the table: one `!` per entry in a countdown row, and the index in the accumulator picks which one it is zero on, turning the pointer along that entry's own column; seven `.` an input build the index by Horner's rule, doubled between inputs by a two-row gadget that spends the accumulator as distance and buys back two per unit | linear: worst 25T+40n+20 (n=2..3), 11T+308 (n=4), 11T+264 (n=5), 11T+176 (n≥6) cells past n=1 | proved | linear: worst 7T+4n+32 past n=6 | poly n: worst 113 (n=1), 174 (n=2), 57n+53+bl(5T+8n+3) (n=3), 287 (n=4), 58n+54 (n≥5) bits: 7n-character queue (exact≤8) |
| COD | tree | a pre-order read tree on one eastward wire whose small subtables stand once at its end; each cod carries its target's code and one-sided U-traps sieve it | linear: at most H(W+3), W the full tree's columns over 16 shared blocks cells | proved | linear: at most 47 (n=1), 99 (n=2), 175 (n=3), C*(H-9)/2+2H*n+5n+360 (n≥4) commands for C columns and H rows (exact≤3) | poly n: worst W bits: live cods over every row |
| Collatz Multiverse | finite lookup | an array subscript may name `lineNumber`, so a cell is addressed by the number of the line that writes it; from nine essential inputs a longer cell is built in one register and shifted to its row by a computed jump; from five a cell of plain bits is spelled by quotients, N = a q + b with a and b any constants, and halved to its row through fresh array cells, t // 2 being what is left of t and t - 1 once the odd one is cleared; where shorter, a shared route jumps through one table of subtable blocks a level, the block's index held in one register | linear: at most 864+445(n-3) (n=3..4), P (n=5..9), H (n≥10) characters (exact≤4) | proved | linear: worst E lines: each runs once, or E a cell or shared program's worst | linear: at most W bits: registers, arrays and cursors at their peaks (exact≤4) |
| Combientièm | parameterized tree | each input is a or b; interpreting a node's name rebinds a and b to its children's names, so the next input runs the child it selects, and a leaf binds both to its bit, printed at exit; a stored table holds one symbol a block, each ticking a counter the first inputs set until the count runs out and the next symbol binds the last inputs; every N and L has a character after it, so no run removes from an empty continuation | linear: worst 8C+n+26 (n=1..2), 7C+n+29 (n=3..5), T/2+19n+75 (n=6..8), T/4+19n+203 (n=9..14), T/8+19n+2923 (n≥15) characters; C a diagram's nodes | proved | linear: worst 7C+10min(n,C)+3n+31 (n=1..2), 6C+11min(n,C)+3n+34 (n=3..5), 13T/2+18n+79 (n=6..8), 13T/4+18n+195 (n=9..14), 13T/8+18n+2435 (n≥15) steps; C a diagram's nodes | linear: at most 8(13C+n+41)+bl(2(C+11))+2 (n=1..2), 8(11C+n+44)+bl(2(C+12))+2 (n=3..5), 8S+8⌊4S/7⌋+bl(2S)+2 (n≥6) bits; S the longest program (exact≤5) |
| Container | finite lookup | the tree and threshold sum race packed word differences. A one-tick prefix selects the word and the low inputs select its answer | linear: worst 164 (n=1), 239 (n=2), 334 (n=3), 356 (n=4), 453 (n=5), P (n≥6) characters. P prices the packed lookup (exact=1..10,12,14) | proved | sqrt T: worst E commands. E counts through the scheduled exit tick | linear: worst W + 2bl(n) bits. W counts container and exit-code peaks |
| CreativeScript v2 | linear lookup | the table read at its essential inputs is one integer literal, and each essential input, most significant first, squares a divisor and multiplies it by 1 + x, so the divisor is 2^row and the quotient's low bit is the answer. A complemented input multiplies by 2 - x. | linear: worst digits(2^T-2)+41n+38 characters | proved | linear: worst 4n + 4 (n=1..8), 54 (n=9), 4n + 4 + R (n≥10) commands (exact=1..6,8,10,11) | linear: worst 13 (n=1), 2T+5+bl(4n+4)+bl(2n-1) (n=2..6), 3T+6+bl(4n+4)+bl(2n-1) (n=7..8), 3T+6+bl(54)+bl(2n-1) (n=9), 3T+6+bl(4n+4+R)+bl(2n-1) (n≥10) bits (exact≤6) |
| Cyclic tag | parameterized lookup | the high essential inputs pick a block of the table and the low ones shift its read phase, so one payload bit meets the only appending production; for short tables weighted zero padding advances the cyclic rule pointer to the indexed answer; the next empty rule deletes it; AND/NOR use a two-bit marker and a single one continuation; from two essential inputs a round-per-level diagram keeps each level's distinct subtables once and ships where shorter | linear: worst 3T + 2n + 1 (n=1..4), T+2^floor((n+2)/3)*(2^floor((n+2)/3)+1)/2+3*2^floor((n+2)/3)+3*2^(n-floor((n+2)/3))+2n+5 (n≥5) characters: weighted padding, then blocks | proved | T**(2/3): worst max(T+n+2,K) (n=1..6), max(n+67,K) (n=7), max(n+3+2^floor((n+2)/3)+2*2^(n-floor((n+2)/3)),K) (n≥8) steps, K a shared diagram's L0+2+mP+Pm(m-1)/2 | linear: worst max(8T+9+bl(T+n),W) (n=1..6), max(536,W) (n=7), max(8*(2^floor((n+2)/3)+2*2^(n-floor((n+2)/3)))+9+bl(n+3+2^floor((n+2)/3)+2*2^(n-floor((n+2)/3))),W) (n≥8) bits: queue, production pointer and output latch; W bounds a shared diagram |
| Decleq | tree | shared decision trees race packed word pages in a binary de Bruijn dictionary | linear: worst 108 (n=1), 148 (n=2), 196 (n=3), 269 (n=4), D (n≥5) characters (exact=1..4,11..16,18,21) | proved | poly n: worst 50n + 96 commands past n = 1: 47 passes, n - 2 copy jumps | linear: worst W bits. W prices the live addresses and cursors |
| Dimensional | linear lookup | weighted lookups double the input index on dimension 1; coordinate guards select a suffix block to paint or chain with a common reader | linear: worst 2T+20n+42 (n=1..2), 113 (n=3), T/2+20n+33 (n=4..10), T/2+16*2^bl(n-1)+20n-20*bl(n-1)+17 (n=11..12), 3T/8+13*2^bl(n-1)+20n-20*bl(n-1)+979 (n≥13) characters (exact≤18) | proved | linear: at most max(11T + ⌊(2T+1)/5⌋ - 4n + 43, 11T/8 - 4n + 4598) commands past n = 3 (exact≤8) | linear: at most (n+4)T+n(n-1)/2+5n+13+bl(2T+20n+40)+bl(2n-1) (n=1..2), 115 (n=3), 145 (n=4), 187 (n=5), (n+4)T+n(n-1)/2+5n+13+bl(2T+20n+40)+bl(2n-1) (n=6..10), 8T (n=11..12), 32T (n≥13) bits (exact≤5) |
| EGL | finite lookup | a boustrophedon table has three rows per block; binary weights walk horizontally or down whole blocks; symmetric tables retain the count reader | linear: worst 3T+25n+digits(T)+8 (n=1..3), 152 (n=4), 204 (n=5), T+2^⌊(n+2)/2⌋+5·2^(n-1-⌊(n+2)/2⌋)+25n+digits(2^⌊(n+2)/2⌋)+digits(3·2^(n-1-⌊(n+2)/2⌋))+28 (n≥6) characters | proved | linear: worst (1+R)*(3T+85n+5)+R (n=1..3), 388(1+R)+R (n=4), 499(1+R)+R (n=5), (1+R)*(T+2^⌊(n+2)/2⌋+5·2^(n-1-⌊(n+2)/2⌋)+85n+26)+R (n≥6) commands; R marks wrapping | linear: at most (1-G)*(3T+2n+10+bl(L-digits(T)-3)+bl(L-digits(T)-9))+G*(W*H+E+7+2max(1,bl(W-1))+2max(1,bl(H-1))+2max(1,bl(B)))+2bl(n)+G*F bits; G marks grids, W by H; B counts the body (exact=1..3,5,7,8) |
| Emblema | parameterized lookup | each essential input adds 0 or 2 to an index that {+} doubles in place, so the index is 2^m + 2 row and never 0 at a block; {!+!r} halves it into the other register and the first counts up to it, one a row, from 2^(m-1); each non-default row jumps to its bit's halt line when the registers are equal; an index no jump catches falls to the default halt line; a halt line leaves both registers at its bit; up to three last inputs may wait until after the count, whose jumps then name cells of 2, 4 or 8 answers, each a place in a de Bruijn sequence that a shared line counts along; where shorter, a shared route keeps 4 times the subtable index in b, adds 1 + 2 bit a level and jumps on the counted point to the child's line | linear: worst 36 (n=1), 2T+5n+29+min(T/2,3n-2) (n=2..6), 5T/4+8n+76 (n=7..8), 23T/32+8n+276 (n=9..13), 3T/8-2⌈T/2048⌉+8n+4516 (n≥14) characters: 1-8 rows a test | proved | linear: at most max(31T/2-n-3,E) (n=1..4), max(16T-5,E) (n≥5) steps, E a shared run (exact≤6) | poly n: at most max(14,W) (n=1), max(4+bl(3T/2+5n+6+min(T/2,3n-2))+2bl(3T-2)+bl(3T/2-1),W) (n≥2) bits, W a shared peak (exact≤6) |
| Eval | linear lookup | fixed reversed stack order selects the indexed row; a symmetric table drops one end of its outputs by count per input | linear: worst T+7n+D+1 (n=2..3), 3T/4+7n+D+12 (n≥4) characters, unwrapped | proved | linear: worst T+7n+R+2 (n=2..3), 3T/4+7n+R+13 (n≥4) commands, unwrapped source with all-one setters | linear: worst 8L+T+n+1+bl(L) (n=2..3), W (n≥4) bits |
| FALSE | tree | shared trees and formulas split in input order; 32-bit packets pushed side by side are picked by up to four bits, the rest by conditionals, and a signed multiplication extracts the answer | linear: worst 68 (n=4), 84 (n=5), 10n+21+11T/32 (n=6..9), 5n+61+11T/32+5T/512 (n≥10) characters through n=15 | proved | linear: worst E commands. E prices the longest feasible command path | linear: worst P+bl(n) bits. P is the stack, variables and frames at their peaks |
| Fargo | tree | factored expressions race a fixed-length mask lookup from eight inputs | linear: worst F. F prices the packed lookup from eight inputs | proved | linear: worst E commands. E counts eager tokens and frame boundaries | linear: worst F + 3 - 2D bits. F is peak frame size and D marks the false literal |
| Fish | finite lookup | the inputs form a Horner index and g fetches its table bit; six-bit packing is used only while float coordinates remain exact | linear: worst 18n+18 (n=2), 15⌈(4n+43)/15⌉+6+⌈T/6⌉ (n=3..45), 2^bl(4n+39+4bl(4n+43))+6+⌈T/6⌉ (n=46..55), 2T (n≥56) cells | proved | poly n: worst 9n+9 (n=2), max(6n+9,4n+43,D*(C+1)) (n=3..55), 9n+9 (n≥56) commands | poly n: worst 15 (n=1), bl(9n+8)+n+13+bl(n) (n=2), max(bl(4n+42)+bl(n)+1+max(2max(7,n)+3,bl(15ceil((4n+43)/15))+71),D*(bl(C)+bl(n)+1+max(S,bl(P)+71))) (n=3..45), max(bl(4n+38+4bl(4n+39+4bl(4n+43)))+bl(n)+2n+4,D*(bl(C)+bl(n)+1+max(S,bl(P)+71))) (n=46..55), 123+bl(n) (n=56..100), n+13+bl(9n+8)+bl(n) (n≥101) bits |
| Flipscript | tree | shorter of the shared decision diagram and a projected lookup with 48-bit words; a Gray-order scan answers above 62 retained inputs | linear: worst F characters; F prices the direct lookup from five inputs or the Gray scan | proved | linear: worst E commands; E bounds the Gray scan above 62 inputs | poly n: worst V+bl(R)+bl(2n) bits; V prices written registers and direction |
| Forbin | finite lookup | the last inputs compute shared suffix-mask values. A prefix branch chooses a block and the middle inputs halve its parameter window to select the answer | linear: worst 88 (n=1), 131 (n=2), 190 (n=3), 256 (n=4), 353 (n=5), P (n≥6) characters. P prices the mask lookup | proved | poly n: worst E commands. E prices the longest route | linear: worst W bits. W counts locals, frame and input counters |
| FRACTRAN | parameterized tree | input exponents select a shared decision diagram or address a word of packed answers | linear: worst 14 (n=1), 40 (n=2), 74 (n=3), 138 (n=4), S (n≥5) characters. S prices the packed lookup | proved | poly n: worst E commands. E counts diagram levels or selection, clears and chunk moves, including the halt | poly n: worst W bits. W prices the peak prime-exponent map and the final print flag |
| Globe | parameterized lookup | every input is an A or B symbol; one level per essential input makes its B odd, so the table's blocks or rows see the bit and keep the half it selects, and the one row left prints from F | linear: worst S (n=1..31), 32T (n≥32) characters. S counts packed cells, decoder rules and control states (exact≤22) | proved | poly n: worst n + 2 steps | linear: worst W bits per generated layout |
| Hot | tree | AA0 branches on one framed input. Equal halves use A0A0, and symmetric tables can use a [list indexed by set-bit count](hot-profile.md). Where shorter, the root's read is applied to one list a level of the distinct subtables, each read keeping a selector for the next list. A [stored lookup](hot-lookup.md) iterates one read-and-drop level per input over entries of two rows each | linear: worst U (n=1..4), T/2+11n+98 (n≥5) characters (exact≤12) | proved | linear: worst max(6n+3,K) (n=1..3), 40 (n=4), max(16n+7,K) (n≥5) rewrites | linear: worst max(48T-21+bl(n),W) (n=1..2), 349 (n=3), 718 (n=4), max(3382,W) (n=5), max(4406,W) (n=6), W (n≥7) bits |
| IEBEL | tree | shared chains race register banks from six inputs, eight rows a load, and banks of suffix words from seven | linear: at most 47 (n=1), 74 (n=2), 138 (n=3), 208 (n=4), 342 (n=5), 587 (n=6), F (n≥7) characters (exact≤5) | proved | poly n: at most 6 (n=1), 3n+2 (n=2..5), E (n≥6) commands (exact≤5) | poly n: at most 275 (n=1), n+275 (n=2..5), V (n≥6) bits (exact≤5) |
| im a queue | parameterized lookup | the table is the program, one cell of conditional enqueues per word of the table; the high inputs put their row in zeros before a marker 1, which is in front in that row's cell alone and so enqueues its word whole; zeros in the cell, or a run of ones ahead of the marker, cancel the row's shift; the low inputs' zeros, enqueued before the word, pick its entry; 0s that start a word are left out, as the queue then runs dry on a 0; the smallest split ships, and symmetric tables enqueue one entry per count outright | linear: worst 6T+3n+4 (n=1..2), 2T+4W+G^2+2G+3n+4 (n=3..8), 2T+4W+11G+3n-4 (n≥9) characters | proved | linear: at most 12 (n=1), 22 (n=2), 34 (n=3), ⌊(S+D)/2⌋ (n≥4) commands (exact≤3) | linear: at most 45 (n=1), 70 (n=2), 87 (n=3), 8Q+9+bl(⌊(S+D)/2⌋-1) (n≥4) bits (exact≤3) |
| Inject | finite lookup | one table block halved by `O(n)` conditional substitutions; from eight inputs a symbol holds several rows, expanded first | linear: worst D characters. D is the least floor(T/r)+(T mod r)+92+expansion over r<=8 | proved | linear: worst 8n+12 looped, 8n+14+r at r rows a symbol, 9n+5 halved, a tree's longest path (exact≤9) | linear: worst C*(64n+144+bl(n+7)+bl(n+1)+bl(n+3)+bl(n+4)+bl(n+6))+(U-C)*(8T+814+bl(n+1)-bl(n))+P+bl(2n)+bl(n) bits. C marks the literal tail, U unpacked rows and P the packed peak |
| INTERCAL | parameterized tree | a shared expression competes with sixteen-row words selected by checkerboard masks | linear: worst F characters. F prices the packed words and their selectors | proved | linear: exact S commands. S counts statements including GIVE UP | linear: exact B+bl(S) bits. B counts written state and S counts statements |
| Kiss | tree | S selects between halves, and SS(SKK) reads an ignored bit. Symmetric tables can share a level or use a [list indexed by set-bit count](kiss-profile.md). Where shorter, one term a level composes over the level's distinct subtables, its state a selector. A [stored lookup](kiss-lookup.md) absorbs the entries into two closures a level and reads between them | linear: worst 7T-5 (n=1..5), 359 (n=6), 429 (n=7), T+11n+175 (n≥8) characters: the tree, then the lookup | proved | linear: worst max(4n-1,K) (n=1..3), max(29,K) (n=4), max(41,K) (n=5), max(127,K) (n=6), max(293,K) (n=7), max(28n+9,K) (n≥8) rewrites | T**2: worst max(43,W) (n=1), max(24T+2bl(n)+17,W) (n=2..3), max(P,W) (n=4..10), max(85T/2-47+2bl(n),W) (n=11..13), max(40T-39+2bl(n),W) (n=14..15), max(24T+17+2bl(n),W) (n≥16) bits |
| kxgxyo | tree | each input is a byte 0 or 1; a tree node `a z <one> r <zero>` never leaves its one-branch, since with no negative literal a nonzero top never returns to zero, and each leaf prints its digit and spins in `z r`; a stored lookup pushes the table first, in groups that sum to -1, so adding a group to the counter drops it and counts one down, then each further input drops half a group, and the last ones add to an entry that is a position in a de Bruijn string, read by a nested countdown; a shared route holds the subtable id on the stack and merges points with equal children by a loop adding w to every id but c | linear: at most 3T/4+O(√T·log T), the stored lookup with its widest entries characters (exact≤8) | proved | linear: worst max(2n+5,K) steps, K a shared or lookup program's longest path | linear: worst max(2n+15+bl(n),W) bits, W a shared or lookup program's widest stack, index and cursor |
| LaserFuck | finite lookup | above six inputs the pruned tree races a weighted lookup; from eight a lookup rewriting one chunk of cells a grid row races both | linear: race A cells from the tree/lookup race; the shared and snaked routes only lower it (exact≤3) (race=4..6) | proved | linear: at most E steps at seed 2. Other headings add up to two (exact≤8) | linear: at most W bits including the final dump (exact≤8) |
| Line | linear lookup | the inputs move the pointer to their row, the first four of nine or more by strides a counter repeats; one strand writes the table and a scan finds the marked cell; small trees and complete ordered residual folds race it by area | linear: at most 122*(71T+90n+300) (n=6..7), 300*(37T+90n+800) (n≥8) pixels | proved | linear: worst 5 (n=1), 8 (n=2), 8T+2n+5 (n=3..7), 7T+2n+9 (n=8), 157T/16+2n+515 (n≥9) commands by default (exact≤8) | T log T: worst 10 (n=1), 12 (n=2), 57 (n=3), 108 (n=4), T(n+1)+3n+17 (n=5..7), T(n+1)/2+3n+8+bl(2n-1)+bl(3n-2) (n≥8) bits by default ([proof](#line-workspace)) |
| Lorry | linear lookup | each input is depot k at 0 or 1; every test runs from depot 0, whose fuel is infinite, leaving exactly the bit in the tank; doubling loops fold the inputs into the row index in depot 1 and a nested chain withdraws each run of unchanged rows in one visit and adjusts the answer in depot 2 by each step of the table; the drained index then moves the answer to depot 1 | linear: at most 40 (n=1), 12*2^n+11+P (n=2..8), 4*2^n+11G+F (n≥9) characters: P prefix chars, G chunks, F fixed chars (exact≤8) | proved | linear: at most 34 (n=1), 12*2^n+17+Q (n=2..8), 4*2^n+11G+F+Q (n≥9) steps: Q steps in loops, G chunks, F fixed chars (exact≤8) | poly n: at most 15 (n=1), bl(S)+bl(R)+bl(K)+V+1 (n≥2) bits: S size bound, peak depot R, tank K, tape V (exact≤8) |
| Malbolge | exception | positional two-answer cells through sixteen inputs; at seventeen, each 15-bit prefix has a three-answer word and one shared spill slot; finite source space excludes some eighteen-input tables ([construction](#malbolge-bound)) | linear: worst R+1 (n=1..11), 11997 (n=12), 15260 (n=13), 21831 (n=14), 52480 (n=15), 59049 (n≥16) characters | proved | poly n: worst M commands. M counts the prefix and longest reachable stub through 16 inputs, then 9075 | poly n: worst K bits. K counts the larger constant program’s peak component widths |
| Markont | parameterized lookup | an order's count is a decimal number holding 2^q rows; the inputs are the digits of three prices: B's picks the run of equal chunks whose block bids its slots' counts on A, a SELL's on A absorbs every slot above the selected one, and C's picks the row r, whose block pops 2^r bids a pass and leaves one on O; each count is the difference from the slot below mod 2^2^q, so the bids left are the selected rows plus a multiple no bit read sees; O's passes are popped by twos, so it ends at bit r, and two MARKET orders halt | linear: at most S characters. S prices every run distinct at the best split (exact≤2) | proved | linear: worst E steps: the dearest run, slot and row | linear: at most 57 (n=1), 68 (n=2), 95 (n=3), W (n≥4) bits: prices, book, blocks and cursor at their widest (exact≤3) |
| Minsky Swap | parameterized lookup | uniform ++/** runs; weighted stages index the higher essential inputs while the last one to three stay in scratch, and a cascade routes row pairs to four fixed leaves, or 4 or 8 rows into a ladder that adds their place in a shared sequence of answers to the scratch before a second cascade reads it; symmetric tables count set inputs | linear: worst R characters. R races the cascades and the diagram | proved | linear: worst 10 (n=1), 16 (n=2), 22 (n=3), 38 (n=4), max(67,K) (n=5), max(T+6n+5,K) (n=6), max(T/2+6n+68,K) (n≥7) commands: K a diagram | poly n: worst 9 (n=1), 10 (n=2..3), 12 (n=4), max(n+3+bl(T+6n+12),W) (n=5..6), max(n+3+bl(T/2+6n+72),W) (n≥7) bits. W a diagram's peak |
| moar cheese :3 | parameterized lookup | the queue holds pairs of answers, written as calls that re-enqueue themselves, with a name for each run of three used three times; doubling calls count dequeues while each input keeps one half, then the last bit decodes the remaining byte; a symmetric table drops one popcount entry per 1 | linear: worst 61 (n=1), 148 (n=2), T+20n+106 (n=3..9), 1204 (n=10), T+20n+682-4floor(T/6) (n≥11) characters, n=1..14 | proved | linear: worst 12 (n=1), 2n^2+11n+17 (n=2..3), 7T/2+13n+1+D+U (n≥4) commands; D named runs, U uses | linear: worst 87 (n=1), 148 (n=2), 178 (n=3), 4T+9n+71+8D+bl(T/2-2U+D+n+8)+bl(D+14)+bit_stride(11,1,D)+2bit_stride(D+15,1,n-2)+bit_stride(D+n+13,1,3)+bit_stride(D+n+18,1,3) (n≥4) bits; packed queue, definitions and call frames |
| Monotonic Boolfuck | tree | shared subtables occupy tape blocks selected by the pointer; from five inputs a tree over the first inputs writes one word of rows and one reader jumps inside it | linear: worst 30 (n=1), 5T+13n+10-Z (n=2..4), 3T+H-Z (n≥5) characters | proved | linear: worst 31 (n=1), 57 (n=2), 91 (n=3), 145 (n=4), C*(5n^2+28n+16)+E (n≥5) commands: C counts, E prices the rest | linear: worst 24 (n=1), 46 (n=2), 73 (n=3), 133 (n=4), V+W (n≥5) bits: V counted, W any other program's last tape |
| Nandypants | tree | shared chains read and dispatch one bit at a time; from five inputs a competing layout stores the input bits, selects a shared suffix word by backward label and prints at a forward label | linear: worst 50 (n=1), 74 (n=2), 120 (n=3), 176 (n=4), F (n≥5) characters | proved | sqrt T: worst 29 (n=1), 40 (n=2), 52 (n=3), 64 (n=4), E (n≥5) commands | poly n: worst 23 (n=1), 25 (n=2..3), 27 (n=4), V (n≥5) bits |
| Nybbleist | linear lookup | packs four answers per pushed nybble, jumps to the block the first inputs name, drops half the front per zero and shifts by the last two essential inputs; affine tables XOR selected inputs | linear: worst 14 (n=1), T/4+2H+K (n≥2) characters | proved | linear: worst 6n+3 (n=2..3), T/4+H+3n+J+7 (n≥4) steps steps; an all-zero row runs every instruction | linear: worst 9 (n=1), 14 (n=2), 23 (n=3), T+8+bl(T/4+H+3n+J+7)+bl(n) (n≥4) bits; packed deque, registers and cursors |
| oBrainfuck | linear lookup | pairs of rows laid on the tape; a raw input sum walks to one under ordinal pairing, or over counts of ones, or tests parity; from eight a chunk updated between two counters races | linear: at most F (exact≤4) | proved | linear: at most 389 (n=1), 780 (n=2), 263343 (n=3), E (n≥4) commands (exact≤3) | linear: at most 23 (n=1), 31 (n=2), 548 (n=3), V+bl(P)+bl(n)+bl(L) (n≥4) bits (exact≤3) |
| OwO | linear lookup | four cells hold one chunk's answers and c0 the chunk index; laps joined by / each take one off c0 and add V[j+1] - V[j-1], and once c0 is 0 a / skips one lap and lands inside the next, so index i runs laps 1..i, i+2, i+4, ... and leaves V[i] plus a constant; the last two inputs then walk to the answer | linear: worst 394 (n=1), 447 (n=2), 524 (n=3), 7T/2+63n+319 (n=4..7), 13T/2+63n-281 (n=8..9), 11T/2+63n+381 (n≥10) characters | proved | linear: worst 394 (n=1), 447 (n=2), 512 (n=3), 600 (n=4), 13T/4+50n+349 (n=5..7), 25T/4+50n-251 (n=8..9), 21T/4+50n+408 (n≥10) steps | poly n: worst 56+bl(n) (n=1..6), 61 (n=7), 63 (n=8), 66 (n=9), 8n+bl(n) (n≥10) bits |
| Painfuck | tree | streaming branches read and halt at a leaf; from five inputs a word of four-answer values is walked to one, under forks on the leading inputs; shared residuals, affine sums and set counts cover structured tables | linear: worst 5 (n=1), 7T/2-4 (n=2..4), T+5n+30 (n≥5) characters (exact≤4) | proved | poly n: worst 5 (n=1), 9 (n=2), 2n+6 (n=3..4), 5n²+9n+60 (n≥5) commands (exact≤4) | poly n: worst P + bl(L) + bl(2n-1) + bl(n) bits. P prices tape, origin, pointer and loop peaks |
| Piet | finite lookup | two-row strips of packed pairs; literal products, majority counts | linear: worst 10 (n=1), 26 (n=2), 7T/4+8n+2P+4 (n≥3) codels; P count push (exact≤12) | proved | linear: worst 5 (n=1), 13 (n=2), 19 (n=3), max(T/2+4n+C+3,E) (n≥4) steps; C count push, E shared | linear: worst 9 (n=1), 16 (n=2), 28 (n=3), max(5T/4+2n+3+bl(7T/8+P+4n+1)+bl(2n-1)+bl(n),W) (n≥4) bits; W shared (exact≤9) |
| Pilas | tree | a symmetric table sums its bits and one equality test per count prints that output; where shorter, a shared route holds the subtable id on line one's stack, adds each read byte times a stride to it, and merges points with equal children by a loop moving the id from c to its survivor; a stored lookup pushes the table as digits on line one, whose blocks a loop drops while line two, in lockstep, hands it one zero a block, and the last inputs add to a digit that is a position in a de Bruijn string | linear: worst 3T/8+O(√T), the stored lookup's length (n≥3; 20, 53 below) characters | proved | linear: worst max(29,E) (n=1), max(46n-21,E) (n≥2) commands, E a shared or lookup program's worst run | linear: worst max(25,W) (n=1), max(29,W) (n=2), max(32,W) (n=3), max(bl(n)+max(2n+25,6K+12+P),W) (n≥4) bits; K kept bytes, P pointer bits, W measured peak |
| Q-BAL | linear lookup | one attachment shifts the projected table integer by the row or sums the essential inputs for parity, then returns the remainder modulo two Complemented inputs can shift the contrasting prefix to the low end. | linear: worst 13 (n=1), digits(2^T-1)+power2_digits_sum(n)+4n+9 (n≥2) characters, attained by OR from n=2 | proved | poly n: worst 1 commands | poly n: worst bl(n) + 4 bits |
| Qrain | tree | shared flag trees race a prefix that writes one word of answer flags; the suffix addresses a flag pair and supplies the ASCII tail | linear: worst F | proved | poly n: worst E commands. E counts the longest feasible queue route | poly n: worst W bits. W sums component peaks on a feasible queue route |
| Quassaunt | tree | shared residuals read every input depth; a shared dispatcher selects child IDs from stored transition records | linear: worst characters: maximal layers with balanced references | proved | linear: worst C*(26S+8n+7min(n,X)+40)+J*(26D+32n+118)+(1-C-J-N)*(n+2)+2Q+G steps. J marks records and D counts states | linear: worst W bits: source, store queue and active frames |
| REFRACTRAN | parameterized tree | the high inputs select a fraction whose numerator holds a chunk of rows, or three fractions select each child in a reduced decision DAG. Parity counts input exponents in pairs | linear: at most 13 (n=1), 38 (n=2), 75 (n=3), 111 (n=4), S (n≥5) characters. S prices full banks or diagrams (exact≤4) | proved | linear: worst E commands. E counts forward scans, path reflections and the final dump | linear: worst W bits. W counts the peak integer, cursor and flags on a feasible row |
| Retrograde | parameterized tree | a single turn chooses one emitted child in either direction when its two functions match the siblings; backward ids are interned bottom-up; input bits and entry direction are restored, ordered setters precede the tree and the final cell carries the answer | linear: worst 9 (n=1), 25 (n=2), 3T/2+13·2^B+2^(M+1)+11M+4B-16 (n≥3) characters | proved | sqrt T: worst C+max(12n - 2,E,Q*(4·2^M+8M+12B-2)) (n=1..5), C+max(12n - 2,E,Q*(4·2^M+8M+13B-1)) (n≥6) commands: E shared, the lookup's walk, C the complement's toggle | linear: worst max(10,W) (n=1), max(13,W) (n=2), max(2n+8+bl(n),W,Q*(bl(L)+bl(2^(M+1)+2B)+2^(M+1)+2B+3)) (n≥3) bits; W shared, Q a lookup |
| ROTfuck | finite lookup | every loop's cycle is 0 (mod 8), so its exit rotation is the same whatever its trip count | linear: worst 208 (n=2), 3T/2+79n+45 (n=3..6), 3T/2+98+31n+(97⌊(n-1)/5⌋+16floor((⌊(n-1)/5⌋+((n-1)%5)%2)/2))/3-5min(1,((n-1)%5))+min((48(2^((n-1)%5)-1)%256),256-(48(2^((n-1)%5)-1)%256))+32(T/2-2^((n-1)%5))/93 (n≥7) characters: balanced row pairs, n=2..10 | proved | linear: worst E commands for the selected rotation and layout, including comments and constant loops | linear: at most C*(16+F+bl(S+80))+(1-C)*(W+n+8+bl(2T+6)+bl(X))+bl(L)+bl(n) (n=2..6), C*(16+F+bl(S+80))+(1-C)*(W+5n+35+bl(2080L)+bl(2T+6))+bl(L)+bl(n) (n≥7) bits. C marks constants, F forward; S, X count steps, W strip bits (exact≤3) |
| S*bleq | finite lookup | projected bit or packed lookup against a hoisted tree in either polarity | linear: worst A characters. Bit table or row pairs through n=10, then packed chunks or row pairs | proved | poly n: worst E+(1-K)*(3n+3) instructions. E counts the lookup or small-tree path; parity attains the tree bound from n=7 (exact=1..5,7..9) | linear: worst P + bl(R) + bl(n) bits. P counts peak written memory and R counts cells |
| SendStuff | tree | distinct subtables share named nodes, with an anonymous single-use root; an Input node sends a 1 through `Subtract 49` and a 0 through `Divide 48`, `Subtract 1`; equal halves and constant chains read their bits unbranched; last-input identity/negation share the constant reader with a unary tail; from seven inputs one number may carry all of them, each digit turned into a factor of a power, and the table is one constant divided by it | linear: worst characters: the widest diagram, or one constant of 5T/16 digits | proved | poly n: worst U*(n+1+R) + (1-U-P)*(4n+2) + P*M steps: unary U adds R sends, one constant P takes M | T log T: at most U*(10+bl(n+R))+(1-U-P)*(10n+12+W)+(1-P)*bl(n)+P*C bits. U marks unary readers, W sums index widths, P and C price one constant's frames (exact≤6) |
| Shakespeare | linear lookup | parity sums retained inputs modulo two; a table is words of 2 to 9 rows on a character's stack, popped down to the row and halved to its bit, or, when shorter, one number packed by Horner's rule, divided by two to the row, mod 2 | linear: at most 215 (n=1), 419 (n=2), 578 (n=3), 799 (n=4), S (n≥5) characters. S names every word value (exact≤4) | proved | linear: worst C+4P, at the first row of the bottom word | linear: at most 9 (n=1), 13 (n=2), 18 (n=3), H+W (n≥4) bits: the words and the cast at their widest (exact≤3) |
| SLOW ACV MAMMALIAN | linear lookup | a read chain banks each bit on array 16 and the dispatch's `DIGEST LEAPFROG` reads that sum as the slot address; up to eight pooled weights are CONSUMEd from planted cells, so they never read the sum and need not be multiples of the stride; from its slot every later slot runs (two tokens guarded, or one when packed for the known LEAPFROG reading, 512 rows per 765 slots at I/O 255), and the DIGESTs toggle the printed sum | linear: worst characters: Horner arm through n=8; full toggle table from n=9 | proved | linear: worst E commands. E counts the longest feasible route | linear: worst M + bl(n) bits. M counts written machine peaks |
| Smallfuck | parameterized tree | a banded Davio tree, affine chain and packed word lookup, its words walked back once, compete; suffix inputs fold the selected word down to one answer | linear: worst F characters | proved | sqrt T: worst E commands. E counts the longest feasible path | linear: worst L + bl(L) + bl(R) + 1 bits: a tape bit per source character, pointer to cell R |
| Smu | tree | a node stores its halves under the input bit's own names and pushes the one the bit names as the next run's program, above seven skip runs except at the final byte, where the leaf takes the last bit; a node with equal halves is a pad; macros carry the repeated text, and a subtree two parents reach is one more when that is shorter; a fixed four-row dictionary races the shared tree from ten inputs | linear: worst 138+13T/2 (n=1..2), 183 (n=3), 2T+180 (n=4..5), 304 (n=6), min(2T+156,T+288) (n=7..9), D (n≥10) characters; D prices the four-row dictionary | proved | poly n: worst 55n - 1 commands, eight runs per input byte | linear: worst 1490 (n=1), 24(177T/2-80)-1214+bl(177T/2-80)+bl(n) (n≥2) bits; expanded code, stack and bindings |
| Sonata | finite lookup | one rule a minority row answers through four inputs, a constant the rest; beyond, the essential input bits double a unary row index in one rewrite each, and each index unit strips one entry of the table read at them; an entry may be a symbol that a rule rewrites to its four or eight rows, indexed the same way. At the Unicode name boundary, a fixed-name mask reads the same bits | linear: worst T+4n+80 (n=1), (n+5)T-1 (n=2), (n+5)T/2+2n+5 (n=3..4), T+4n+80 (n=5..6), T/2+4n+115 (n=7..9), T/4+4n+321 (n=10..15), T/8+4n+4705 (n=16..55040), T+n+161 (n≥55041) characters | proved | linear: worst T+n+2 (n=1), 2 (n=2..4), T+n+2+min(1,floor(n/55041)) (n≥5) steps: row rules to n=4, then index, strips, halt | linear: worst 16T+10 (n=1), 8n+2 (n=2..4), 16T+10+16min(1,floor(n/55041)) (n≥5) bits: the input, or an index beside the table |
| StackFlow | parameterized tree | a node pushes its 0 child on stack 1 and its 1 child on stack 2 and pops its input's stack, whose `0` pops 1 and `1` pops 2, so the child the input selects runs next; the subtable halves on each read, a leaf pushes its bit onto the never-popped output stack, which prints it, and pops an added halt-only stack; ignored inputs sit under garbage or a read input that is never popped past, or on the output stack, whose initial contents are not printed; from six essential inputs the table may instead be a stack's initial contents, popped once per unit of the high inputs' index, which a Horner counter builds in unary, doubling on each read, the last block's halves then picked by the low ones | linear: at most S characters. S prices every stack's text (exact=1..9,12,16,19) | proved | linear: at most 2n + 2 (n=1..5), floor((26T + 6n + 88)/12) (n=6..9), floor((13T + 6n + 106)/12) (n≥10) steps (exact≤10) | linear: at most W bits per generated program. W maximizes the stack payload over every path (exact≤5) |
| Stisp | parameterized tree | through four inputs minority-row equations may match the input list once; from six inputs the diagram races a fixed-size lookup, from eight one nested list of answer words a prefix; heads are named atoms or bounded literal pairs selected by native pattern equations | linear: worst F. F gives the finite maxima through seven inputs and the nested lookup length thereafter | proved | poly n: worst 1 (n=1..2), n (n≥3) rewrites: the diagram consumes one frame per input | poly n: worst max(32n+1-C*(24n-8),W) bits. C marks one-frame sources, W prices a nested list |
| Subleq | finite lookup | shared direct-jump residual DAG or projected bit or packed lookup | linear: worst A characters. Bit table or row pairs through n=9, then packed chunks or row pairs | proved | poly n: worst E (n=1..6), 5n+2 (n=7..9), 8n+14W+9 (n≥10) steps. E counts the longest emitted path, W rows a chunk (exact=1..6,8,9,12) | linear: worst B+bl(P)+bl(n)+G+K*(A+D+0*I+0*M) bits |
| Suffolk | linear lookup | workspace-limited NOR cofactors share computed values; fallbacks count down from the row, in half or a quarter of the rows; a flag from the last byte suppresses incomplete records | linear: at most 15T/2+3·2^⌊(n+1)/2⌋+3·2^⌊n/2⌋+51n+489 (n=4..5), 15T/2+3·2^⌊(n+1)/2⌋+3·2^⌊n/2⌋+51n+485 (n=6), 15T/2+3·2^⌊(n+1)/2⌋+3·2^⌊n/2⌋+51n+484 (n=7), 43T/8+3·2^⌊n/2⌋+3·2^⌊(n-1)/2⌋+51n+817 (n≥8) characters (exact≤7) | proved | linear: worst L + R commands: R is the prefix through the first read: one pass, then EOF | poly n: worst W bits. W sums component peaks over a feasible row and its EOF restart |
| Super SNUSP | linear lookup | all reads precede a finite literal/shift lookup; persistent stack operands survive the read and chunk phases Incrementing a read before its remainder complements that input. | linear: worst 27 (n=1), digits(2^(T-1))+8n+19 (n≥2) cells: one row | proved | linear: worst 27 (n=1), digits(2^(T-1))+8n+19 (n≥2) commands: straight line | linear: worst max(W,(1-min(W,1))*(T+2n+14+bl(L)+bl(n))) bits past n = 4: one literal, or a fold's W |
| Taglate | linear lookup | each pass halves the packed leaves by one input; the last inputs shift the remaining leaf to its answer bit; a narrow table races shared subtables | linear: worst 45 (n=3), 92 (n=4), 128 (n=5), T/8+n²+24n-25 (n≥6) characters: eight-row leaves | proved | linear: worst max(36+96K+B,E) (n=3), max(68+93K+B,E) (n=4), max(102+104K+B,E) (n=5), max(7T/8+n^2+10n-5+K*(7T/8+2n+70)+B,E) (n≥6) commands: B bootstrap commands, E shared, K printable leaves | linear: worst max(max(86,7B)+bl(R)+bl(n),W) (n=3), max(max(117,7B)+bl(R)+bl(n),W) (n=4), max(max(2T+13n+33-K*(T/2+17),7B)+bl(R)+bl(n),W) (n≥5) bits: B setup commands, K printable leaves, R tokens, W shared |
| Thue | linear lookup | one rule a row matches the read inputs through three; beyond, the table is the starting state, one character an entry, and the bit read rewrites every adjacent pair to one of its two members, so the state halves per essential input and the last character is the answer; an ignored input's round reads its line and deletes it; the rules never overlap, so the language's random rule choice has nothing to choose | linear: worst 36 (n=1), (n+7)T+18n-4 (n=2..3), T+187 (n=4..6), T/2+223 (n=7..9), T/4+367 (n=10..14), T/8+2671 (n≥15) characters | proved | linear: worst 2n+1 (n=1..3), 2T+3n-2 (n=4..6), 2T+3n-1+E (n≥7) rewrites; row rules to three inputs, pair expansion from seven | linear: worst 8n+16+bl(2n) (n=1), 8n+24+bl(2n) (n=2..3), 8T + 24 + bl(2n) (n≥4) bits: the state string, T+3 characters from n=4 |
| Trml | tree | the bits follow a prefix tree whose root keeps one child per bit; a repeated subtree is a one-character name expanded at the root, a left fold of one two-bit operation needs only its rows, and through five inputs minority-row rules race both | linear: worst 13 (n=1), 23 (n=2), 44 (n=3), 80 (n=4), 2T+n+51 (n=5..6), T/2+n+164 (n≥7) characters (exact=1..4,8) | proved | poly n: worst n+1 (n=1..3), 6 (n=4), 2n-1 (n≥5) steps (exact=1..4,6,9,11..13) | linear: worst 17 (n=1), 25 (n=2), 41 (n=3), 281 (n=4), 16T+8n-7 (n=5..6), 4T+8n+937 (n≥7) bits (exact≤4) |
| Tubes | linear lookup | row 0 writes a cell per table entry. The double splitter exit starts the memory walk for a 1, with w - 1 double cells completing its weight w. Both arms set the cell to 1 before merging. An ignored input is a bare read | linear: worst 18 (n=1), 3max(2T,T+3n+4) (n=2..4), 189 (n=5), 270 (n=6), 430 (n=7), (2^⌊n/2⌋+2)(2^(⌊(n+1)/2⌋+1)+8) (n≥8) cells | proved | linear: worst 9 (n=1), K (n≥2) commands <= 3T+5n+5: cells on the longest path | T log T: at most (n-1)T+2(R+C)-11+bl(width-1)+bl(height-1)+2n+6+bl(2n-1) from n=8, an R-by-C plane; table/index cells (exact≤6) |
| Turing Code | parameterized lookup | every input is a 1 or 2 cell on the tape; R erases the leftmost unread one and K or D sweeps the table with its bit, decoding each cell's block or keeping the rows at even or odd live places, so one row is left for C to print | linear: worst S. S prices the best packed depth on a uniform block alphabet (exact≤19) | proved | linear: worst E steps. E counts table and input cells crossed by each sweep | linear: worst W bits. W prices the widest live tape, head and state |
| Unary | tree, cap | complemented-byte decision tree; constants decrement the final byte before a fixed loop; projections and conjunction guards avoid flags | 2**T: worst U characters among admitted tables at n=1..9. Covering every table requires at least 2**T - 1 characters in the worst case | lower bound | poly n: worst max(n, min(n + 4, 8)) commands past n = 2: at most nine commands, the last ] never run | poly n: worst bits past n=1: tape and cursor peaks among admitted nine-command shapes |
| Underload | parameterized tree | equal-width input programs leave one selector apiece; dense tables take a drop list whose selectors double into r drops over the essential inputs, an entry holding one answer or the code of four; in the promise tree each node stores both branches as strings and the selector evaluates exactly one, while a constant leaf discards unused selectors except in named AND/OR and threshold-2 tails; a repeated subtree is pushed once and carried above the next selector, and the plain tree stays a candidate | linear: worst 19 (n=1), 31 (n=2), 53 (n=3), 89 (n=4), 129 (n=5), 5T/4+n²+2n+56 (n≥6) characters | proved | linear: worst 3T+n²+2n+3 (n=3..7), 453 (n=8), 3T/4+n²-n+69 (n≥9) commands | linear: worst P bits. P counts splice, stack and cursor peaks |
| Unlambda | tree | each half is a `d` promise, forced by the `?` test that selects it, since an argument spelled inline would be evaluated before the application; the shipped node instead returns `s` over its selected promises, so a repeated subtree bound once as a promise reaches every half below, and the plain tree stays a candidate; dense tables ship a flat list of one-character row pairs, indexed by doubling | linear: worst 24 (n=1), 62 (n=2), T+35n-2 (n≥3) characters | proved | linear: worst E steps. E counts the longest feasible continuation | linear: worst C*(32n+17)+W+R*(48P-96n-215)+F*max(216T+553,2473)+min(1,C+R+F)*bl(n) |
| Unsquare | linear lookup | the first (n-3)//2 essential reads branch on a half of the table, each branch pushes one O/I per row, reversed, and the remaining reads pop their bit's weight in cells off the top of it | linear: worst T+T/2^max(0,⌊(n-3)/2⌋)+16·2^max(0,⌊(n-3)/2⌋)+10(n-max(0,⌊(n-3)/2⌋))+10 characters | proved | sqrt T: worst max(4T/2^max(0,⌊(n-3)/2⌋)+79n+3max(0,⌊(n-3)/2⌋)+26,E) commands past n=7: 12- or 14-cell loops, E a shared run | linear: worst max(25,W) (n=1), max(31,W) (n=2), max(37,W) (n=3), max(48,W) (n=4), max(53,W) (n=5), max(71,W) (n=6), max(82,W) (n=7), max(2^(n-floor((n-3)/2))+n-floor((n-3)/2)+8+(floor((n-3)/2)+2)n+2(n%2)+2bl(n),W) (n≥8) bits; W shared |
| Vertical bar | parameterized lookup | the table's complement is written one cell an index below the inputs' start; each input of weight w writes its bit and, on a 1, detours through the second row to move the pointer w cells down; the last ? reads the complement and enters a loop that writes the answer back and stands still | linear: worst 4T+16n+14 | proved | linear: worst 5T+18n+15 | linear: worst T+bl(T)+bl(2T+8n+7)+6 |
| Very logical esolang | tree | a repeated subtree is bound once at its immediate dominator; the basis has no K, so the ? that drops a branch drops its copy. A [stored lookup](very-logical-esolang-lookup.md) packs each half of its entries into a closure a level and reads between them; a lookup's E and every V walk all rows | linear: worst 4T-1 (n=1..7), 699 (n=8), T+N+283 (n≥9) characters: the plain tree, then the lookup | proved | linear: worst 3 (n=1), E (n≥2) rewrites | linear: worst 34 (n=1), V (n≥2) bits |
| Vines | parameterized lookup | writer vines climb the table in paired columns and write F to each 1 row's cell; the inputs, seeds 0 or F, shift to their bit of the cell address, fold into hex digits by NOR merges and NOTs, and nudge the reader's pointer one digit each; the reader blooms its cell and writes it to the last cell, where the halt's plane dump shows it | linear: at most characters: OR's layout (exact≤4) | proved | linear: at most G*H: G generations (2 through n=3, then 3) of H lines (exact≤4) | linear: at most 6T+128ceil((T+2)/64)+2K+V+bl(H-2)+2: two planes, K chunk indices, V vine bits (exact≤4) |
| Whitespace | linear lookup | inputs build 2**index; dividing one packed literal exposes its answer bit A complemented input multiplies by 2-x instead of 1+x. | linear: worst 58 (n=1), T+4n+70 (n≥2) characters, one literal and shared step | proved | poly n: worst 14 (n=1), 12n+7 (n=2..6), K+11n-11 (n≥7) commands, calls never nest | linear: worst 14 (n=1), 5T-3+bl(n+17)+bl(n+2)+bl(2n) (n=2..6), 5T-2+2*bl(L)+bl(2n) (n=7), 1295 (n=8), 5T-2+2*bl(L)+bl(2n) (n≥9) bits, stack, heap and cursors |
| Would you rather read IRC logs while dying in a trench or die in a trench while reading IRC logs? | linear lookup | each input that reads 1 resumes layer 1 for its weight in `^`, so layer 1 stops on the row's entry for `!` to push; the table is one line layer 0 runs as junk pushes or, in fewer cells, rows that layer 0's code winds around | linear: worst 10 (n=1), 2T+5n+1 (n=2..5), (2^J+2)*C (n≥6) cells | proved | sqrt T: worst 10 (n=1), 2T+5n+1 (n=2..5), E (n≥6) commands | poly n: at most 17 (n=1), T+2n+8+bl(2T+5n)+bl(n) (n=2..5), W (n≥6) bits (exact≤5) |
| Yayimhere-like esolang II | tree | a positive Church numeral swaps the selected continuation into head position; its sibling remains as an argument. The output leaf places unused arguments after Church 257. A nonconstant symmetric table from two inputs uses a [list indexed by set-bit count](yayimhere-profile.md); from three inputs a shorter [pair tree](yayimhere-profile.md#pair-tree) ships instead, from six with leaves that code two or four rows | linear: worst 691 (n=1), 1125 (n=2), 6T+26bl(n)+50bit_count(n)+1003 (n=3..5), 3T+26bl(n-1)+50bit_count(n-1)+1165 (n=6..8), 2T+26bl(n-2)+50bit_count(n-2)+1475 (n≥9) characters | proved | poly n: worst 15382 (n=1), 16209 (n=2), 15149+553n+24bl(n)+80bit_count(n) (n=3..5), 15633+553(n-1)+24bl(n-1)+80bit_count(n-1) (n=6..7), 17180+553(n-2)+24bl(n-2)+80bit_count(n-2) (n≥8) steps | poly n: at most 240169 (n=1), 259568 (n=2), 270927 (n=3), P (n≥4) bits. Selected tree, list or pair tree (exact≤3) |

Symbols the formula cells use:

- **///:** C = counted flag; D = decoder flag; S = table size; P = ignore preamble; X = ignored inputs; M = macro flag; K = macro sweep count.
- **1 + i:** E = a program's longest run; W = a straight-line program's most stack, frame and cursor bits, or a word lookup's bound; K = min(n-1,bl(n)+3) suffix bits; B = 2^(n-K) words.
- **1-866-025-4037:** K = the program's worst rewrites, walked over its states between reads, or 0 for a tree of bare bits; W = 8 bits an atom of the program's largest expression, plus 2bl(n), or 0 for such a tree.
- **3x:** K = a pair lookup's characters beside its entries; R = commands its block discards repeat.
- **6-5:** F = the largest shared tree; M = a marked walk's characters beside its stored pairs.
- **B-tapemark:** W = program grid, marks on the second grid, positions and input cursor.
- **Backstroke:** W = [tape ID bound](backstroke-workspace.md).
- **Bifunge:** E = longest path on the loop-less playfield DAG.
- **Bitdeque:** F = [uniform suffix-word price](bitdeque-size.md); V = peak written workspace.
- **bit~:** G = groups of pairs a mark heads in each half of the table, 0 for none; D = characters that runs to marks save over spelled strides; M = commands the all-zero row spends on groups.
- **Bleh:** P = [packed source length](bleh-size.md); K = answers one literal spans, at most 64n.
- **Boolfuck:** B = max(0, ⌊(n−3)/2⌋) branched and M = n−B walked inputs of a full [lookup](boolfuck-size.md).
- **brainfuck:** F = the [longest lookup or small program](brainfuck-size.md); E = the slowest [lookup step bound](brainfuck-size.md#execution-and-workspace); V = the larger lookup tape bound in bits; P = the larger lookup reach in cells.
- **BrainIf:** F = [full suffix-word layout](brainif-banks.md); E = longest DAG or bank path; V = three cells and the full bank cursor.
- **Bruijndejx:** K = a listed program's most transitions, walked over its states between reads.
- **Circlefuck:** B = sum of initial tape-byte bit widths; R = initial tape cells; D = reader, digit and print code plus block padding.
- **Container:** P = [packed word and decoder price](container-size.md); E = scheduled exit tick; W = container and exit-code peaks.
- **CreativeScript v2:** R = 18q+floor((r+2[r>=86]+2[r>=106])/11), digits(2^T-1)-3 = 192q+r: the most lines a shipped fold adds.
- **Decleq:** D = exact diagram or packed lookup size ([derivation](decleq-size.md)); W = peak written bits.
- **Eval:** D = characters that drop the table's halves, through strings that run repeatedly; R = commands that drop the halves, counting every string run; W = the active-stack bit and the peaks of both stacks and of the call frames.
- **Forbin:** P = [mask dictionary, register and argument price](forbin-size.md); E = longest literal or mask route; W = live locals, frame and input counters.
- **Hot:** K = a shared or lookup program's worst rewrites, walked over its states between reads; W = 8 bits an atom of a shared or lookup program's largest expression, plus 3 + bl(n); U = max over D of min(10T-7-6D, the shared route's ceiling over D-defect width profiles).
- **IEBEL:** F = [full word-bank price](iebel-size.md); E = longest run; V = written workspace.
- **im a queue:** G = 2^⌊(n-1)/2⌋ rows of W = T/G entries; S = the worst source's characters; D = the most removals of a split of at most S characters; Q = the most queued bits of such a split.
- **INTERCAL:** S = emitted DO/PLEASE statements, including GIVE UP, independent of wrapping.
- **Kiss:** P = finite workspace maximum over trees, shared levels and profile lists; W = 8 bits an atom of a shared-subtable or lookup program's worst row, plus 1 + 2bl(n); K = a shared-subtable or lookup program's worst rewrites, its longest path through the subtables or rows.
- **LaserFuck:** A = maximum grid area at the [tree/lookup crossing](laserfuck-race.md); E = dearest tree leaf (at most 296n+682+rows), 4T+57n+8 or the chunk grid's [crossing](laserfuck-race.md#a-chunk-a-row); W = peak written bits.
- **Malbolge:** K = the sum of peak register, memory, halt and input-cursor widths for constant one; M = the maximum commands across tables and rows; R = the last source cell: two past the last table, or at n=7..9 the last stub.
- **Monotonic Boolfuck:** V = [counted tape and control peaks](monotonic-boolfuck-workspace.md); E and W = [shared tape bounds](monotonic-boolfuck-workspace.md#shared-tape-bands); Z = smallest zero count where the max tree reaches the raced length; H = 20*2^(n-K)+2^(K+1)+n+12K-9 for K = floor((n+4)/2) suffix bits.
- **Nandypants:** F = [full word-bank price](nandypants-size.md); E = longest run; V = written workspace.
- **Nybbleist:** J and H = inputs that name a block and the block's pushes, at the fewest characters; K = characters that read inputs, label blocks and select the last answer.
- **oBrainfuck:** F = the shorter [lookup size bound](brainfuck-size.md#obrainfuck); E = the slower [lookup step bound](brainfuck-size.md#execution-and-workspace); V = the larger lookup tape bound in bits; P = the larger lookup reach in cells.
- **Qrain:** F = exact character count from the [word layout](qrain-size.md).
- **REFRACTRAN:** S = [priced bank or diagram](refractran-size.md).
- **ROTfuck:** E = selected rotation and layout command bound, including raw digit walks, paired-cell guards and comment or constant loop allowances.
- **S*bleq:** A = full-support lookup size.
- **Shakespeare:** C = written play commands; P = passes each loop makes after its first; H = bits of the words on the stack; W = bits of the cast, stage, cursors and flag at their widest.
- **Smallfuck:** F = the [worst word lookup or small tree](smallfuck-size.md).
- **Subleq:** B = program image bits; P = cursor ceiling; G = memory growth outside the packed decoder; K = packed flag; M = essential inputs; I = ignored last read flag; D = chunk-pointer growth; A = offset-copy width in workspace, full-support lookup size in scaling.
- **Thue:** E = rewrites that expand the stored table's packed symbols.
- **Unlambda:** P = the program's leaves, each k and s counted twice ([why it is linear](unlambda-workspace.md)).
- **Very logical esolang:** E = C + G + I + L + 2W + n + 2skip + 1; V = 8P + 2bl(n) + skip bits, P the most live atoms over every row; N = the lookup's numeral n: shortest from I and W B by successor, product, power.
- **Whitespace:** K = parsed program instructions.
- **Would you rather read IRC logs while dying in a trench or die in a trench while reading IRC logs?:** J and C = row inputs and columns of the smallest box the code winds around; E = a program's longest run: its length, or a wound path's cells plus 3; W = a program's peak stack, layer states and cursor.
- **Yayimhere-like esolang II:** P = [workspace maximum by arity](yayimhere-profile.md#workspace).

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

- Unary's complemented-byte tree is finite at every arity. Removing the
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

Accordingly, this ledger records 102 theoretical totality arguments and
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
  DAG competes with the [suffix-word layout](brainif-banks.md) from eight inputs;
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
`T**(2/3)` blocks, open against `sqrt T`. Clockwise and Tubes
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

Every language has a proof of its class: 89 are
[Turing complete](turing-completeness.md), each with a compiler that runs, and 17 are
[weaker](weaker-classes.md). For those [halting costs](halting-cost.md) from logarithmic to
exponential memory: it is EXPSPACE-complete for Decleq and Vines and PSPACE-complete for
Flipscript and Smallfuck. [76 of the 89](efficiency.md) run Turing machines with a polynomial slowdown, and
[four need only one number](fewest-resources.md).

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
- kxgxyo is [Turing complete](turing-completeness.md#kxgxyo), which its page says is not
  established.
- Qrain needs [one cell](turing-completeness.md#qrain) for that, which answers its
  page's question.
- Globe runs Turing machines [with a logarithmic slowdown](globe-turing.md), which
  its page conjectures.
- Lorry runs Turing machines [with a polynomial slowdown](lorry-turing.md).
- Circuit Diagram's halting is [decidable and ignores the
  input](circuit-diagram-halting.md) under this package's reading, in which
  functions do not recurse. Without functions a run halts within one generation more than it has
  wirings, or never.
- COD's halting problem is [decidable](cod-halting-decidable.md) under this
  package's reading, in which cods that meet raise: each cod is a one-counter
  machine. [Its class](weaker-classes.md#cod) depends on the input: exactly
  finite-state on bits, and more than a one-stack machine in part on large numbers.
  It tells any semilinear relation of two numbers. Of three it tells those whose
  boundaries, for each residue of the first, fit one of three families: not `z = x + y` or `z = |x - y|`.
  Whether some input makes a program halt is [undecidable](cod-emptiness-undecidable.md).
- Clockwise is [weaker than a one-counter machine](weaker-classes.md#clockwise), which
  its page calls it. BFStack, Bifunge and Minsky Swap are as strong as their pages
  say.
- Backstroke has a [finite set of instructions](backstroke-open-problems.md) that is
  Turing complete, which its page asks for. Its other open problem, the longest run in
  a program without blanks around it, is 33 steps for five instructions.
- StackFlow is Turing complete with [three stacks](stackflow-stacks.md) and
  finite-state with two, which its page asks. If rules may push anywhere, two can
  grow, but [whether they halt is decidable](stackflow-stacks.md#halting-is-decidable).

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
