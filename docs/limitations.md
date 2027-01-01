# Limitations

Known limits, by question. Find your language by name: each language's facts
sit in bullets that start with its name.

| You want to know | Go to |
| --- | --- |
| How an interpreter treats input, errors and I/O | [Interpreter conventions](#interpreter-conventions) |
| Why a language differs from its wiki page | [Specification decisions](#specification-decisions) |
| Why a generator stops at some number of inputs | [Largest input counts](#largest-input-counts) |
| How big a generated program gets | [Scaling](#scaling) and [Source-count bound](#source-count-bound) |
| Why a language is (not) in the collection | [Curation](#curation) |
| Which languages use images as source | [Image-based languages](#image-based-languages) |

The measurement screens and profilers were removed once their
findings were recorded here. Numbers attributed to them are evidence, not a
command to rerun.

## Interpreter conventions

Unless a language says otherwise:

- Empty input is a no-op, except where a language requires a seed or grid.
- Exhausted input raises `EOFError`; malformed programs raise `ValueError`;
  runtime failure raises `HaltError`.
- Character input consumes Unicode characters, including newlines. Integer
  input consumes whitespace-delimited signed decimal tokens.
- Source read as lines (a grid's rows, a statement or rule a line) splits
  at LF, CRLF and a lone CR, and nowhere else: a vertical tab, form feed,
  NEL or U+2028 is an ordinary character of its line, whatever
  `str.splitlines` says. One final terminator ends the last line rather
  than starting an empty one, so `a\n` is one line and `a\n\n` two, unless
  the page makes that line count: Chicken's "trailing newlines are
  significant, as an empty line will produce a 0 opcode". One module does
  the split (`runtime/_lines.py`). A page that defines the program as a
  string of commands defines no lines, so a line end there is a character
  like any other: Lorry's "any finite string consisting of the
  characters `> < + - [ ]`".
- Explicit frame stacks are uncapped.
- A comment takes no step. Where a language ignores a character (a comment,
  whitespace between commands, a `{...}` block, or any character outside its
  commands), the instruction pointer passes it with the command before, so
  a step is one command and a comment changes neither the output nor the
  step count. The pointer still names a source position. A character whose
  page gives it a turn (a grid cell the pointer crosses, Pilas's interleaved
  lines) or makes it data (Combientièm's "a step removes the continuation's
  first character", which its page defines as the step) is not a comment.
- A language with no output prints its whole final state at the halt (a
  tape as every cell in order with the pointer marked), never one chosen
  cell, register or pointer cell. Its `answer_pattern` locates the answer in
  that dump. The answer is read from the whole output: a pattern matches
  it from start to end, and with no pattern the output is exactly one answer
  value, so any text around the answer reads as no answer. A page-defined output is not a dump: Lorry prints "the (first
  few) final values of the depots, excluding depot 0". A result that is the
  whole state is one: in Stisp, "When the call stack is empty, execution is
  complete, and the result of the execution is the current expression."
- An answer prints with no whitespace around it unless the page's output
  instruction adds it: Befunge prints a computed bit with `,` of 48 plus the
  bit, not with `.`, "print a number and a space".
- A printed answer's two values (the whole token `answer_pattern` captures,
  in output and dump modes) are the same width, with no exceptions, so the
  output's shape never reveals the answer, as with the setters. So are the
  two final outputs around them, the whole dump or printed text: a wider one
  names the answer. A `final_dumps` record exempts the text around the answer.
  Termination mode prints nothing, so it has no shape: Unary, and Cyclic
  tag, Bitwise Cyclic Tag and im a queue, whose data is empty at every halt.
- A printed answer is one fixed pair for the language: the token
  `answer_pattern` captures is one of the same two values for every input and
  every input count, and the pattern has no optional part around it, so
  neither the row nor n changes how the answer is written. Sonata writes `=` before the answer at every
  n: at n=1 no bare answer can negate, since the input `1` would have to be
  rewritten and yet be the answer `1` for the input `0`.
- Two final outputs: the final output (dump or printed text) for each
  answer is one fixed value for the language, the same on every row of every
  table at every n, so the language has exactly two final outputs. Everything
  but the answer ends the same on every row, so a program cleans up to one
  fixed final state before it halts. A language whose page state forces the
  output to vary between programs records the proof in its `language.toml`
  (`[answer_shape] dumps_vary_with_n`) and steps down: everything in the
  final output but the answer is blank (zeros, or the page's empty cell),
  fixed parts such as a direction or a pointer's label are fixed, and the
  output's extent is a stated function of the program, so the row changes
  only the answer. The record `[answer_shape] dumps_extent` states the whole
  output as a template: `{answer}` is the answer, `{count:text}` repeats
  `text` (fields may nest, so a grid is rows of cells) count times, with count an expression in `n` and `length` (the
  program's source length) using integers, `+ - * // %`, `max`, `min` and
  `**`, whose exponent is over `n` alone and whose power is at most 2^20;
  `{*:text}` repeats `text` any number of times, for a blank extent that
  depends on the construction a table takes rather than on `n` or `length`
  (docs/io.md marks such an extent as stated only up to the count of blank
  repeats); `{{` and `}}` are braces, the rest is literal. Only a proof that the
  outputs cannot be stated so exempts a language entirely:
  `[answer_shape] final_dumps` where even one program cannot end in two
  outputs (a reversible run is injective on states, so it cannot map the
  2^n inputs to two final states), else `[answer_shape] dumps_vary_within_n`.
- Minimal answers: the answer pair is the shortest equal-width pair the
  page's output can print, counting only state the program needs for its
  computation: a cell planted only so the page prints a shorter answer does
  not count. Turing Code's tape "with leading and trailing zeros removed"
  and Caballo's stack, where "any zeros at the bottom of the stack
  disappear", keep `[1]`/`[2]` rather than a 0 held up by a sentinel
  (`[3,0,0,1,3]`, `[0,1]`). A value wider than one character records why no
  shorter pair works (`[answer_shape] answer_width`).
- Answer tiebreak: among the pairs of that least width, the one closest to
  0/1 -- 0/1 itself where the page's output can print it, else the smallest
  values, the false answer the smaller (`[1]`/`[2]`, `I`/`V`), so the answer
  reads as the bit; negate in code, never in the reading. Values that are page
  symbols (Backstroke's instructions `[(0) 1]`/`[0 (1)]`) stay as the page
  writes them; a page that draws a value only in an image has no symbol for
  it, and the value prints as stored (A Painter Ant's cells, `0`/`1`). Any pair but 0/1 records why
  each smaller pair fails, or for symbols which one is true and why
  (`[answer_shape] answer_pair`).
  `tests/api/test_answer_shape.py` runs every row of every program at
  n <= 3 and of the twelve benchmark tables at n = 5, and every row of a
  fixed table set at n = 1-8 (eight sampled rows a table past 5) for one output per answer (under
  `dumps_vary_with_n`, each row's output equal to its `dumps_extent`), and
  requires each record exactly where its rule fails.
- A generated program reads its bits through the page's input wherever the
  page defines an input that can carry them, and prints its answer through
  the page's output where that can carry `0` and `1` within the caps. "Defines"
  means the page gives the instruction or value as the program's input; an
  extension the page only names does not count, even if the interpreter
  implements it. Each bit is written in the page's notation for 0 and 1: the
  characters `0`/`1` for character or numeral input, INTERCAL's `ZERO`/`ONE`
  for its spelt digits. A page allowing only one read gets the bits packed in
  that value in the notation the language reads it in: decimal digits in
  order, behind a fixed leading `1` where the page's range needs it (1,0,1 is
  `1101`), where the language does arithmetic on digits; prime exponents
  where it reads exponents. A template with 0/1 setters is only for where
  no page input can carry the bits, and a halt dump only where no page output
  can. The I/O route is never a size choice. Inputs are separated, not
  terminated: no blank after the last input unless the page's reader needs it
  (`encode_inputs` writes `1\n0\n1` a line a bit, `101` for a character
  stream). A line reader needs it to end a framed record before the next
  one (`frame_stdin`), and an empty last line or one ending in CR. An answer prints with no whitespace around it unless the page's
  output instruction adds it. Verdicts:
  - Globe's reader needs a byte after the last input: `?` skips the next
    "n uses of the ? command" and swaps the 0 and 1 replacements only "if
    the read did not fail due to end-of-file", so a bit shows only through
    the read after it; the last one's is the trailing newline
    (`[stdin_framing] terminator`). Its inputs are a character stream, as
    nothing between them is needed; a count of the inputs left, n + 2 rules,
    finds the last, 11.4% longer on the 12 tables than a newline after each
    (8.3% on the random tables).
  - Tubes reads a character stream: its read skips input characters until a
    digit, so no separator is needed.
  - INTERCAL reads a line `ZERO` or `ONE` a bit with one `WRITE IN`: its
    page's input is "WRITE IN (input, using digits spelled out as words)".
    It prints I/V: its output is "READ OUT (output, in butchered Roman
    numerals)", and "binary I/O" is only named among "modern extensions".
    READ OUT writes no newline after the last value: the manual prints "one
    value per line" (4.4.13) and says nothing of a newline ending one.
  - Blindfolded Arithmetic reads its bits as the digits of its one input
    behind a leading 1 (1, 0, 1 is `1101`): "Execution takes one input
    argument, which must be a positive integer".
  - FRACTRAN and REFRACTRAN have no I/O; the starting value is the input,
    and each bit is a prime exponent in it, the notation the pages read
    ("if the input is 2^x 3^y", the multiplication example).
    Decimal digits would not do: a fraction sees only the exponents of its
    own primes, and 1101 = 3 * 367, so each row would need its own fraction,
    about 2^n (n + 3) characters (295,000 at n = 14 against 10,764).
  - Bitwise Cyclic Tag and Cyclic tag stay templates: their pages never call
    the starting value the input. BCT runs on an "Initial data-string"; a
    cyclic tag system's data-string "evolves from a specified initial string".
  - Unary reads with `,` but halts: printing `0`/`1` with `.` fits only the
    copy tables within the caps (`,.` is 108 zeros against 56,471 today).
    An exhaustive search of every balanced Brainfuck program with `,` and
    `.` (n=1 up to 9 commands, n=2 up to 8; 20-cell tape, 600-step cap; the
    positive controls `,.` and `,,.` found) printed nothing else.
  - Caballo, Turing Code and Lorry already print through their pages'
    output: Caballo's "randomly selected input stack is send to standard
    output", Turing Code's "After halting, the entire tape is printed", and
    Lorry's depot values.
  - Globe reads its input with `?`, which "reads one byte from input".
- The output-shape rules (equal answer width, one pair at every n, two
  final outputs, minimal answers, the pointer on the answer, the dump
  style) are contract: a generator that
  breaks one is fixed whatever it costs, with per-n costs in the commit
  message. The readability bar governs only optional layout choices.
- Generated source holds no control code but newline and tab (space is
  fine): no other C0 code, no DEL, no C1 control and no unassigned code point,
  in every layout, unless the language's page requires one (2027-01-01). None
  does: Taglate's seed line "can contain anything except newlines", which
  permits but does not require them, so its cells are printable characters of
  the same value mod 65536. `tests/generators/test_source_characters.py`
  checks every generator, default and `width=1`.
- A dump's format costs no program size, so readability decides it, in one
  style: one `<name>: <value>` line per part of the state, named in the
  page's own terms, in a fixed order: data structures first (tape, memory,
  stack, queue, deque, dictionary, grid; several in the order the page
  introduces them); then scalars, registers and counters numbered as the
  page numbers them (`Register 1: 0`, `Register 2: [1]`); then mode and
  flags (direction, `Mode:`). Labels are sentence case (`Tape:`, `Register 1:`):
  only the first word capitalized, values exactly as the page writes them.
  A dump ends without a newline after its last line (`dump_text`).
  Each label is the shortest page term that is still unambiguous: a symbol
  the page uses when it names the part (`Counter a`, `Register r`); else the
  head noun plus the page's index (`Memory 1`); several words only where
  the head noun alone would be ambiguous in that dump, with the reason in
  the interpreter's Decision. Sequences are space-separated in page order, and the
  cell under any pointer or head is marked in place with `[ ]`; a
  `Pointer <k>: <position>` line, right after its structure, appears only
  where brackets cannot show it (off the stored cells, or two pointers in
  one structure). Values are in the page's notation, and nothing is printed
  that is not state. The interpreter marks pointers and heads only, never "the
  answer" (the generator picks that cell). The answer is read by an anchored
  pattern on its capitalized label, and the width and one-pair rules still hold. A
  grid stays a grid under a `Grid:` label. Where a dump has a pointer or
  head, the program ends with it on the answer cell, so the bracketed cell
  is the answer. Pointer-on-answer binds data pointers and
  heads over stored state; an instruction pointer is still printed (the
  dump is the whole state) and still marked, but its end position is not
  bound. A format is kept when the page
  defines what the output is and its notation:
  - Lorry: "the (first few) final values of the depots, excluding depot 0".
  - Turing Code: "After halting, the entire tape is printed, with leading
    and trailing zeros (the number 0) removed."
  - Caballo: "a randomly selected input stack is send to standard output".
  - LaserFuck: "When the program ends, the value of all used cells are
    printed in decimal with line breaks".
  - Sonata: "its output is the final value of the string if the program
    halts".
  - FRACTRAN: "the final n becomes the output from the program".
  - Stisp: "the result of the execution is the current expression".

Exceptions and per-language notes:

- Unsquare's `i` pushes a digit's value, as the page's truth machine needs;
  a non-digit pushes its character code.
- Decleq uses Unicode character codes where input framing is unspecified;
  optional memory-mapped I/O is enabled.
- Forbin expression calls retain their documented host-recursion limit.

### Image-based languages

<!-- RASTER-SOURCES:START -->

Line and Piet carry a raster source: `generate` returns a
`ProgramArtifact` containing a `Raster`; `run` takes it or a PNG path
through the shared codec; `describe` reports `source_kind="raster"`.

<!-- RASTER-SOURCES:END -->

Text and image-based languages share the same VM and step rules.

- Line retains its graph for repeated generated rows; stepping parses pixels.
- Piet emits and executes pixels. Its packer tries up to 9 start-colour
  phases per lane (18 for duplicate lanes), averaging 1.9 tries on duplicates;
  no lane-level rule picks the phase: the winner is the least phase no
  aligned column forbids (n=2 `0110` and `1001` win phases 1 and 3 at lane 2
  of 6, the same end colour and direction). A spacer row needs no retry but
  costs 32-64% area.

## Source positions

VM instruction positions declare `ip_shape`: `offset`, `grid`, `line`, or
`opaque`. `tests/runtime/test_vm_protocol.py` checks every language and rejects
undeclared or misspelled values. Opaque positions have no source coordinate.

- Line extraction accepts anti-aliased PNGs only when strokes retain a
  connected dark core: the 3px scan fixture executes addition, and a
  one-third-pixel shift of a 1px stroke is rejected with 921 unaccounted
  pixels rather than silently changing the program.

## Boolean generators

### Input order

Every path reads all n inputs in order; an ignored input is read and
discarded, never left unread, and output follows the last read. Leaving a
trailing ignored input unread would make input consumption depend on the table. The measured savings were 9-29%
at n=7..8 across these generators:

- Unlambda was included in the trailing-input measurement.
- brainfuck was included in the trailing-input measurement.

Input reordering counts toward generation cost: at most four named candidates.
Generators may not search with
no fixed end or over programs, by BFS, DFS or otherwise; walking a fixed
structure is not a search ([Code shape](CONTRIBUTING.md#code-shape)). Test-only
oracles may search.

The removed screen script recorded permuted tables, not admissible reorders
under a fixed template and fill mapping.

- BrainIf must read in order.
- SLOW ACV MAMMALIAN must read in order.

### Parameterized generators

Parameterized generators embed each input exactly once. Every emitted
character is build work. The input text must have:

- one ordered, constant-width run per input;
- one uniform `(zero, one)` pair;
- no blank in a setter unless no blank-free pair exists in the page's notation;
- a minimal pair: no shorter equal-width pair in the page's notation works;
- among minimal pairs, the one closest to 0/1 where the slot is a number or a
  literal; command pairs are unranked. Never swap a pair: negate in code.

A setter with a blank, or wider than one character, records why in its
language.toml `[setters]`, with the proof; the width is the slot's fill, not the
span on which the two programs differ. A numeric pair other than 0/1 records
why in `[setters] closest` (Trill Gag, Minsky Swap's RMSN). These hold at every `width=` and under
`balance=True`.

The template constructor enforces the shape. `tests/proofs/test_conventions.py`
checks filled programs at n=2, 3, 5, and the setters over every width.

Add a relaxed-width option only if it produces a smaller, executed build.
A space option has no remaining use.

### Balanced layouts

A program's side is max(columns, 2 x rows). Two rules bound it:

- **Width:** the side is within 5% of the best that default output or any
  `width=` gives (`test_balance_remaining.py`). Markont and Turing Code ignore
  `width=`, so only their default output is compared.
- **Readability:** a layout may cost size to be read if no line break splits a
  statement (an order, a rule, an assignment; long lists may wrap) and the
  median program's side grows at most 10% over the plain wrap. The median,
  since one added row is 11% of the smallest program.

The second was set 2026-12-23, after measuring the block layouts of Markont
(median 6.2%, worst 18.8%, 83 tables at n=1..9) and Turing Code (7.7%, 21.4%, 86
tables at n=1..10), which pass. Forbin's (18.8%, 45.8%, 92 tables at n=2..9) does
not, so its balanced output stays a plain wrap. SendStuff's lines broken between
statements pass (9.1%, 58.3%, 92 tables at n=1..12) but fail the width rule (20
against 18 on XOR), and one block a line costs 28.6%, so it stays plain too. No test checks it: measure a new
layout before shipping it.

### Optimizations not shipped

The [optimization criteria](CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping)
govern these experiments. Circuit Diagram's four reorder candidates saved
8.48% of area at n=7, and its smaller-area balance layout took 524 s at
n=14. FRACTRAN's literal guards saved 6.8% at n=14 and fell back to integer
scans when their factors outgrew the prime index. Forbin and EGL saved a
declining share because they trimmed fixed setup. Cyclic tag's padded blocks
(retired 2026-12-27 for Bitwise Cyclic Tag's modular blocks, which need no pads)
ran in about `T**(2/3)` steps against a `sqrt T` locality floor; splitting at
`a = n/2` ran in `O(sqrt T)` but cost 25,441 characters against 18,577 at
n = 14 (2026-11-28). The pads cost about `D**2/2` in any one-marker layout
(each block's read is delayed by its index, so the `D` pads differ). Clockwise and Back also ship linear steps
against their [`sqrt T` floors](proofs/index.md#execution-locality).
Clockwise reaches `sqrt T` by stacking 2^k flat lookups of the low inputs
under a flat lookup of the high k that walks to one: 2,948 worst steps at
n = 12 against 28,752, but 4.3x the area (195,278 cells against 45,232,
47.7 an entry against 11.0): each flat band repeats its doubling gadgets
and the wires leave an empty column block, and four-lane bands cannot be
stacked, since their column 0 carries the lane merges
(notes/clockwise-sqrt, 2026-12-19). Tubes runs a random table in
`O(sqrt T)` since its table is junctions in the code (2026-12-25); a row
lookup its weights shorten to `T/8` entries still wins on area and is linear.
Of the jump and random-access
generators, Whitespace moved to `poly n` steps; 1 + i, Subleq, S*bleq,
3x, 6-5, FALSE, Shakespeare, Pilas, Markont, Monotonic Boolfuck and Decleq
keep `O(T/n)` or `O(T)` steps to keep their sharing or compression.

Malbolge's cheapest closed-form navigation needs 11,364 commands at n = 1
against a breadth-first search's 3,539 plus 1,531 slack, the gap in the label
phase (2026-10-21). At
seventeen a per-trit symbolic planner works (8,366 against static taint's
8,608) but saves no characters. Line's per-operation outline packing
lost to box packing at n = 8 (0.86x), limited by the greedy pair choice
per fork (2026-12-12). Clockwise's descent through the countdown cut area
1.4% and 0.7% at n = 7 and 8 (b0645b386, reverted). Unlambda's last-input echo saved 8.3% and
8.9% at n = 7 and 8 and nothing after the `K^j` selector (7b5d74ae8).
cheeseburger's index waiting in cell 48 for weights under 5, `~0 1` and an
increment of cell 48 or 49 a unit (5 + 4w characters against 10 + 3w), shortens
programs to 0.973 over the 12 tables and 0.983 on random tables at n=8 (2026-12-26).
SLOW ACV MAMMALIAN's three-jump dispatch from ten to twelve inputs (0.83 at
n=12 random, 0.90 at n=10) was dropped on 2026-12-30. Its searched constants
placed landings for one LEAPFROG reading only.
CreativeScript v2 takes a number only in decimal and has no operator that both
squares and doubles. One-letter names and `2 - x` for `1 + x`, which needs no 1,
come to 0.93 of the size on random tables at n = 8, 0.95 at n = 10, 0.98 at
n = 12 and 0.99 at n = 14; an input takes three operations (2026-12-25).
_@/"'s three-row tile, four columns for eight cells, saved 9.0% at n = 5
and 6 but 6.4% and 4.3% at n = 7 and 8, and a 16-cell tile does not exist
within 8 rows, 8 columns and 14-step paths (notes/leads-20261220c, 2026-12-20).
A cell of two rows, the last input carried beside it and its negation found
back at the digits, takes 12 rows: 0.636 of the 16-row table on random n = 12,
but the shipped letter for four rows is 0.769 of that (2026-12-25).
REFRACTRAN cannot take FRACTRAN's packed bank: its fractions are decimal
integer pairs, so the bank's `3^w/5^k` exponents are spelled out
(2026-12-16). Its own bank spells an address as a product of input primes,
and what two rows answer as one of three primes or none (2026-12-25).
Backstroke's two block regions
cannot both shrink to L cells: with two bijections every column's parity
over a block's rows is fixed, so only the 1/L of blocks whose rows XOR to
0 fit (exhaustive at w = 2: 64 of 256); one spare cell frees the parity
and ships; trading a false of D2 for D1's odd cell instead saves 2.6% at
n=12 (2026-12-25). Its first-input table cannot drain
once: an input runs or skips only the instruction after it, so x1's router
pair sits beside it, and the one that runs carries the answer past every
later input and its nop, one index a cell (`[1 23 (0) 2 .. 22]` at
n = 8, 255 chars against 199 for the last input). A relay costs more
than an index (2026-12-22). A COD leaf whose answer is the
bit it reads (`01`) still needs its split: an eastbound wire cod sends a
copy up every arm it passes (the T `+` rule), so each arm needs a U-trap,
and a trap's exit valve passes only 0, so one arm cannot carry two
answers (2026-12-18). Qrain's lookup word holds two rows a cell and no empty
cells since 2026-12-25: written last row first and read from its right end,
each read stands on a cell no read used. Vines spent a `d`/`b` step a row and an
`@` a one, 1.5 cells a row and 68% of a random n=12 program (83% at n=14). Four rows
now take three cells, each a value, its flip by `o` or nothing, at 1.28 a row; with
the three reads, their look-up and digits kept in cells a random table is 0.916 of
the area at n=12 and 0.882 at n=14 (2026-12-25). A vine that writes four rows a
memory cell needs a column for its leaves: at least 1.35 cells a row, or 1.36 for two
vines sharing one.
Counting on the pointer's overflow (with 30 cells `^` appends mod 15)
answers a symmetric table of up to 14 inputs, majority in 566 characters at
n = 12 (`notes/vines-count/price.py`), but the page (rev. 203360) says "Going
too far along the memory plane will cause it to wrap around" only beside the
`b`/`d` buds, so the wrap on `^` is this interpreter's reading. A walk by a
machine of up to 15 states needs no such wrap; it is 0.942 over the 12 fixed tables
since the look-up shrank, under the bar, and is gone (2026-12-25).
Suffolk's n = 7, 8 are 42% and 34% input reads, 9% and 7% print: `!` adds at
most one, and a byte gives its bit only against a cell at 48, which the
write consumes, so each input costs 47-48 writes and the print 46. Its
pointer walks (1,063 of n = 8's 2,175 chars) are near optimal: cells
renumbered by use save 1.7% and 1.2% (2026-12-21).
Blindfolded Arithmetic takes an input's digit in three instructions, its
divisor in one, a square a place of its weight and a division. A divisor
`1 + bit * (Q - 1)` with Q squared an input saves under 3% over the 12
benchmark tables. Of a random n = 12 program 92% spells the table's integer, 6
characters a statement and 2.45 bits. Its four registers multiply as well as
add; keeping several numbers a step instead of one quotient gave 2.8 bits, but
that is a breadth-first search. A sparse table was shorter in windows of
powers of two (n = 12, one row in sixteen: 7,211 characters, now 10,781), 0.957
over the 12 tables if both raced (2026-12-25). A string that a loop writes does
not help: the pointers into it would be spelled in the same statements, at as
many bits.
Bitwise Cyclic Tag spends two characters a bit of a production, 85% of a
random n = 12 program. A table in the data costs less, 1.25 a row at best: a
1 there appends the production of its phase, so where it stands picks two
answers. Picking the row then takes a pass an input, and each input's phase is
one the table cannot use: priced, not built, at 1.11 of the size on random
n = 12 and 0.92 at n = 14, both too low as they leave some phases out
(2026-12-25).
A bit costs two characters in im a queue as well, 83% of a random n = 12
program. In both each character runs once a pass, so a shorter entry needs more
deletions: a deletion costs one character and two for the zero that reaches it,
and with a word of 0 to q bits behind each the best is 1.875 characters a row
(q = 6), 6%, before its decoder; what is not table is 15% (2026-12-25).
Boolfuck's table, `>` or `+>` an entry, takes 86% of a random n = 12 program at
1.5 characters a row. A sweep to the right cannot go below 1.44, and all programs of
up to 17 characters reach 1.675 times more tapes a character, so at best 1.34; the
other 960 characters are the branches and the walk. Both at their limits are 11%,
with no room for a decoder (2026-12-25).
Reading every input inverted by swapping the embed pair breaks the uniform
pair: the filler, not the program, does the NOT. It cut Emblema's AND
50.0% and 2D-Reverse's 34.4% at n = 8; both shipped and were reverted
(2026-12-22). A NOT inside the program is fine: Vines' `o`.
Where the language branches on one bit value only, that NOT costs what the
asymmetry saves. Minsky Swap's embed leaves a 0 input empty and a 1 as
`++`: one `~` jumps on a 0, a 1 needs two, so OR and threshold-2 pay a `~`
and a jump number an input over AND (109 against 81 chars at n = 8).  im a
queue's one conditional, `0x`, fires on a front 1, so an input can only add
on a 1 and a count of zeros (threshold-2's reversed word, 79 against 64 at
n = 8) has no reader; its complement half ships as the negated pick
(2026-12-22). BrainIf's NAND and NOR are OR plus the 758-char climb: on the all-ones row
every read leaves 49, and a cell reaches 48 only through 48 increments
guarded by 0..47, so any table answering 0 there pays it.
Byte-packed readers (Boolfuck, Monotonic Boolfuck, Nandypants) still read
the last input's seven padding bits: skipping them saves about 7 characters
a program but leaves an input byte half-consumed (ruled 2026-12-22).
Sonata's bare answers (f5794fe4c: 232 against 238 chars at n = 8, random
seed 1847) printed `=` at n=1 alone, two pairs; they went for the one-pair
rule (2026-12-29).

See the archived measurements for the other trials.

### Searches

Malbolge moves the data pointer by the shortest walk, jumping through cells
whose word is known.
The earlier routers and their fixed-probe lower bounds are
recorded in the history of this section.

The historical 420-cell routing graph admits an algebraic optimal first
step. Addresses and cell values are ten-trit words. Let `S` be word
successor, `R` rotate right, and `C` be crazy.
The term `T = (R ∘ S^19683)^10` increments each trit modulo three. With
`z = C(C(x,C(T(x),x)),C(x,x))`, each trit of `z` is zero, so `S^k(z)`
supplies word constants. The trit mask `I(x) = C(x,C(T²(x),T²(x)))`
indicates a zero trit. Boolean masks use `¬a = C(a,z)` and
`a ∧ b = I(C(a,T²(b)))`; OR follows by De Morgan. Applying `I` to
`x`, `T²(x)`, and `T(x)` gives the three digit indicators.
To assemble a trit from its disjoint 1 and 2 indicators `a,b`, use
`C(¬a,T²(¬b))`. Thus Boolean masks select whole words digit by digit.
Intersecting an indicator with a one-trit mask and OR-ing its rotations
broadcasts a digit test. Word equality and lexicographic trit comparison
then give the order and selection used below.

From the effective start, the two successors of `p` are `S(p)` and
`S(mem[p])`. An unknown word is encoded as 59,048, whose successor is
zero. Replace a walk at the ceiling boundary or a jump outside 1–419
with `p` itself. Every memory read is at the start or a composition of
these guarded moves. With sentinel cost 420, set `D₀(p)` to zero at the
target and 420 elsewhere. Set `Dₖ₊₁(p) = min(D₀(p), 1+Dₖ(walk(p)),
1+Dₖ(jump(p)))`. Induction gives the cheapest cost for at most `k`
moves. Removing cycles bounds a shortest route by 419 moves, so compare
`D₄₁₈` at the two first successors, choosing walk on ties below 420.
At the target no move is needed. Two sentinel costs mean unreachable.
The fixed recurrence expands into a term using only derived reads and
the operations above. It permits more reads than the historical
fixed-probe bound. The
[executable replay](../src/esolangs/languages/malbolge/tests/proof_navigation.py)
checks all 10,000 four-cell graph and endpoint combinations.

The label graph is a repair, not a search: each pointer cell in turn takes the
target that leaves the fewest answers missing, and 26 rounds close it. It can set
five cells aside for work; annealing found no cover with nine (2026-12-25).

### Largest input counts

`describe(language).generator_max_inputs` reports the three caps:

- Befunge supports all tables through thirteen inputs via a lookup of
  seven answers a cell in the 80×25 grid. Counting byte grids excludes some fourteen-input tables
  ([exceptions and walls](proofs/index.md#exceptions-and-walls)).
- Unary's current unrolled generator supports [at most nine inputs](#unary).
- Malbolge supports all tables through seventeen inputs. Through sixteen,
  positional addressing stores two answers per cell. At seventeen each
  15-bit prefix owns three bits in one word and one bit in a shared spill
  word. Counting source programs excludes some eighteen-input tables.
  [Construction and counting proof](proofs/index.md#malbolge-bound).

Earlier seventeen-input constructions:

- The address-independent window conflict graph has independence number
  8 and chromatic number 12. State conditioning can attain eight clean
  meanings per address with four interval states, at additional routing
  cost. The archived three-cell, seven-meaning build had room for 2.77
  cells per jump against a 2.99 lower bound on the reconstructed routing
  model. The original routing and integration records lack retained
  tooling, so the exact historical comparison remains unverified.
- Adjacent-cell, threaded, streaming, hub, membership, permutation and
  marching approaches hit reachability, layout or measured cost limits.
  Native marching controls establish finite instruction reuse. The
  word-mediated landing variant executes one case at 21 cells per
  deposited word. That variant required placement in the 9,897-cell complement.
- Native scratch controls include arithmetic halving (33 cases on one
  13,368-character program) and a shared two-word `crazy` fold (17 input
  pairs on one 4,428-character program). Mutants failed both controls.
  The reduced LAST-only layout was already 8,432 cells short before the
  remaining query and selector. Those controls tested individual operations.
- Without `i`/`j`, reset execution keeps `C == D`. A `p` gets its own
  instruction character, and the input pair (49, 48) is unreachable.
  That restricted machine cannot express NOT at any length.

See `a2373c8aa:docs/limitations.md` for the detailed Malbolge measurements,
counterexamples, and provenance under **Searches** and **Largest input
counts**. The older `scripts/malbolge17/` archive survives at `09ab2fad`
and `b42d79e` on the old module layout.

### Size lower bounds

See the [coverage proofs](proofs/index.md).

Counting gives a floor for every generator: the 2^T tables at n inputs need
distinct programs, so some table needs at least T/log2(A) symbols over the
A the generator emits. Worst random-table size over that floor, at n=16
or the largest n measured (2026-12-25, `notes/counting/gap_area.py`): Line
1,018 (n=14, area over 2 colours), SLOW ACV MAMMALIAN 27, Fish 1.03, Taglate 1.04,
Befunge 1.18 (n=12).

From above, an exhaustive search below the shipped length (89 tables at
n=1, 2 in 20 languages, every string over the generator's alphabet,
`notes/shortest/enumerate.py`) found shorter programs that read every
input before printing for 20. All are constant slack on a constant,
projection or ignored input: Very logical esolang 7 -> 3 and Hot 7 -> 1
at n=1, neither rule holding at n=2. Held and shipped: Circuit
Diagram's constants end the last port's row below three inputs (4n cells
against 3(n+1); by area, not the 2n+2 characters the search counted);
1 + i's ignored reads that open a body keep their value (`B$` -> `B`);
BFStack's reads below a
projection or constant stay (`,<` -> `,`; the search's "n<=3" was wrong).
The same keep-the-read rule then held for Quassaunt's opening reads; not Underload (every drop changed broke).
The search scored the last printed character, so 12 of its 65 hits print
a non-bit (`-1`, `10`, `01`).

### Scaling

Size is measured from rendered output, and correctness claims require running
the generated program. A generator guarantees its size class, not its
constant. The [optimization criteria](CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping)
cover constant-factor changes. Execution measurements exclude
loading and use the worst sampled parity row. A sub-10 ms run does not
establish an exponent. Every generator targets `O(T)` generation time
and emitted size; a gap closes only with an executed construction or a
language-wide lower bound, never with measured scaling. Two registry-wide
regressions stay: `tests/proofs/deep/linearity.py` for emitted size and
`tests/generators/test_generation_work.py` for generation work, counted as
lines run plus bytes allocated on one random table. A candidate that can
outgrow the table must stop at the size it has to beat.

A row's time should grow as its steps do, about 4x from 14 to 16 inputs;
on random tables only Line grows faster:

- Line's time is loading, 5x from 14 to 16 inputs. A 16-input drawing is
  205,762 by 314 pixels, loads and runs a row in 26 s and takes 1.5 GB.

- Circuit Diagram’s exact worst-case rectangle grows linearly in table length.
  Its area per entry tends to at most 0.41 cells, two per five-bit letter.
  [Proof](proofs/circuit-diagram-sharing.md#worst-rectangle)

- FRACTRAN races a shared decision diagram with a packed lookup. Both fit
  `Theta(T)` worst-case source. Each run uses `O(n)` commands and stores
  input factors, a row address and one word of answers.

#### Sharing repeated subtables

The canonical sharing rule applies unless a measurement or a construction
exemption covers it.
Piet strips have no jump to a shared subtable. Line's tree draws a repeated
subtable again: a drawing that joined them was larger than its lookup on each
of the 12 benchmark tables ([proof](proofs/line-sharing.md#equal-subtables)).
Circuit Diagram compares complete layouts by emitted area
([proof](proofs/circuit-diagram-sharing.md)).

Back has a construction exemption supported by its admission tests.
Boolfuck and ROTfuck use lookups without decision-tree nodes.

#### Ignored inputs and constants

`test_generator_shape_is_what_the_catalogue_says` checks folding on a
one-dependency table and removal of ignored inputs. The canonical catalogue
test checks the helpers and declared exceptions. Generators with
`constant_span_test` race a fold of a constant half, and many of a constant
quarter, shipping it where smaller. StackFlow, Trml, Turing
Code and A Painter Ant fold natively (`folding_constant_local`);
Lorry withdraws a run of rows that answer alike in one visit. Malbolge and
SLOW ACV MAMMALIAN do not fold; `folding_constant` in each `language.toml`
gives the measured reason.

#### Suffix banks

Each word defers its largest repeat in its own body. A bank block needs
a distinct unused flag at its depth or deeper because a shallower
ancestor may overwrite its own flag before dispatch.

#### Run time and memory

Execution counts exclude loading. The payload benchmark reports the
simultaneous peak of data, control, cursor and machine flags, with signed
integer widths and shared references charged each time. Python overhead,
static parser indexes and I/O state are excluded. Sparse store keys can
cost `T log T` bits. The [generator ledger](proofs/index.md#generator-ledger)
states each peak's growth class.

- Bleh's workspace is linear in T, since pending arguments hold the unread
  literals.
- B-tapemark's `T log T` workspace class is the model's floor, not the layout's: every mark
  is charged its coordinate widths, so any program of Ω(T) cells costs
  Ω(T log T) bits.
- INTERCAL's source is at most the packed-word price at every arity.
  [Proof](proofs/intercal-size.md)

The Malbolge suite executes boundary rows at every arity, all rows at ten,
and every 128th row at fifteen and sixteen in the weekly run. At seventeen,
the sparse suite executes packed programs.

Of the 74 non-`poly n` workspace rows in the
[generator ledger](proofs/index.md#generator-ledger) (`2D-Reverse`,
`B-tapemark`, `Bruijndejx`, `cheeseburger`, `Globe`, `Line`, `Markont`, `SendStuff` and
`Tubes` `T log T`, `A Painter Ant` `sqrt T`,
64 `linear`), 40 are forced by mutable
program/tape/grid state or string/term/queue rewriting (`///`,
`1-866-025-4037`, `2D-Reverse`, `A Painter Ant`, `artppeice`, `B-tapemark`,
`Backstroke`, `Bitwise Cyclic Tag`, `Bleh`, `brainfuck`, `Chicken`,
`Circlefuck`, `Circuit Diagram`, `Combientièm`, `Cyclic tag`,
`EGL`, `Globe`, `Hot`, `im a queue`, `Inject`, `Kiss`, `LaserFuck`,
`moar cheese :3`, `oBrainfuck`, `Piet`, `ROTfuck`, `S*bleq`, `Smallfuck`,
`Sonata`, `Subleq`, `Taglate`, `Thue`, `Trml`, `Tubes`, `Turing Code`,
`Underload`, `Unlambda`, `Vertical bar`, `Very logical esolang` and `Vines`), and the remaining 33 (`1 + i`, `3x`, `6-5`,
`Back`, `BFStack`, `Bifunge`, `Bitdeque`,
`Blindfolded Arithmetic`, `Boolfuck`, `Bruijndejx`, `Caballo`,
`cheeseburger`, `Container`, `CreativeScript v2`,
`Decleq`, `Eval`, `FALSE`, `Forbin`, `FRACTRAN`,
`IRC trench`, `Jumpless Language`, `Line`, `Markont`, `Monotonic Boolfuck`,
`Pilas`, `Quassaunt`, `SendStuff`, `Shakespeare`,
`SLOW ACV MAMMALIAN`, `StackFlow`, `Stisp`, `Unsquare`,
`Whitespace`) ship packed lookups or
shared routes over a larger `poly n` tree.

## Curation

<!-- COLLECTION-SIZE:START -->

The collection has 99 languages.

<!-- COLLECTION-SIZE:END -->

Its floor is 31. Deadfish, HQ9+ and Nope. are interpreter-only.

### How a language is admitted

Fame admits esoteric languages with at least 50 unique esolangs linking
pages. Resolve title redirects, exhaust `list=backlinks` continuations,
include redirect links across all namespaces, and deduplicate by page ID.
Pause at least three seconds between requests.

The cutoff is policy, not a measured popularity boundary: 60 from 2026-10-01,
lowered to 50 on 2026-10-28, where it admits every language in
[Morr's](https://blinry.org/esolangs/esolangs.pdf) and
[Kneusel's](https://nostarch.com/strange-code) selections. The page must describe an esolang: Forth (57)
and C++ draw backlinks as influences, and models with no syntax (Tag
system 54, Turing machine) are not languages.
Record resolved title, date and count; missing data means unassessed
(`unassessed = true`, which `finish` flags until the count is recorded). Low
backlinks count against only old languages; Wikipedia pageviews are not a
gate.

Below 50, a language is admitted only as a first implementation: at its
original admission (a removal later undone keeps the date), no outside
implementation exists. An outside implementation is posted publicly, as
source or a runnable link, and implements the page's semantics; one a
review shows misreads them does not count (ROTfuck's), one that only
crashes on large programs does (Polynomial's), and a translation scheme
written in prose does not (Stun Step's Talk-page mapping to Reversible
Brainfuck). Each package records the
date as `admitted` in `[curation]`, and a known outside implementation as
`outside_implementation`; `tests/api/test_interpreter_only_admissions.py` refuses a
member whose outside implementation predates its admission. A first
implementation also needs a generator: interpreter-only is the fame
route's alone. Its inputs must arrive as the Boolean contract's fixed
per-bit strings (Tamerlane's rewrites need driver-built queries). Binary
Minsky machine's only branch, a restart, never halts: each pass fails at
the same command with its registers doubled (all 5,005,084 restarting
programs to length 11).

A route admits a language only when its specification fixes the core
semantics. 3D Brainfuck was removed on 2026-10-06: its page never says how
a linear source places blocks in the grid or what the generation pointer
does, so its interpreter invented the core, the invented semantics the
大白话 deferral rules out. Transistor (2) was built and dropped on
2026-10-07 for the same reason: its page gives no grammar and no I/O, and
its one loop example calls an undefined `or`. A page that defers its core
to a general-purpose host (renamed Python, C++, Java, Lua, Batch or BASIC;
LOLScript, AggressionAplo) or to other languages' runtimes (Basilisk)
fixes nothing of its own and fails the same way (2026-11-18; no member is
affected).

A first implementation's generated answers may not depend on a reading
the page leaves open. Edge cases may be judgment calls: EOF, limits,
invalid input, the printing format of values and lexical matters. Any
other call is settled only by a verbatim page quote that states it or a
page example whose stated output the other reading fails; an inference,
however natural, is not a statement. Uniquely determined repairs count
as settled. A dialect settles a reading only if an author or a public
specification defines it; a dialect the repository defines does not, so
its generated programs must answer under every reading. The test is
executed: flip an unsettled call in the interpreter and run the generated
programs on every row through n = 3 plus sampled larger tables; a wrong answer or a
failed run removes the language. The 2026-11-30 audit removed 25:
AddSubJump, Aprknia,
ArrowQueue, Ascenic, Balik, Bytemap, Codesick, Crement, CV(N)(C),
Fackward, Flowchart, GridScript, Home Row, Movesum, NOR machine, NQ,
Object disoriented, Pd.NA, Pointless, Rubic, SStack, Streetcode, StrML,
Thing of Shock and thisthat. Fame admissions are exempt.

Nor does the first-implementation route admit a token substitution of a
parent: a fixed bijection between command tokens (whitespace
and comment conventions aside) under which every program behaves the same,
both ways. An implementation of the original plus the renaming already
implements it. Ook! (brainfuck) is the anchor and excludes Trivial
brainfuck substitution as a family. A 2026-10-29 screen of 13 nearest
pairs found none among collected languages, each refuted by a run
counterexample (S\*bleq reads 0 at EOF where Subleq raises; Piet++ has 32
commands to Piet's 17). Between two renamings the language with the older
page is the original, whichever was admitted first. Fame admissions are
never excluded. A parent, here and below, is a collected language or an
older page the candidate's page cites; neither depends on the order of
admission.

Nor does it admit a translation of a parent: each command of either is a
fixed expression in the other's commands, both ways, over the same data,
so every program behaves the same once translated. Token substitution is
the case of one command to one. The same data rules out re-encoding (brainfuck
into Boolfuck, a byte as eight bits, is not one); a translation is shown by
running each command's expression both ways, and without one the language is
not a translation. It removed Yayimhere-like esolang II on 2026-12-27: its
I/O "is exactly the same as Crazy J", and its basis and Crazy J's I and J
each express exactly the terms that keep every argument (bracket
abstraction over I, B, C and S, every compiled combinator reduced on
variables). It excludes YASL, Methylmercury, Helo PkmnQ and Psychologist
(Lazy K's I/O by reference; each basis builds S and K, Lazy K's builds
any) and My cat predicted a rain of ash and dust (the I/O of a member whose
page is 74 minutes older, and a complete basis, as that member's). No other member
is one: each member's cited pages and its family's collected languages were
read for a counterexample (notes/rejudge-derivative-20261227).

Nor does it admit a superset or subset of a parent: one
where every program of either behaves the same in the other, unchanged or
after renaming commands one to one. A subset already runs on its parent's
interpreter. A superset's only constraints on every algorithm are its
parent's, and inherited constraints do not count; this half needs a parent
that can compute every Boolean function (Deadfish cannot; its superset ΙΧΘΥΣ
gets its only branch by overflowing on purpose). A
translation of one command into several is not a renaming (Befinde spells
brainfuck's `+` as `*>&`). Fame admissions are exempt. The rule
removed Dimensional on 2026-12-27: brainfuck runs in it with `>` as `>0` and
`<` as `<0` (1,260 random programs, 0 differences). It excludes tag slop
(Bitwise Cyclic Tag with `0` as `;` and `1x` as `?1 x`), and 2bfuc,
Brainsmack, no fuck..., Brainfuck?, FastBrain, Brainfive and Brаinfuck
(brainfuck). No other member is one: 107 languages' XOR and OR programs run
in every member, and the renamed half read from each model; no member is a
superset or subset of a page it cites.

First implementations must have a semantic constraint of their own that changes
how any algorithm in the language is built, read from the page, not from this
repo's generator. Trace a worked example. Blindfolded Arithmetic qualifies
because its fixed cycle forces termination to be encoded as a zero divisor;
so do minimal models (IEBEL's one compare-load-or-jump instruction, Minsky
Swap's two counters, Kiss's combinators) and models without general control
or data (CreativeScript v2 has no jump, Forbin only bits). Conventional
variables, arithmetic and control flow fail however they are spelled:
Freestajlo's if/while stack, Grapheme's letter commands, BracketOnly's
bracket-counted calls. Control that can travel only through space is a
constraint of its own: where the pointer moves cell to cell and every branch
and loop is a path laid in a plane, with no jump by name, number or offset,
building an algorithm means routing it. Line qualifies so (brainfuck's tape,
its flowchart drawn as curves and junctions); Alight does not, because its
arithmetic and lists compute any table in a straight line that routes
nothing, and a plane inherited from a cited page is not the language's own.
Example size is not an admission threshold. This rule
applies retroactively and exempts fame admissions. This reading replaced a
generator-level one on 2026-12-03, readmitting IEBEL, Minsky Swap, Forbin and
CreativeScript v2.

Scaling removes: an uncapped generator whose `O(T)` generation time and
emitted size are neither proved nor ruled out by a language lower bound
takes its language with it (Unary keeps its on proved bounds;
Malbolge's cap leaves no asymptotic question). Adopted 2026-10-21;
Vandevelo was removed under it. It is the one ground that depends on the
repo's work.

The rules above govern membership. The `bf_derivative` field in
`[curation]` records the wiki category. A rule change lands with its
membership diff in one commit. See retired criteria and counterexamples in `a7b3f7abd:docs/limitations.md`.

### Removed languages

| Ground | Languages |
|---|---|
| route | Dig, 123, BF-PDA, BIO, Jaune, NoComment, Sophie, Funge-98, Emmental, Prelude, LOLCODE, Brainloller, Braincopter, Turing Paint, Befunk, Factor, Polynomial, Piet++, Tiangou, HuePrism |
| spec | ABCDirection, 3D Brainfuck, Transistor, Pinyin, Self-replicating marbles, Wirefunge, Gifunk, BitCode, PicCode, Minifuck, the Minecraft ports, AddSubJump, Aprknia, ArrowQueue, Ascenic, Balik, Bytemap, Codesick, Crement, CV(N)(C), Fackward, Flowchart, GridScript, Home Row, Movesum, NOR machine, NQ, Object disoriented, Pd.NA, Pointless, Rubic, SStack, Streetcode, StrML, Thing of Shock, thisthat, ZTOALC L, Collatz Multiverse, Smu, bit~; deferred: 大白话, BOOMOP, Semqain |
| conventional semantics | RAM0, BASICER, Between, SwitchCase, NB, Basicfuck, lol waht i cant edit talk pages, Help., DINAC, Qoibl, CARP, Packlang, Alight, Onecode (Fergusq), Freestajlo, Grapheme, Modulous, Parenthesys, HQ9+ with headers, BracketOnly, Forþ, Fargo, Algebraic Programming Language, kxgxyo, Q-BAL, Nybbleist |
| inherited semantics | Super SNUSP (SNUSP), Painfuck (brainfuck) |
| token substitution | Trivial brainfuck substitution |
| superset | Dimensional (brainfuck) |
| translation | Yayimhere-like esolang II (Crazy J) |
| scaling | Vandevelo, %^2^-1, WII2D, Interprogck8, What!? |
| no generator | Nopstacle (its blank and `#` spell no input embed) |

ABCDirection's specification leaves grid edges and queue startup undefined.
With a zero tape and an empty queue that reads as zero, the downward tracer
cannot reach any input without crossing the left edge.

Collatz Multiverse's page leaves open whether `DO` prints var1's old value or
its new one. 48 halves to 24, so an answer printed under both readings needs a
line that prints `\x18` before it under ours, which the bare-answer rule
forbids; the page's "110 prints A" example fits no uniform mapping either. Its
other open calls, where a jump lands and whether a read is an integer or a
character's code, had been answered either way (14f23351a, 2026-12-31).

Smu's page defines bits only, "`|` for 0 and `+` for 1", and leaves open the
order of the bits that make up a byte; its cat copies under both orders. bit~
flips eight cells "according to the ASCII character code in binary", which
leaves open which cell is the high bit, and the page has no example program.
Reversing the order in the interpreter made every generated program answer
wrong, 2792 of 2792 rows for each, and no construction prints a character
correctly under both orders (2026-12-31).

Dig's [Lua interpreter](https://github.com/DeybisMelendez/Dig.lua/commit/6287c495605aeffba33813ec2cac763dfdfa6cbb)
was pushed publicly at 02:30:33 UTC on 2020-07-09, before this repository's
[first implementation](https://github.com/bangyen/esolangs/commit/6bce16af6dc7e9677982d098d5d7d012baa644eb)
at 04:59:11 UTC (GH Archive push events 12854612852 and 12855358140).

Vandevelo left under the scaling rule with an `O(T log n)` source build.
Polynomial, Piet++ and Tiangou had outside implementations predating
admission. HuePrism's page has linked its author's implementation since its
first revision (122623, 2024-01-29; the repository is gone by 2026-12-24),
and it has 1 backlink. It was recorded as having no input, which is not a
ground. The archive gives those implementations and dates.

Interprogck8 was removed when its generator was blocked on non-nesting
capture. It returned with a `Theta(T log T)` lane build, then shared window
rungs made the construction linear within its 40-input cap. It left
again because that cap remained; padding lines lift it to about 43 + 10k
for k lines of padding, but the one-byte accumulator still caps it near
213 (2026-12-20, notes/removed-reattempt/interprogck8/). Interprogck8 can return with an uncapped
linear construction, but not from flights: `{values/=/=X/=X}` tests the
accumulator and the slot can carry a flight's identity, yet a flight
crossing a stretch of main-program lines is fixed by its landing line, its
accumulator and its slot, which acts only as a byte-to-byte map. Finitely
many flights can cross one stretch distinguishably, and a path of near
children nests n flights over its deepest stop. The only unbounded state,
`z`'s deletions and a body's call stack, holds no counter. A pass's walk up
to its first read touches only lines above that read and the pass deletes at
or below it, so once a pass reads every later pass reads there: `z` leaves at
most n - 1 input-chosen deletions. A call restarts the body at its first
line with only the accumulator, and a frame resumes only a line the walk
already passed. Whether the language itself is capped is open (2026-12-25,
notes/siege/interprogck8/). These hold, run on the old interpreter with a
mutant control for each:
- a pass changes the lines above a cut only if it stops above it;
- a pass that crosses a cut without reading above it is repeated there in the
  same state, landing offset and all.
These are proved, with a brute force at W <= 3, d <= 5: a forward tree with
cutwidth W and depth d has at most (2dW)^W nodes, and at most W of a walk's
pieces between events end at distinct lines over any cut, where
W <= 257 * 256 * 259^256. A counting sketch built on them says most tables of
more than n0 = O(W log W) inputs have no program at all. Its depth bound
failed as first stated, because once a residual stops depending on its next
input, read-free passes can follow without limit (AND at n = 2: 8 passes).
It holds in repaired form: a run of read-free passes walks one forward macro
leg, read points strictly increase, and there are at most n + 1 read-free
phases for every table, so the event depth is O(n^2) (2026-12-27, sketch; checked
pass by pass on 1,008 rows, with two mutants, notes/scaling-removed/interprogck8/phases.py).
Steps for reads inside a call and capture-block variants are not written out. Even so,
n0 sits so far above anything buildable that the removal rests on the
construction's 40. What!? left because its nonconstant generator needs a
string of length n-15, exceeding the runtime limit above 271 inputs. It
cannot return: the page caps both tapes at 256 slots, integers at 16 bits
and strings at 256 characters, and every false `[` skips to the next `]` and
loops match statically, so control rejoins and only the bounded tape carries
state between reads. No construction is uncapped.

%^2^-1 cannot return either. It has no input, so a program is a template,
and between placeholders its accumulator has at most 6,007 + 256 = 6,263
distinguishable classes. The dense seventeen-input fixture has at least
7,640 distinct four-input cofactors at every one of its 2,380
thirteen-input cuts, so no template computes it at any program length;
ignored inputs extend the witness to every wider arity
(`30631e3bc^:docs/proofs.md`, executed by that tree's
`tests/proofs/deep/pct_squared_minus_one.py`).

The other removals' walls: WII2D has no near-optimal fold rule (about 2.3
characters an entry at D = 12, 30631e3bc). No command reads the accumulator,
and an input cell read twice repeats position and heading, so the run loops.
The `(#, |)` and `(#, @)` input pairs keep `O(n)` control states too: a cell
is crossed in at most four headings, and every 1-exit of a far `@` lands above
its input cell (2026-12-26).
With a one-cell input pair, a program is therefore a read-once branching program, one node per input, in
a fixed order, with op strings on its edges; the accumulator carries all
state. A string of L ops with H halvings is nondecreasing on x >= 4L*2^H
(every string of up to 7 ops, 97,655; a bound of 2^H fails 2,348). Reads
that only shift a table constant cost T - 1 characters, but the decode then
sees only bit lengths and is the old decode again.  `s` at most doubles the
monotone laps, so an alternating colouring of D values takes at least
log2(D/2) squarings (notes/wii2d-return/laps.py); a fold rule's decode grows
from 5.3 ops a point at D = 24 to 40 at D = 128
(notes/removed-reattempt/wii2d/decode_growth.py). A fold over range R costs
about R and leaves R^2; halving back merges the sqrt(R) points nearest its
centre, and a Gray-ordered read that makes those merges harmless costs about
(T/n)^2. Crossings alone give no superlinear bound: on range(64) every string
of up to 9 ops has at most one threshold crossing more than its `+`/`-` count
(a bound of that count fails in 31 of 45 cells). A charge of d^2 for a
crossing at distance d from earlier centres is false. Halving makes one for
log d ops by merging the d points next to the centre. A domain kept A away
from the centre makes one for about d^2/(2A), O(d), with no merging. What
holds exactly: every string without `s` is 2^b floor((v + tau)/2^a) + c, and
a sign change at value v* costs more than v*/2^a `-` and `/`. A triple of
span S kept apart forces 2^a <= S - 1, which gives d^2/8 at the second fold
when the centre's neighbours stay apart (all strings of up to 8 ops; tight
within 2.01). Keeping every point apart costs a doubly exponential amount
over 14 centres, because the oldest centres cap the halvings. Open: a bound
once same-colour points may merge, e.g. on collapsing a finished region to
one value per colour (2026-12-26, notes/siege/wii2d/lemma.md).
Nopstacle's leveled tree needs `Omega(n 2^n)`, but the copy index is a
counter: one read a bit into it and a decrement-and-test chain give about
140 cells a row (every row through n = 6 on an independent interpreter,
2026-12-20, notes/removed-reattempt/nopstacle/). The embed ground stands:
cells are blank or `#`, so two spellings differ on a blank, and moving a
line break only moves that blank into padding. Vandevelo's source stays near 8 characters an entry through
n = 15, but no linear construction is known and its cover-based leads
failed (e22642ded). The wall rests on the reading that `x :: y` takes only an
expression (b94d270ed): with an assignment as `y`, a Gray-order tree measures
about 17.4 characters and 2.1 lines a row at n = 8 to 14, but the page's "each
line has zero or one statements" is why the expression reading stands; a fresh-read-only chain reaches 61 of the 256
three-input functions and 293 of 65,536 at four (2026-12-20,
notes/removed-reattempt/vandevelo/fresh_tail.py). Conditional reads add no table state: `==`, `!=` and
negation bind affine values, `::` ANDs only within a statement whose value
is dropped, and a read under a guard only shifts later reads, an offset of
at most n + 1 values seen only through input bits. A program is a DNF of
parity guards over shifted inputs. An `omega(T)` bound would beat the best
known DNF-of-parities lower bound (Cohen–Shinkar, ITCS 2016, still open), but
it blocks only a build without conditional reads: a pure guard of
codimension c needs c distinct part texts, about c log c characters, so a
pure O(T) build for every table would put every f whose 1-flats have
dimension at most n/2 at O(2^n/(n log n)) parity terms, past their
O(2^n/n). Shifts beat covers exponentially.
On n = 2k + 1 inputs, k selector reads each followed by `s? :: Inp?` and a
final `Inp? :: L?` hang exactly on x[k + 1 + wt(x_1..x_k)] in 21k + 18
characters, while every parity cover needs 2^(k/log2(k+1)) terms
(polynomial-method distance bound; all rows k <= 4, 300 rows at k = 10
and 20, removed interpreter, 2026-12-19). No build is known to use them
for every table; gating fresh-read guards does not: a halting row reads at
most n bits, so T/n such guards need named gates passing 2^-k of rows with
k >= n - 2 log n, n log n characters each.
Three more routes fail (2026-12-25, removed interpreter, all rows at n = 5
or 6). A conjunction spread over conditional skips gives a multiplexer of
input bits, never the AND. One guard text shared across offsets loses a
dimension per offset step, so it covers under twice its best term. An OBDD
merge cannot be held: every register is the XOR of a fixed set of read
events, so it is constant or flips under a one-bit flip at every row (all
3,375 three-line programs over a fixed 15-line vocabulary, n = 6), and an
OR of histories is insensitive at 11. Random tables are `Theta(T)`
asymptotically: their 1-sets are unions of `O(2^n/(n log n))` flats of
dimension `O(log n)` (n_0 uncomputed). Every table is `O(T log n)`. An
`omega(T)` table needs `chars(f) >= c n log n W(f)` with conditional reads for
a disperser-like f, together with a cover bound past Cohen–Shinkar's.

Ideas tried on 2026-12-26 (notes/scaling-removed-2/), each failing at a recorded wall:
- WII2D 1, re-reads: with `(#, |)` or a data pair such as `#`/`+`, a cell is crossed in up to four headings, so an input can be read again after a fold and T0's monochrome blocks are not forced. On 8 points one re-read a bit decodes 126 of 127 colourings within 9 ops, against 54 within 11 without (reread.py, control: k = 4 gives retire.py's 5). But the only rule that scales re-reads a bit to select half a residual table, and that is round 2's class map per level, C^2 log C at C ~ T/n.
- Interprogck8 1, a sacrificed read that deletes r, to start read-free work passes: the pass that deletes r loses every bit it read (L3). So only rows whose last residual is constant get those passes, and the rest still finish in a reading pass, which the ply bound caps.
- Vandevelo 1, reading EOF as the page's ε (nil; the interpreter raises): F1's padded run no longer models the end, so the read offset becomes visible. But the offset still has at most n + 1 values, one counter per row rather than a flag per tree level. It would also be a spec change.

### Notes on individual languages

- B-tapemark: the spec says only "the position marker" steps after a swap.
  The interpreter moves the new first grid's; nobody defines the other
  reading, so it is no setting. Generated programs answer under both anyway
  (every table at n=1-3 and 28 sampled at n=4-12: 5,104 runs, 0 wrong;
  without the detour's `|`, 121 of the 336 at n=1, 2, 4, 5 go wrong): every swap
  but the last swaps straight back, and the last lands on a detour that
  undoes the other reading's step. By area that costs 2.2-4.2 times the
  single-reading generator on random tables at n=3-12 and about 6 on parity
  and `and`, whose walk it lost (2026-12-30).
- Quassaunt rejects the separate `%%Multithread` extension.
- SendStuff implements the base language; its separate extended version
  adds `/` commands, node sets, fragments and strings.
- S*bleq runs the `ab` and `b` store targets and their indirect forms.
  The registry and generator expose only base S*bleq.
- Cyclic tag consumes one bit, appends the current production iff it is
  one, advances the production index and halts on empty data. The input
  is the initial queue; a halt answers 0 and a repeated state 1, as for
  Bitwise Cyclic Tag and im a queue: the last deleted bit is history, not
  state (the data is empty at every halt), so none is printed. Use
  semicolons between productions and a comma before the queue. Preserve
  empty productions and supply at least one.
- Boolfuck reads little-endian bits, supplies zero at EOF, and pads
  partial output bytes. Subleq uses unbounded integers, direct jumps,
  byte I/O and negative-target halts. Input at EOF raises.
- Deadfish, HQ9+ and Nope. are interpreter-only. Deadfish and HQ9+ have
  no input instruction. Nope. accepts arbitrary source and always emits
  the same output.

### Rejected and deferred candidates

大白话 leaves its grammar, library and embedded-language dispatch open.
BOOMOP leaves the brightness metric, edge collisions and teleport
ties open. Semqain leaves scheduling, empty-queue reads and several
subcommands open. The table above records the rejected candidates.
Re-read 2026-12-21 (notes/removed-reattempt/spec/): every spec ground
stands. Examples pin two partial readings only: Self-replicating
marbles' Cat, truth machine and NAND fix travel-order sections and
merge-before-execute, but collision timing stays open (a skewed-gap
program prints [0], [1] or [1, 1], [1, 0]); Semqain's Hello fixes the
dequeue-compensating pointer, not scheduling. Minifuck's Cat echoes
127 of 255 bytes under every reading; BOOMOP, 大白话 and Gifunk have no
example with an output.

ALEFL leaves function parameter scope unspecified. In
`'=65;$_('){,(');}_(66);,(');`, local binding prints `BA` and shared binding
prints `BB`. The published calls have no parameters.
[ALEFL revision 168585](https://esolangs.org/w/index.php?title=ALEFL&oldid=168585)

GolferDream's paired conditional grammar rejects its single-arm
calculator. Its FizzBuzz puts 100 in the box before a loop that runs
only at zero, so it prints nothing. The random range `[0,n)` is also
described as inclusive. With seed 0, `1r.` prints 0 with an exclusive
upper bound and 1 with an inclusive one in the probe.
[Wiki revision 197426](https://esolangs.org/w/index.php?title=GolferDream&oldid=197426)

Flump takes an integer in the last cell and leaves its answer there.
For `T` input rows, some input is at least `T-1`, so an answer of 0 or 1
takes at least `T-2` decrements of that cell. A loopless run with `P`
program triplets must use distinct first operands for those decrements.
Each operand must name cell `3P+2` at execution. It can gain at most
`P` bits during the run, so it starts with at least `2P+2` unary ones.
Since `P >= T-2`, the emitted source has a quadratic lower bound.
An unrolled decrement scan matches it with at most `3(T-1)+1` triplets
and `O(T)` unary address width.
[Flump revision 141132](https://esolangs.org/w/index.php?title=Flump&oldid=141132)

BitPush passed the 2026-12-02 screen but is deferred: its only branch is an
input bit executed as an opcode (0 jumps, 1 inserts and continues). With the
halting block's parity as the answer, 14 of the 16 two-input tables were
reached; XOR and XNOR were not, for any block 0 up to 18 bits or block 1 up
to 13 bits. With the first bit of block 1 at halt as the answer, block 0
`1011011011111 x2 1` and block 1 `x1 011011111` compute x1 XOR x2: on
x1 = 0 the run halts with `x2` still first, on x1 = 1 it negates it. That
halt jumps to block -1, which the page never defines. The gadget does not
compose: each input is embedded once and copies only by re-running its
block, a block replays from its front so a loop cannot walk a static table,
and each block a bit moves triples it, so half-selection costs about 6^n.
[BitPush revision 174603](https://esolangs.org/w/index.php?title=BitPush&oldid=174603)

The detailed optimization, scaling and curation audits are archived at
`48a5fb666:docs/limitations.md`.

## Specification decisions

These entries record the package's choices where a language specification
is silent or contradictory.

- **6-5.** The interpreter accepts operands beyond its specification.
  Generators use `0..35`.
- **FALSE.** The `ø` pick counts from zero, so `0ø` is `$`; the description
  ("dup the nth stack item") does not say where the count starts. Reading a
  variable before storing it raises rather than inventing a value, and a
  character that is no command is ignored the way whitespace is -- the spec
  states neither. Integers wrap to signed 32 bits (the spec's width) and `/`
  truncates toward zero, and `O` is accepted as an ASCII spelling of the
  non-ASCII `ø`. `^` answers the spec's `-1` at end of input, which the
  shell reaches by catching the port's `EOFError`: raising instead made the
  reference's own cat loop, which tests `^` against `-1`, a crash. This
  interpreter gives bare variable references their numeric index in bitwise
  operations. Ian Osgood's JavaScript interpreter pushes a string key. The
  generator uses the literal mask `+1&` for both readings.
- **Subleq.** Input replaces the destination byte and falls through. Oleg
  Mazonka's `sqrun` adds the input to the destination and conditionally
  branches. Generated programs that reuse the input cell distinguish these
  rules. `howerj/subleq` uses replacement input and fixed memory. Every
  generated program stops on a jump to `-1` and none falls off the loaded
  image, so memory past it may read as zeros (2026-12-31).
- **FRACTRAN.** The package reads the starting value from the source's first
  token and prints the value the run stops on. The language has no I/O.
  Prime-power products (`2^3*5` is 40) abbreviate starting values that would
  otherwise need thousands of decimal digits.
- **Thue.** The language is nondeterministic by specification. Both the rule
  and the position are drawn at random through the shared `randomness` hook.
  A fixed tie-break would change overlapping-rule programs. Use `--seed` for
  repeatable draws. A generated program may offer several rewrites at once.
  Its rewrites overlap only where [the order proof](proofs/thue-order.md)
  shows every order of that construction confluent, as for a table that
  depends only on how many inputs are 1; elsewhere no two overlap and one
  line at most waits to be read, so every order gives the same answer. No
  rewrite ever waits on more than one line. `test_boolean_thue.py` runs every
  table to three inputs and sampled larger ones, and checks the answer in
  every order directly for any program whose rewrites overlap, whatever built
  it: every order of every row to four inputs (every four-input table weekly),
  and past four every rewrite possible at every state of a seeded run, each
  finished; two rules racing on one digit fail it.
- **Unlambda.** The `@` command reads a Unicode character, including
  newlines. At EOF, it hands its argument `v` and clears the current
  character; `?x` and `|` then take their no-character branch.
- **Bitdeque.** `GOTO n` counts from 1, as the wiki's "the Nth operation"
  reads; a target past the last command halts and a taken `GOTO 0` raises,
  both unstated on the wiki. The generator's labels match this.
- **brainfuck.** The interpreter uses wrapping bytes, a tape growing in both
  directions and EOF errors; its page allows cells left of the start, and
  two of its Hello Worlds need them. Generated programs never move left of
  the start cell, since the page says negative addresses "should NOT be
  assumed to exist". Its page describes implementation conventions rather
  than conflicting requirements.
- **Line.** Cells are unbounded integers and the sparse tape extends in both
  directions. The spec leaves cell width and tape boundaries unspecified.
- **LaserFuck.** Exhausted input raises `EOFError`. The language inherits
  Brainfuck commands and leaves EOF unspecified.
- **BrainIf.** The interpreter rejects unknown commands, including those
  under a false guard or on a line the run never reaches: every line is
  parsed when the program loads. `inc`, `left` and `right` are errors, not
  aliases: the page lists only `increment` and `move left/right`.
- **SLOW ACV MAMMALIAN.** The interpreter rejects unknown words. Commands
  are uppercase and whitespace-delimited. The Hello World fixture omits
  prose annotations. Cells wrap at 256 ("any value from 0-255") and EXCRETE
  and PRONOUNCE at 255 ("modulo 255"). LEAPFROG runs the instruction it names
  next: the page says "jump to the (x - first value in array)th
  instruction". Resuming after it was this repo's earlier reading.
  Generated programs answer under both.
  Every landing follows a no-op SPRINT, so table rows sit two slots apart.
- **ROTfuck.** The cycle turns backward (`+` into `]`), as the wiki's
  one-character cat `,[` needs to echo; the prose's `+` into `-` makes it fire
  an unmatched `]`, and no example needs the prose's direction. A jump seeks
  its partner before the rotation ("after the instruction is executed"). The
  page's `]` "jump back to the matching `[`" leaves open whether the jump lands
  on that `[`, which then runs one rotation on as `.`, or one past it, this
  repo's reading; generated programs fire no `]`, so they answer under both.
  The wiki Hello World prints no greeting under any direction, seek timing or
  landing.
- **Chicken.** The stack occupies the end of a single JavaScript-valued
  array. The code is padded by one EXIT cell, a 0 and the first stack top,
  as the page says (the original, torso.me `chicken.js`, leaves it
  `undefined`); any falsy cell exits, and a closing newline
  adds a blank line (the page: "trailing newlines are significant"). A pop
  truncates the array, where the original only moves its pointer, and a load
  past it is `undefined`. The input is all of stdin
  as one string, a jump counts from the cell after it, and running off the
  array exits. Integers are exact rather than doubles, a string reads as a
  number only if blank or a decimal integer, and only decimal `&#N;`
  unescapes. The stack array as an operand, a non-index store address and a
  load from an `undefined` source raise `HaltError`. A blank line is opcode
  0 in Chicken. None1's combined interpreter auto-selects MiniChicken when
  the source contains no `chicken` token, so a blank-line program returns
  `NaN` there.
- **Shakespeare.** The word lists are the SPL 1.2.1 lists as carried by
  shakespearelang 1.0.0 (the original tarball was unfetchable), in
  `words.toml`; the Python package is a cross-check only. At most two
  characters stand on stage (a third entering halts, as the page says; the
  package halts only on the next "you"). The be-verb after "You" is optional
  (the Hello World fixture), and constants need no article, as the page's
  prose allows; spl2c 1.2.1 drops the be-verb only before a bare constant and
  wants an article everywhere else, so generated plays use only forms it also
  compiles (2026-12-31). Acts number from I, a goto stays in its act and
  a missing scene is a load error. Integers are unbounded; quotient and
  remainder truncate toward zero. A read at EOF raises, so the Cat program
  echoes its input and then ends on `InputExhaustedError` (the package
  stores -1 and fails printing it). Number input is a signed token (the
  package reads digits only).
- **Pinyin.** Rejected because its spelling rule contradicts its examples
  and its input-1 truth-machine example has no deterministic reading.

## Source-count bound

- Unary: <a id="unary"></a>
  Valid sources encode only their zero count; whitespace adds no functions.
  Sources of length at most L supply at most L+1 functions. Covering all
  2**T truth tables therefore requires L >= 2**T - 1 somewhere; writing
  those zeros has the same generation-time lower bound.

  Halt answers zero; a fixed cycle answers one. Reads less 48 feed a folded
  decision tree; constants and single inputs use direct loops. No table that
  depends on two inputs fits the caps: of all two-input programs through
  twelve commands the shortest are OR's ten, `,>,[[++]<]`, and AND's twelve,
  `,>,[<[++>]<]`. Encoding m
  commands needs between 8**m and 2*8**m - 1 zeros. Cap raw export at 32 Mi
  characters, expanded generation work at 256 Mi characters, and gzip files
  at 256 KiB. This unrolled construction accepts at most nine inputs; most
  nontrivial tables hit the work cap earlier. Removing the resource screens
  leaves a finite encoding for every table. The language permits counted reads:
  seven-command `-[>,<-]` encodes 3,082,847 zeros and consumes exactly 255
  inputs using an independent byte counter; all-zero, all-255 and alternating
  streams halt after 1,277 commands and preserve the following byte.

  Adding 2 to a digit until it is zero halts on `0`, code 48, and cycles on
  `1`, code 49. Constants cost n or n+2 commands, the last input n+4, an
  earlier one n+6; negation adds one. So six of the 16 two-input tables fit,
  the constants, both inputs and their negations, and a search of every
  program of nine commands finds no other. Bytes 0/255, read until
  2026-12-23, fit AND in eight.

  The committed example copies the second input and is stored as gzip text;
  program size counts expanded characters. Compression is streamed in 64 KiB
  chunks; the interpreter counts decompressed zeros without retaining
  expanded source. `str(program)` exports plain text; `to_gzip()` and
  `to_file()` export files. The CLI writes gzip by default and `--plain`
  exports text. Decoded Brainfuck uses wrapping bytes, a tape growing in both
  directions and zero at EOF.

  Nine-input constant false emits 230,087,533 zeros and 223,664 gzip bytes.
  Generation took 0.658 s; all-zero/all-one rows halted after nine reads in
  0.209/0.208 s. Ten-input constant false needs 1,840,700,269 zeros and was
  priced but not built. Arity is not a uniform promise below either cap.
