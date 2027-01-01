# Generated programs' I/O

A row per language with a Boolean generator: its inputs for 1, 0, 1 (stdin as
`encode_inputs` builds it, or a template's setter pair), everything the
one-input programs answering 0 and 1 print at input 0, how the answer is read
from that, the `language.toml` records behind each, and the
generator's recorded input cap (`describe().generator_max_inputs`). Generated
by `python scripts/docs/generate.py docs`.

<!-- IO-TABLE:START -->

| Language | Input | Input reason | Prints for 0 | Prints for 1 | Answer mode | Output reason |
| --- | --- | --- | --- | --- | --- | --- |
| !dragon!eater!67!loves!eating!children! | setters `,` / `.` | Commands, not digits, as 0 and 1 are skipped: `,` empties queue M for 0, `.` keeps it for 1, and `[` tests it. ([full text](../src/esolangs/languages/dragon_eater_67_loves_eating_children/language.toml)) | `Queue: [[[]]]`<br>`Pointer: 1` | `Queue: [[][]]`<br>`Pointer: 1` | dump (`Queue:` line) | **answer_pair:** Page symbols, not numbers: the answer is the bracket after the front queue opens, ] (empty) for true and [ (holding a queue) for false. ([full text](../src/esolangs/languages/dragon_eater_67_loves_eating_children/language.toml)) |
| /// | setters `a` / `b` | Letters, not digits: the rule that clears a row's inputs, `/a///b//`, would also delete the answer digit if the inputs were 0 and 1. ([full text](../src/esolangs/languages/slashes/language.toml)) | `0` | `1` | printed | — |
| 1 + i | `'1\n0\n1'` (`line_per_bit`) | page input: `A` reads a character's code point and pushes `i` at EOF; `B` and `C` read a decimal token, `D` a line in `p`'s format. | `0` | `1` | printed | — |
| 1-866-025-4037 | `'101'` (`char_stream`) | page input: The input is a string of `0`/`1` characters, ended by a newline or EOF. | `0` | `1` | printed | — |
| 2D-Reverse | setters `.` / `+` | Commands, not digits: `0` is no command and `1` moves pointer 1; `.` does nothing and `+` adds 1, so the cell holds the bit. ([full text](../src/esolangs/languages/two_d_reverse/language.toml)) | `Memory 1: [(-1,0)=(0,0)]`<br>`Memory 2: [(-1,0)=(0,0)]`<br>`Direction: W` | `Memory 1: [(-1,0)=(1,0)]`<br>`Memory 2: [(-1,0)=(0,0)]`<br>`Direction: W` | dump (`Memory 1:` line) | — |
| 3x | `'1\n0\n1'` (`line_per_bit`) | page input: Input numbers are whitespace-delimited integer or fraction tokens; the spec does not define delimiters. | `0` | `1` | printed | — |
| 6-5 | `'101'` (`char_stream`) | page input | `0` | `1` | printed | — |
| 67tag | setters `0` / `1` | — | `Queue: 0`<br>`Pointer: 0`<br>`Skip: 0` | `Queue: 1`<br>`Pointer: 0`<br>`Skip: 0` | dump (`Queue:` line) | — |
| _@/" | `'101'` (`char_stream`) | page input: Characters, newlines included. | `0` | `1` | printed | — |
| A Painter Ant | setters `n` / `N` | Moves, not digits: digits are refused, and with the north cell black, `n` (onto black only) climbs for 0 while `N` stays for 1. ([full text](../src/esolangs/languages/a_painter_ant/language.toml)) | `Grid:`<br>` 0[0]0 0 0 0`<br>` 0 0 0 0 0 0`<br>`Pointer: 0` | `Grid:`<br>` 0[1]0 0 0 0`<br>` 0 0 0 0 0 0`<br>`Pointer: 0` | dump (`Grid:` line) | **dumps_vary_with_n:** The dump is the box the ant visited, and a fixed box has too few configurations to compute every table as n grows. ([full text](../src/esolangs/languages/a_painter_ant/language.toml))<br>**dumps_extent:** An all-blank grid, the box of the folded scan at n (lane below 4 inputs), with the answer at Q and Pointer: 0. ([full text](../src/esolangs/languages/a_painter_ant/language.toml)) |
| artppeice | `'1\n0\n1'` (`line_per_bit`) | page input: A join without parentheses reads input (see Decisions). | `0` | `1` | printed | — |
| B-tapemark | `'101'` (`char_stream`) | page input: `-` on a blank data cell reads one symbol. | `0` | `1` | printed | — |
| Back | setters `-` / `+` | Commands, not digits: other characters do nothing, and after the primer `-`, `-` flips the cell back for 0 and `+` leaves it for 1. ([full text](../src/esolangs/languages/back/language.toml)) | `Tape: 0 [0]`<br>`Direction: left` | `Tape: 0 [1]`<br>`Direction: left` | dump (`Tape:` line) | **dumps_vary_with_n:** The dump prints every cell and the tape never shrinks; a fixed-width tape has too few states for every table as n grows. ([full text](../src/esolangs/languages/back/language.toml))<br>**dumps_extent:** Tape: {*:0 }[{answer}]{*: 0} Direction: left (stated up to the count of blank repeats) |
| Backstroke | setters `(0) 1` / `1 (0)` | Instructions, not digits, as the page's only operation rearranges them: 0 is the identity [(0) 1], and 1 is [1 (0)], making the pointer skip. ([full text](../src/esolangs/languages/backstroke/language.toml)) | `Instructions: [(0) 1] [(0)] [(0) 1] [(0)] [1 (0)] [[(0)]]` | `Instructions: [(0) 1] [(0)] [0 (1)] [(0)] [1 (0)] [[(0)]]` | dump (`Instructions:` line) | **answer_pair:** Page symbols, not numbers: an answer is a whole instruction, false [(0) 1] and true [0 (1)], the parentheses' place reading as the bit. ([full text](../src/esolangs/languages/backstroke/language.toml))<br>**answer_width:** The nop [(0)] has one spelling, so the least equal-width answers are two-element instructions, [(0) 1] and [0 (1)], seven characters each. ([full text](../src/esolangs/languages/backstroke/language.toml))<br>**final_dumps:** Instructions only move, so the final dump fixes the input's count of 1s; only n = 1's identity and negation keep one dump per answer. ([full text](../src/esolangs/languages/backstroke/language.toml)) |
| Befunge | `'1\n0\n1'` (`line_per_bit`) | page input: `&` reads a number and `~` a character; EOF on either propagates. | `0` | `1` | printed | — |
| BFStack | `'101'` (`char_stream`) | page input: `,` reads one Unicode character and `.` writes one. | `0` | `1` | printed | — |
| Bifunge | `'101'` (`char_stream`) | page input: Bit I/O through big-endian byte buffers (see Decisions). | `0` | `1` | printed | — |
| Bitdeque | setters `0` / `1` | — | `Deque: 0`<br>`Register: 0` | `Deque: 1`<br>`Register: 0` | dump (`Deque:` line) | — |
| Bitwise Cyclic Tag | setters `0` / `1` | — | `0` | `1` | printed | — |
| bit~ | `'101'` (`char_stream`) | page input | `0` | `1` | printed | — |
| Bleh | `'101'` (`char_stream`) | page input: `io::print` writes its arguments' bits as UTF-8, `io::debug` as `0`/`1` characters or `[]`; both return the empty bitstring. | `0` | `1` | printed | — |
| Blindfolded Arithmetic | `'1101'` (`row_digits`) | page input: One positive decimal integer, read before the first instruction; reading at EOF raises. | `0` | `1` | printed | — |
| Boolfuck | `'101'` (`char_stream`) | page input: Bits move least-significant first, eight to a byte ("little endian"). | `0` | `1` | printed | — |
| brainfuck | `'101'` (`char_stream`) | page input: `,` reads an input character and stores its value modulo 256. | `0` | `1` | printed | — |
| BrainIf | `'101'` (`char_stream`) | page input: `input` reads one character, only when its guard passes; `output` prints one. | `0` | `1` | printed | — |
| Bruijndejx | `'101'` (`char_stream`) | page input: One character per bit, `0` or `1`, both ways. | `0` | `1` | printed | — |
| Caballo | `'1\n0\n1\n'` (`line_per_bit`) | page input: The input is the initial stack; the output is the drawn stack. | `[1]` | `[2]` | page output at halt | **answer_pair:** Not 0/1: zeros at the stack's bottom disappear, so 0 prints as [], and the least equal-width pair is [1] (false) and [2] (true). ([full text](../src/esolangs/languages/caballo/language.toml))<br>**answer_width:** Stacks print bracketed and [0] prints as [], the only print under three characters, so [1] and [2] are the least equal-width pair. ([full text](../src/esolangs/languages/caballo/language.toml)) |
| cheeseburger | `'101'` (`char_stream`) | page input: Characters in and out; a read at EOF raises. | `0` | `1` | printed | — |
| Chicken | `'101'` (`char_stream`) | page input: The whole of stdin is the input string, cell 1. | `0` | `1` | printed | — |
| Circlefuck | `'101'` (`char_stream`) | page input: `,` reads one byte; at EOF it is a no-op. | `0` | `1` | printed | — |
| Circuit Diagram | `'101'` (`char_stream`) | page input: External bits are consecutive 0/1 characters, ignoring whitespace; the spec leaves stdin framing unspecified. | `0` | `1` | printed | — |
| Clockwise | `'101'` (`char_stream_cyclic`) | page input: Input characters, all lines kept, form the initial bit queue, read once and then rotated; `.` consumes from the queue. | `0` | `1` | printed | — |
| COD | `'1\n0\n1'` (`line_per_bit`) | page input: A read takes one whitespace-delimited decimal integer; each dot a cod lands on is one read, so crossing the run horizontally reads once. | `0` | `1` | printed | — |
| Collatz Multiverse | `'1\n0\n1'` (`line_per_bit`) | page input | `0` | `1` | printed | — |
| Combientièm | setters `a` / `b` | Names, not digits: each node rebinds `a` and `b` to its 0 and 1 children and the input fires one; digits are the leaves' answers. ([full text](../src/esolangs/languages/combientiem/language.toml)) | `Dictionary: [("a", Comp) = "0"]`<br>`Continuation: ""`<br>`Mode: Comp` | `Dictionary: [("a", Comp) = "1"]`<br>`Continuation: ""`<br>`Mode: Comp` | dump (`Dictionary:` line) | — |
| Container | `'101'` (`char_stream`) | page input: A read at EOF supplies zero. | `0` | `1` | printed | — |
| CreativeScript v2 | `'1\n0\n1'` (`line_per_bit`) | page input: Whitespace-separated decimal integers; a read at EOF raises. | `0` | `1` | printed | — |
| Cyclic tag | setters `0` / `1` | — | `0` | `1` | printed | — |
| Decleq | `'101'` (`char_stream`) | page input: `a = -2` prints `memory[b]` as a byte, `a = -1` reads one Unicode character code; both ignore `c` and fall through. | `0` | `1` | printed | — |
| EGL | `'101'` (`char_stream`) | page input: `x` reads a character code. | `0` | `1` | printed | — |
| Emblema | setters `!` / `+` | Commands, not digits: alphanumeric runs are labels; `!` swaps the equal registers, taking the jump, for 0, and `+` raises the index for 1. ([full text](../src/esolangs/languages/emblema/language.toml)) | `Counter a: [0]`<br>`Counter b: 0`<br>`Register r: 0` | `Counter a: [1]`<br>`Counter b: 0`<br>`Register r: 0` | dump (`Counter a:` or `Counter b:` line) | — |
| Eval | setters `0` / `` ` `` | `1` is no command; the backquote pushes the non-current stack's index, 1 on the first stack, the only one-character push of 1. ([full text](../src/esolangs/languages/eval/language.toml)) | `0` | `1` | printed | — |
| FALSE | `'101'` (`char_stream`) | page input: `^` consumes the next Unicode character, including newlines; end of input is the spec's `-1`, which the shell reaches by catching the port's `EOFError`. | `0` | `1` | printed | — |
| Fish | `'101'` (`char_stream`) | page input: `i` pushes -1 at EOF and the run goes on. | `0` | `1` | printed | — |
| Flipscript | `'1\n0\n1'` (`line_per_bit`) | page input: Each `input` reads one line. | `0` | `1` | printed | — |
| Forbin | `'101'` (`char_stream`) | page input: `in` reads the next bit and raises at EOF, as Brainfuck does, so the wiki's cat example prints its input and stops. ([full text](../src/esolangs/languages/forbin/language.toml)) | `0` | `1` | printed | — |
| FRACTRAN | setters `0` / `1` | — | `1` | `2` | page output at halt | **answer_pair:** Not 0/1: the output is the final n, which stays positive, so 0 never prints and 1 (false) and 2 (true) are the smallest. ([full text](../src/esolangs/languages/fractran/language.toml)) |
| Globe | `'101\n'` (`char_stream`) | page input: `+` increments a counter (initially 0); `!` prints it as a character and resets it. | `0` | `1` | printed | — |
| Hot | `'101'` (`char_stream`) | page input: The input is `0`/`1` characters ended by a newline or EOF; the program reads each bit preceded by a 1, then 0s forever. ([full text](../src/esolangs/languages/hot/language.toml)) | `0` | `1` | printed | — |
| IEBEL | `'101'` (`char_stream`) | page input: `-3` reads one byte and `-2` writes one character. | `0` | `1` | printed | — |
| im a queue | setters `0` / `1` | — | `0` | `1` | printed | — |
| Inject | `'1\n0\n1'` (`line_per_bit`) | page input: `readto` stores the line it reads as one line, even an empty one, and at EOF empties the block instead of raising. | `0` | `1` | printed | — |
| INTERCAL | `'ONE\nZERO\nONE'` (`line_per_bit`) | page input: Numeric `WRITE IN` at EOF raises; Turing Tape input stores 256 at EOF. | `I` | `V` | printed | **answer_pair:** Not 0/1: READ OUT prints Roman numerals, where zero is a bare overline and 2 is II, so I (1) and V (5) are smallest. ([full text](../src/esolangs/languages/intercal/language.toml)) |
| Jumpless Language | `'101'` (`char_stream`) | page input: Characters in, characters out; a read at EOF raises. | `0` | `1` | printed | — |
| Kiss | `'101'` (`char_stream`) | page input: The input is a string of `0`/`1` characters, ended by a newline or EOF; a read past its end raises EOFError. | `0` | `1` | printed | — |
| LaserFuck | `'101'` (`char_stream`) | page input: `,` reads the next Unicode character code, including newlines, and raises at EOF. | `0` | `1` | page output at halt | — |
| Line | `'1\n0\n1'` (`line_per_bit`) | page input: Input numbers are whitespace-delimited integer tokens. | `0` | `1` | printed | — |
| Lorry | `'1\n0\n1\n'` (`line_per_bit`) | page input: Input is whitespace-separated naturals, the initial depots 1, 2, ...; absent depots are 0. | `0 0`<br>(then a newline) | `1 0`<br>(then a newline) | page output at halt | **dumps_vary_with_n:** Every allocated depot prints, and the n input depots are always allocated, so the output grows with n. ([full text](../src/esolangs/languages/lorry/language.toml))<br>**dumps_extent:** {answer}{*: 0} (stated up to the count of blank repeats) |
| Malbolge | `'101'` (`char_stream`) | page input: Input consumes consecutive Unicode characters, including newlines, each reduced mod 59049. | `0` | `1` | printed | — |
| Markont | setters `0` / `1` | — | `Book: SELL 1 A MARKET`<br>`Price O: 0`<br>`Price A: 0` | `Book: SELL 1 A MARKET`<br>`Price O: 1`<br>`Price A: 0` | dump (`Price O:` line) | — |
| Minsky Swap | setters `*` / `+` | Ranked in RMSN only, where nine characters is the narrowest width with two commands, `decnz(a);` and `decnz(b);`; compact `*` / `+` is unranked. ([full text](../src/esolangs/languages/minsky_swap/language.toml)) | `Register 1: 0`<br>`Register 2: [0]` | `Register 1: 0`<br>`Register 2: [1]` | dump (`Register 2:` line) | — |
| moar cheese :3 | setters `n` / `y` | Names, read no/yes: each node defines `n` and `y` as its 0 and 1 halves; digits are legal names too, so letters are a choice. ([full text](../src/esolangs/languages/moar_cheese_3/language.toml)) | `0` | `1` | printed | — |
| Monotonic Boolfuck | `'101'` (`char_stream`) | page input: Bits move least-significant first, eight to a byte. | `0` | `1` | printed | — |
| Nandypants | `'101'` (`char_stream`) | page input: Bits move least-significant first, eight to a byte; Unicode input is reduced modulo 256. | `0` | `1` | printed | — |
| oBrainfuck | `'101'` (`char_stream`) | page input: As Brainfuck: `,` reads one character into the cell modulo 256, `.` writes one. | `0` | `1` | printed | — |
| OwO | `'101'` (`char_stream`) | page input: `,` reads one character from stdin (raising `InputExhaustedError` at EOF); `.` writes one character (`cell % 256`) to stdout. | `0` | `1` | printed | — |
| Piet | `'1\n0\n1'` (`line_per_bit`) | page input: Input commands share a cursor: character reads preserve newlines; numeric reads consume whitespace-delimited integers. | `0` | `1` | printed | — |
| Pilas | `'101'` (`char_stream`) | page input: `,` reads one byte and `.` writes one character. | `0` | `1` | printed | — |
| Qrain | `'101'` (`char_stream`) | page input: Bits move least-significant first. | `0` | `1` | printed | — |
| Quassaunt | `'101'` (`char_stream`) | page input: `%%Inputchar` reads one character and raises at EOF. | `0` | `1` | printed | — |
| REFRACTRAN | setters `0` / `1` | — | `Registers: 2^0 3^0`<br>`Search: forward` | `Registers: 2^1 3^0`<br>`Search: forward` | dump (`Registers:` line) | **final_dumps:** Dumps print the whole reversible state, so distinct starting integers end apart; from n = 2, three starts force some answer into two dumps. ([full text](../src/esolangs/languages/refractran/language.toml)) |
| Retrograde | setters `\` / `/` | Half-toggles, not digits: 0 and 1 are refused; `\` / `/` hold the bit run forward and both end 1 run back, as cleanup needs. ([full text](../src/esolangs/languages/retrograde/language.toml)) | `Tape: [0]`<br>`Direction: forward` | `Tape: [1]`<br>`Direction: forward` | dump (`Tape:` line) | — |
| ROTfuck | `'101'` (`char_stream`) | page input | `0` | `1` | printed | — |
| S*bleq | `'101'` (`char_stream`) | page input: `-2` reads one input character, zero at EOF; `-2` in both operands is one read, not two. | `0` | `1` | printed | — |
| SendStuff | `'101'` (`char_stream`) | page input: Input reads a character and InputNumber a whitespace-separated decimal; at EOF either sends nothing and never raises. | `0` | `1` | printed | — |
| Shakespeare | `'1\n0\n1'` (`line_per_bit`) | page input: A number read takes a whitespace-delimited signed decimal token; a character read takes one Unicode character. | `0` | `1` | printed | — |
| SLOW ACV MAMMALIAN | `'101'` (`char_stream`) | page input: ACCEPT reads one byte; PRONOUNCE writes the accumulator as a byte. | `0` | `1` | printed | — |
| Smallfuck | `'101'` (`char_stream`) | page input: The page assumes input is the initial tape, so stdin's 0s and 1s set the first cells and the rest start 0. ([full text](../src/esolangs/languages/smallfuck/language.toml)) | `Tape: [0] 0 0` | `Tape: [1] 0 0 0` | dump (`Tape:` line) | **dumps_vary_with_n:** The dump prints every cell and the input is the starting tape, so n inputs need at least n cells. ([full text](../src/esolangs/languages/smallfuck/language.toml))<br>**dumps_extent:** Tape: [{answer}]{length - 1: 0} |
| Smu | `'101'` (`char_stream`) | page input: One input bit per run, read from bytes low bit first; output bits pack the same way, a partial byte zero-padded at halt. ([full text](../src/esolangs/languages/smu/language.toml)) | `0` | `1` | printed | — |
| Sonata | `'101'` (`char_stream`) | page input: The input, less one trailing newline, is the initial string; the final string prints at halt. | `=0` | `=1` | page output at halt | — |
| StackFlow | setters `0` / `1` | — | `0` | `1` | printed | — |
| Stisp | setters `0` / `1` | — | `0` | `1` | page output at halt | — |
| Subleq | `'101'` (`char_stream`) | page input: Byte I/O as above; EOF on a read raises. | `0` | `1` | printed | — |
| Suffolk | `'101'` (`char_stream`) | page input: Each `,` reads the next character and adds its code to the accumulator; `.` prints the accumulator minus one. | `0` | `1` | printed | — |
| Taglate | `'101'` (`char_stream`) | page input: `h` reads a character and `i` prints one. | `0` | `1` | printed | — |
| Thue | `'1\n0\n1'` (`line_per_bit`) | page input: A `:::` rule reads a line; `~` prints its text. | `0` | `1` | printed | — |
| Trill Gag | setters `0` / `2` | 0 / 2: 2 is the least nonzero item this construction reads, since an item of 1 shifts the pointer's parity and breaks the readout. ([full text](../src/esolangs/languages/trill_gag/language.toml)) | `Queue: 0 0 0 0 0 0 6`<br>`Pointer: 0` | `Queue: 1 0 0 0 0 0 6`<br>`Pointer: 0` | dump (`Queue:` line) | — |
| Trml | setters `0` / `1` | — | `0` | `1` | printed | — |
| Tubes | `'101'` (`char_stream`) | page input: Input is characters; output is the digits printed. | `0` | `1` | printed | — |
| Turing Code | setters `0` / `1` | — | `[1]` | `[2]` | page output at halt | **answer_pair:** Not 0/1: the halting print drops zeros, so a 0 cell prints as [], and the least equal-width pair is [1] (false) and [2] (true). ([full text](../src/esolangs/languages/turing_code/language.toml))<br>**answer_width:** The tape prints bracketed without zeros, so [] is the only print under three characters and [1] and [2] are the least equal-width pair. ([full text](../src/esolangs/languages/turing_code/language.toml)) |
| Unary | `'101'` (`char_stream`) | page input: Character I/O as Brainfuck. | `halts` | `diverges` | halt/diverge | **answer_pair:** Not 0/1: source length is exponential in commands, so prints fit the caps only for copy tables; halting for 0, cycling for 1 fits all. ([full text](../src/esolangs/languages/unary/language.toml)) |
| Underload | setters `!` / `*` | Commands, not digits: after the frame's `()(~!)`, `!` leaves an empty string that keeps an entry and `*` joins it into `~!`, which drops one. ([full text](../src/esolangs/languages/underload/language.toml)) | `0` | `1` | printed | — |
| Unlambda | `'101'` (`char_stream`) | page input: `@` consumes the next Unicode character, including newlines. | `0` | `1` | printed | — |
| Unsquare | `'101'` (`char_stream`) | page input: `i` reads the next character: an ASCII digit pushes its value (`0` pushes 0), any other character its Unicode code, whitespace included. | `0` | `1` | printed | — |
| Vertical bar | setters `0` / `1` | — | `Tape: [0]`<br>`Counter: 0 8`<br>`Direction: right` | `Tape: [1]`<br>`Counter: 0 4`<br>`Direction: right` | dump (`Tape:` line) | — |
| Very logical esolang | `'101'` (`char_stream`) | page input: The input is a string of `0`/`1` characters, ended by a newline or EOF. | `0` | `1` | printed | — |
| Vines | setters `0` / `1` | — | `Memory: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0` | `Memory: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1` | dump (`Memory:` line) | — |
| Whitespace | `'1\n0\n1'` (`line_per_bit`) | page input: A read pops a heap address and stores the character code or the signed ASCII decimal integer on one whole line. | `0` | `1` | printed | — |
| Would you rather read IRC logs while dying in a trench or die in a trench while reading IRC logs? | `'101'` (`char_stream`) | page input: `?` reads one character, `0` or `1`; at EOF it pushes 0. | `0` | `1` | printed | — |

Input caps (`describe().generator_max_inputs`): Befunge at 13, Malbolge at 17, Unary at 9; every other generator takes any n.

<!-- IO-TABLE:END -->
