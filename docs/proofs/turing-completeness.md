# Turing completeness by two-counter machines

The wiki lists Collatz Multiverse, EGL, Fargo, IRC trench, Monotonic Boolfuck,
SendStuff, Shakespeare, SLOW ACV MAMMALIAN and Very logical esolang under
"Unknown computational class" and calls Bleh's Turing completeness "suspected, but not yet proven"
(read 2026-12-19). It also lists !dragon!eater!67!loves!eating!children!, under its
later name, as unknown. Combientièm is "probably Turing-complete or something",
and whether 2D-Reverse is, is disputed on its talk page. Qrain is known to
be Turing complete, and its page asks how few cells that takes. kxgxyo's
page says its instructions are "not established to be Turing-complete".

[The other languages](#the-other-languages) are the rest of the registry, apart from
Globe, whose [own proof](globe-turing.md) runs Turing machines, and the
[weaker ones](weaker-classes.md).
Each language here runs every two-counter machine.

A two-counter machine has counters `a, b >= 0` and finitely many states. A
state either increments a counter and goes to `j`, or tests one: if it is
positive, decrement and go to `j`, else go to `k`. Whether such a machine halts
is undecidable (Minsky 1967), and it simulates any Turing machine with its
input encoded in `a`.

Each section gives the form that holds whenever the program is about to run
state `i`. One state's code takes that form to the form of the next state, so
by induction the program follows the machine step for step, and stops iff it
halts.

**What is assumed.** Integers, strings, tapes, arrays, stacks, layers and
recursion depth have no limit. The Bleh page asks for tail calls not to
overflow; the others set no bound. An implementation that caps them is finite,
like any other.

**What is run.** Each language's `test_*_class.py` holds its compiler and
runs seeded machines against a
[simulator](../../tests/support/counter_machine.py). At most 300 are tried, and 161 of
those halt within 300 steps. Slow languages try fewer, or only machines that halt
within 6 steps. States are added to print the halting counters. A language with no
digits to print has its final counters read off and compared. A machine that never
halts must use up its budget. Where languages share a way to write the machine and only
spell its steps, one of them does this for all.

Every one agrees, and every compiler that is run gives wrong answers when a test's two
exits are swapped. [Most also run Turing machines fast](efficiency.md), and
[some need only one number](fewest-resources.md). Line's and Unary's programs for a whole machine are too large to run,
so [their tests](#bits-on-a-tape) differ.

## Bleh

Counter `v` is the string `1^v`, and state `i` is a function `si(a, b)`.

| State | Function |
| --- | --- |
| increment `a`, go to `j` | `si : a, b = sj([1, a], b);` |
| test `a`, go to `j` or `k` | `si : [_, a..], b = sj(a, b) : [], b = sk([], b);` |
| halt | `sh : _, _ = [];` |

`[_, a..]` matches a string of at least one bit and binds the rest, `1^(a-1)`;
it fails on the empty string, the one string `[]` matches. So the counter
picks the branch. Delaying an argument changes no value: it is made of
literals, concatenations and matched rests, none of which loops or prints.

## Collatz Multiverse

Counter `v` is held as `2v + 1`. A line multiplies and adds only when its
target is odd or zero, and this stays odd, so `a = one x + two` always adds 1 to
the counter and `a = one x + step` with `step = -2` always takes 1 off.

A test of `a` in state `i` is three lines, with `z` a variable never set:

1. `none = z x + isOne[a]`. Only `isOne[1]` is set, to 1, so `none` is 1 iff
   the counter is 0. It is always 0 or 1, so this line never halves it.
2. `a = one x + step[none]`, where `step[0] = -2` and `step[1] = 0`.
3. `lineNumber = z x + go[none]`, with a `go` array for each state.

A jump sits on an odd line, or it would halve the line number; an unused line
before it fixes the parity. `go` holds the line before the target, since the
pointer then moves on. If it did not, the constants would be one higher.

Constants come from `negativeOne`. An odd `n > 1` is `2m + 1` or `2m - 1` for an
odd `m`, so doubling steps reach it through odd values only, and an even one is
an odd one plus 1. The address constants lie in the header they help to size;
unused lines pad it to the least length that holds them, which exists because
a constant takes `O(log n)` lines.

## EGL

A one-row grid holds a flag for each state, `run`, the counters, and cells
`spare` and `test`. Between states exactly one flag is 1, the current state's,
and `spare = test = 0`.

The program is one loop on `run` around a loop on each flag in turn. A flag's
loop clears the flag, does the state's work and sets the flag of the next
state, which runs later in this pass or in the next one. The halting flag's loop
clears `run`.

A loop on a counter ends only at 0, so a test of `a` works on a copy:

1. Set `test` to 1 and add 1 to flag `k`.
2. Move `a` to `spare`, then move it back one at a time. Inside that second
   loop, a loop on `test` clears `test`, takes 1 off `a`, and replaces
   flag `k` by flag `j`.
3. Clear `test`.

Step 2's inner loop runs once if `a > 0` and never if `a = 0`. Every `)` is
reached on the cell its `(` was, so it does not matter which of the two a loop
tests. No cell goes below 0 and no move leaves the grid.

## Fargo

State `i` is the number `2^i` and counter `v` is `2^v`. The program is one
recursive function `step s a b`, whose code joins an arm for each state with
`|`:

| State | Arm |
| --- | --- |
| increment `a`, go to `j` | `: & s 2^i step 2^j > a b` |
| test `a`, go to `j` or `k` | `: & s 2^i \| : < a step 2^j < a b : & a 1 step 2^k a b` |

Literals are written in binary. `: x y` evaluates `y` only if `x` is nonzero,
which the page's truth machine needs. `> a` doubles and `< a` halves.
`< a` is nonzero iff the counter is positive, and `& a 1` iff it is 0. So a call
makes one further call if `s` is a state, and none if the machine has halted.
When that call returns, the arms after it still test the old `s` and `a`, and do
nothing.

## IRC trench

Layer 0 holds a number `a` as `1^a` on the bit stack. The layers above hold an
odometer, which supplies the second register.

**The odometer.** Layer 0 resumes layer 1, then a *tick* is `^!`: layer 1 moves a
cell and is executed. Every upper layer walks the same ring of 30 cells, with
`` ` `` at its corners and, in order, `,` `^` `!` `.`. Going round once, a layer
resumes the next one, moves it a cell, executes it and halts it. That is one tick
for the next layer, so layer `k` ticks once in `30^(k-1)` ticks. `,` always finds
its layer halted and `.` finds it running, so no skip fires above layer 0.

**The ramp.** A layer starts on a ramp of seven `1`s left of the ring. While
layer `k` is there, all below it are on the ring, which pushes no 1. So the stack
gets a 1 exactly every `G = 30^(k-1)` ticks: layer 0 can measure `G` ticks. It
marks the stack with `10` before a tick to see what the tick pushed.

A track that only moves ahead cannot join itself, so the layer leaves the ramp
by a *wide tick*, `^^^^^!!!!!`. The ring's corners, `^` and `!` are 5 cells apart.
There a lower layer does its work five times, and five turns are one turn. So all
stay on those cells, and layer `k` moves 5 cells at once, from the end of the ramp
over the corner onto the ring. The `0` it lands on tells layer 0 to stop. The
lower layers pass that cell only in plain ticks, where layer 0 drops the 0.

**Arithmetic.** From one ramp cell to the next, pop `a` while ticking `f(a)`
times, then push a 1 for each further tick before the ramp: `G - 1 - f(a)` of
them. Doing this again with `f` the identity leaves `f(a)`. Popping `m` at a time
gives `f(a) = ma` or `a / m`, and the place where the stack runs out gives
`a mod m`.

So `a = 2^x 3^y` holds both counters (Minsky 1967): an increment multiplies, a
test finds the remainder, and a decrement divides. `f(a) < G` is needed. The ramp
has room for three operations, which multiply `a` by at most 27, and the next
layer multiplies `G` by 30, so it holds throughout if it holds at the start, where
idle rounds see to it.

## Monotonic Boolfuck

Bits are never cleared, so each step writes a new *record* right of the last.
A record is a live bit, a bit that stays 0, for each counter an *up* and a *down*
bit, and a bit for each state. Live records are consecutive from the first, and
the newest has one state bit set. A counter's ups fill records from the first on
and so do its downs; its value is the number of ups less the number of downs.

`[>...>]`, moving one record at a time, ends just past the last live record, and
its mirror image just before the first. From there a like loop finds the first
record whose up, or down, is 0.

- Increment: set the first 0 among the ups.
- Test: go to the first record with no down. Its up is 1 iff the counter is
  positive. If so, set its down.

Either way, then go to the new record and set its live and next-state bits; to
halt, leave it 0. Each `]` is reached on a cell that is 0 if its loop should end,
because the pointer has moved on to a record nothing has written to. There are
never more ups than records, so the first 0 is at most the new one.

## SendStuff

The page asks for a proof either way, and the talk page doubts one: a number is
sent on alone, and only `Subtract` and a zero divisor stop it. But one number can
be a row of cells, and three commands apply a rule to all of them at once:

1. `Interleave 0`, `i` times, puts `2^i - 1` zeros between bits.
2. `Multiply m` adds copies of that, shifted by the places of the 1s in `m`. Each
   gap then holds sums of chosen bits at chosen distances, with room for carries.
3. `LeftHalf` and `RightHalf` keep the odd and even places, so a chain of them
   keeps the places congruent to any `r` modulo any power of 2.

**Products.** Weight `d` bits to total `2^t`. Bit `t` of their sum is 1 iff all of
them are, so it is their product. Gaps wide enough for a lane for each wanted
product give all of them for every bit of the row.

**Cells.** A cell is `w` bits, `w` a power of 2. It starts with two 1s, and no
other two are adjacent. Every product includes both, so it is 0 except where a
cell starts.

**Sums.** Spread again and multiply to send each product to the places it
belongs, in its own cell or a neighbour. All lanes of a cell lie at different
places modulo the lanes' total width, so only the chosen one lands where the next
halvings look, and the low bit kept is the sum mod 2. `DivideBy 2^(3w)` undoes
the drift, as nothing lies left of the first cell.

Any rule on a cell and its neighbours that maps zeros to zeros is such a sum of
products. So one loop, `>loop(Subtract 1 >(Add 1 ... >loop))`, runs any
one-dimensional cellular automaton with a blank background, and stops iff all
cells become blank.

**The machine.** Cells hold a mark for each counter, 1 in the first `a` and the
first `b` cells, and a head for each state. An increment's head walks right to the
first cell without a mark and sets it, starting a new cell if it must. A test's
head goes to state `k` at once if the first cell has no mark; otherwise it walks to
the last mark and clears it. Then it walks back to the first cell as state `j`. The
halted head walks right clearing every cell, so the number becomes 0 and
`Subtract 1` sends nothing. To print in state `i`, a side chain picks out that head
and sends it through `Subtract 1` and `Constant` to `Output`.

## Shakespeare

Romeo and Juliet hold the counters and state `i` is scene `i + 2` of one act,
both on stage.

- Increment Romeo: `Juliet: You are the sum of yourself and a joy.`, then
  `Let us proceed to scene J.`
- Test Romeo: `Romeo: Am I better than nothing? If not, let us proceed to
  scene K.`, then Juliet makes him `the sum of yourself and a pig` (-1) and
  proceeds to scene J.

Scene 1 sets the counters and the last scene is empty. No stack is used. The
page argues this by converting brainfuck, with "More information needed".

## SLOW ACV MAMMALIAN

Run as the page says, with cells modulo 256 and `EXCRETE` modulo 255. Either
reading of where `LEAPFROG` resumes works.

`SEED` adds a known constant to each array's first cell and changes nothing else.
So the first cells are known at every point of the program, up to a multiple of
256 `SEED`s, and can be set to what the next command needs. `SPRINT` with
`x = 0` then goes to any array.

**Counters.** Counter `v` is the array `3, 2, ..., 2` of length `v + 3`, next to a
home array `0, 0, 1, 1`. `DIGEST` at home makes `x` 2 or 3, by the first cell, and
`SPRINT` then moves one array right with `x` kept.

- Increment: with `x = 2`, `EXCRETE`.
- Decrement: `CONSUME` takes a 2 from the middle.
- Test: with `x = 3`, `SPRINT` moves 2 right if the array has an item 3, that is
  if `v > 0`, and otherwise does nothing. `EXCRETE` sets `x` to 0 in either place. A
  `SPRINT` from there goes to the address array if `v = 0`, else to an array that
  is all zeros, where `LEAPFROG` does nothing.

**Jumps.** `DIGEST` with `x = 0` on the address array gives its sum, which may
pass 255, and `LEAPFROG` jumps there. Its items are pushed by `DIGEST` and
`EXCRETE` with the first cell set to suit. A sum only grows until the array is
emptied, so jumps go forward, except one at the end of the program, made after
emptying, that returns to the start.

**The loop.** The program is one loop over the states' blocks. A third counter
holds how many blocks to skip: each block takes 1 off it, and runs if it was 0,
then sets it to the distance to the next state's block. The halting state's block
jumps past the end. Every way to a label leaves the address array with the
same length and sum, so one sequence of `CONSUME`s empties it.

## Very logical esolang

The basis `C, G, I, L, O` gives `B = C(G(CC)(GI))` and `M = LI`, as the page
shows, and so `W = C(BM(CC))` and `S = B(BW)(BBC)`. With `B`, `C`, `I` and `S` every
function that uses each of its arguments is a term. These compute every
computable function (Church 1941); this section gives a direct compiler.

**Dropping.** No term can be discarded. But `drop = \x. x I I ... I`, with enough
`I`s, takes each term dropped here to `I`, so `drop x y` goes to `y`. The terms are
counters, state names and state codes. The two printing combinators cannot be
dropped without printing, so they are passed along as `e` and `o`.

**Counters.** `zero = \z p. drop p z` and `more n = \z p. drop z (p n)`. So
`v z p` goes to `z` if `v` is 0, and to `p` applied to `v - 1` if not.

**States.** State `i` is named by the function that takes the codes of all states
to the `i`-th, dropping the rest. The driver is
`s = \s e o k a b. k code0 ... codeh s e o a b`, and `s s e o k a b` runs the
state named `k`. The codes take `s e o a b` to:

| State | Term |
| --- | --- |
| increment `a`, go to `j` | `s s e o j (more a) b` |
| test `a`, go to `j` or `k` | `a empty full s e o b` |
| print 0, go to `j` | `e (s s e o j a b)` |
| halt | `\z. z s e o a b` |

Here `empty = \s e o b. s s e o k zero b` and `full = \n s e o b. s s e o j n b`.
They hold no free `s`, `e` or `o`, so the one not taken can be dropped.

The leftmost reduction follows the machine state by state. The halting term lacks
an argument and its parts have normal forms, so the run stops iff the machine
halts. Our interpreter also runs a `0` or `1` left alone in an argument, so each
halting run ends by printing `01`, for the unused `e` and `o`.

## !dragon!eater!67!loves!eating!children!

The start queue holds a fixed row of queues: the two counters, as many empty
queues as their value, then a flag for each state and a run flag, nonempty if set.
`.` turns the row, so the program always knows which item is in front. `v!^` adds 1
to the front item and `v,^` takes 1 off. The cursor never goes above the start
queue.

The program is one loop on the run flag around a loop on each state's flag, which
clears the flag, does the state's work and sets the next one. Each loop turns the
row back to its item before its `]`.

A test of `a` sets flag `k`, then uses `:` to put a copy of `a` next to it, and loops
on the copy. The body replaces the copy by an empty queue, so it runs once if
`a > 0` and never if `a = 0`. It takes 1 off `a`, clears flag `k` and sets flag `j`.
Then `,` drops the copy. The halting flag's loop clears the run flag.

## Combientièm

Characters that no definition covers do nothing in Interp mode and are copied in
Comp mode. Counter `v` is the text `1^v 0`, as what `a` or `b` does in Interp mode.

**Reading a counter.** Let `1` mean `Mq` and run the counter, then `D`. If
`v > 0`, the first `1` becomes `Mq`, which points at `(q, Comp)` and enters Comp mode.
There the rest, `1^(v-1) 0`, is copied, and `D` ends it. So `q` holds `v - 1`. If
`v = 0`, the first character is the `0`, whose own definition runs instead.

- Increment: `1` means `Mq11` and `0` means `Mq10`, so `q` gets `v + 1`.
- Test: first let `J` run state `j`. `1` means `Mq`, and `0` makes `J` run state
  `k` and then does `Mq0`.

**Writing it back.** Now let `1` mean `R1D` and `0` mean `R0D`. In Comp mode `q` runs
its text in Interp mode, where each character appends itself to the current
definition, so `NaqD` gives `a` that text.

**States.** A state is a character defined as its code, whose last character is the
next state's, or `J`. So the continuation does not grow from state to state. The
halting state's code names no state, and the run ends when it does. `L` quotes the
characters that would act while a definition is compiled.

## 2D-Reverse

Both counters are one value, `(a, b)`, under memory pointer 2, which never moves. The
cell under pointer 1 is fresh, `(0, 0)`.

**A state's code** runs east. `s` brings the counters under pointer 1. There `+` adds 1
to `a`. `C` turns the pair by a quarter, so with the right number before and after,
the same `+` changes `b`, or subtracts. `x` sends the program pointer south if the
horizontal value is 0 and north if not, which is the test. `s` then puts the
counters back and leaves pointer 1 a zero cell again.

**Joining paths.** Every command can be undone, so two paths cannot simply meet.
But `x` is a `\` on a zero and a `/` on a nonzero value: a path from the north with a
zero leaves it east, and so does one from the south with a nonzero value. So each
way into a state but the first does `+` on the fresh cell, and an `x` joins it to
those before. `1` then moves pointer 1 to the next cell. The cells behind it record
which way was taken each time; the memory for that is the infinite plane.

Mirrors lead each path along columns and rows of its own, which cross others only
on blank cells. `@` halts.

This answers the talk page's objection that only a few values can be held: a
value is unbounded, and one pair of them is enough.

## Qrain

The page asks: "since the queues in Qrain can be infinitely long, how few cells does
it need for a Turing-completeness proof?" One, which is the least possible, as every
command but a move acts on the current cell. The program has no `>` or `<`.

**Copying.** With one bit in the output bitstream, `+` enqueues the front bit if that
bit is 1 and its inverse if it is 0. While the queue holds at least 8 bits, `.` drops 8,
leaves the last of them as the output's one bit, and prints a byte. The setup uses
that. After it the bit is 1 and the program has no more `.`.

**The queue** between two operations, with `n` states, in state `s`, is

    1^(s+1) 0 1^(a+1) 0 1^(b+1) 0^(2n+5)

`[+-]` moves a run of 1s to the back, whatever its length. Runs of 0s have lengths the
program knows, so it can replace them by others. A run of 1s is never empty, so
each pass can write as many runs as it reads, which is the most that copying allows.

**Setup.** While `+` inverts, `1^9 0^9` can be built from nothing. A `.` on a run of 1s
switches to copying, and then `+` adds a run of 1s at the end. After the first run has
moved on, a `.` on 0s switches back, and `+` again adds a run. That makes two more
each time, so six after two rounds. A pass of copying sets their lengths.

**An operation.**

1. `+` leaves a 1 at the back, to be replaced later. Then nested tests take 1s off the
   state's run. At depth `s` the run is used up, and the code there belongs to `s`.
2. The counters move to the back. An increment is an extra `+`. A test of `a` does
   `+-`, then `[`. If the front is still 1, `a > 0`, and the code there drops a 1.
   If not, the 1 that was moved is already the empty counter.
3. The front is now the 0s, then the 1 from step 1. The next state is known from the
   place in the code, so that 1 becomes the new state's run. The counters move once
   more, behind it.

**Leaving a bracket.** `]` needs a 0 in front, and the code after it must not run the
other case. So step 3 puts some of the 0s in front of the new state. Each level
on the way out moves one to the back and finds another, which skips its other case. The
number is fixed by the place in the code, so the last level uses up the 0s, and
the main loop's `]` sees a 1. For the halting state there is one 0 more, and the loop
ends. The test of `a` or `b` leaves its bracket the same way.

## kxgxyo

The stack holds one number `N = 2^a 3^b` and above it the state's number. An increment
multiplies by 2 or 3: `g x`, or `g g x x`. A decrement has to divide, though a number
reaches the one below only by being added to it.

**States.** The program is one loop around a case for each state; state 0 ends it. Case
`i` copies the state, takes off `i` and ends with 0 on top if the state is another one.
A test of the top `t` works on a copy: a loop that a 0 skips drops it and pushes
constants, which tell the two ways apart. So any finite control works over the stack.

**Remainders.** Take 1 off a copy of `v` until it is 0, with the count mod `M` in the
state. The sign of `v` has to be known. `v` stays.

**Dividing.** This turns `N > 0`, a multiple of `D`, into `-N/D`. For `D >= 2` let
`M = D`. For `D = 1` let `M = 2` and double `N` first. So `N = M J`, with `J = N/D` for
the `N` given.

1. Push a copy of `N` plus 1, then copies less `M` each time, down to 1. The stack is
   `N, MJ + 1, ..., M + 1, 1`.
2. Add -2 to the top, which makes it `v_0 = -1`.
3. Replace `v` by `(M + 1) v - 2` and add it to the number below. From `v_j = -(j + 1)`
   and the item `M(j + 1) + 1` this gives `v_(j+1) = -(j + 2)`.
4. Before each round compare `v` mod `M` with what `-(j + 1)` gives. The state holds `j`
   mod `M`. The items are 1 mod `M` and `N` is 0, so the two differ exactly when
   `N` has been added, after the item `j = J`.
5. Then `v = N - (M + 1)(J + 1) - 2 = -J - M - 3`. Add `M + 3`.

With every constant negated the same code turns `-n` into `n/D`. So a decrement divides
by 2 or 3 and then by -1, if the remainder is 0, and changes nothing otherwise.

This uses negative literals, and that `z` leaves the 0 it skips on. Both are the
interpreter's readings.

## The other languages

Most of these pages claim Turing completeness, with a sketch or without one. Three
results are new:

- **Forbin** is called a "bounded-storage machine", since its variables hold single
  bits. But functions are passed as arguments, and a chain of them holds a counter.
- **oBrainfuck** has "Decide Turing completeness" on its to-do list. It is.
- **Backstroke**'s page sketches a compiler from four-counter machines without
  writing it out.

The tables give how a program holds the counters `a` and `b` and how it tests one.

### Counters as numbers

| Language | Counters | Test and jump |
| --- | --- | --- |
| 1 + i | under the state on the stack, which rolls | `(` `)` hold a value at the bottom while `?` picks one of two functions by it |
| 3x | variables; an unset one reads as 3 | loops on a variable |
| 6-5 | cells 0 and 1 | `70` skips a jump if the cell is 0. Markers past `Z` go on through the character codes, without the small letters, as `a` means `A` |
| Algebraic Programming Language | a function's arguments | `(a & s(a - 1, b)) \| t(a, b)`, as `s` never returns 0 |
| Blindfolded Arithmetic | `a` and `b`, with the state in `e` | `1 / x` is 1 for `x = 1` and 0 above, so each state's work is multiplied by whether it is the state |
| Caballo | under the state on a stack of stacks | nested loops take 1 off the state each |
| Chicken | cells after the program | the conditional jump by an offset |
| Container | two containers | a container that sums a pulse and whether the counter is positive reaches 2 or not, one tick later |
| Eval | a row over the two stacks, after a string for each state | `?` skips one of two strings. A state's string puts itself back, goes to the next one and runs it |
| FALSE | `a` is how many 1s lie on the stack, `b` how deep a function has called itself | reaching a 0, and returning |
| Fish | the stack | `?` skips an arrow down; `.` jumps |
| INTERCAL | how often a variable is stashed | the variable is 1 on the first copy and 2 on the others, and `RESUME` by it returns to one of two places |
| Lorry | fuel in depots | taking 1 from an empty depot leaves the tank empty |
| Markont | how many orders buy a symbol at 2 | one more buys at 1, so a sale sets the price to 2 or 1 |
| OwO | cells 0 and 1 of seven | a flag is set by a loop that a 0 skips |
| Piet | the stack, under the state | `not`; each state's work is multiplied by whether it is the state, in one loop |
| Pilas | one on each stack, kept in step | loops while 0 |
| Q-BAL | `a` and `b` | the line number is a variable, so `(a != 0)` is added to it |
| Quassaunt | strings of 1s | `Ifdisjoint` picks a branch by whether the string is empty |
| S*bleq, Subleq | cells | taking 0 off a counter jumps if it is 0. The five variants work too. Where `b` takes the result, a counter `c` becomes `1 - c` or `-c`, and two of these change it by 1 |
| StackFlow | the height of two stacks, [three in all](stackflow-stacks.md) | the symbol that comes off, or the end |
| Suffolk | cells 0 and 1 | `!` adds 1 less the register but stops at 0, which gives complements |
| Unsquare | the stack | a loop that only a 0 skips |
| Whitespace | heap cells 0 and 1 | jump if zero |

### Counters as strings and queues

| Language | Held as | Test |
| --- | --- | --- |
| Bitdeque | `1^a 0 1^b` | the bit that comes off an end is put back if it is the 0 |
| Inject | `state:1^a2^b` in one line | two patterns, with and without the digit |
| moar cheese :3 | the queue `1^a 0 1^b 2` and a flag for each state | a symbol runs an instruction that the state has just defined |
| Nybbleist | the queue `1^a 2 1^b` | a 1 is odd and the 2 even |
| Slashes (`///`) | `1^a [state] 2^b` after the program | two rules. A round ends by writing the program again, from a copy of its text in a code that no rule matches |
| Smu | strings of `+` ending in `\|` | the symbol that comes off ends the name of the next code |
| Sonata | `state\|1^a\|1^b` | two rules |
| Stisp | two lists of 1s | two rules |
| Taglate | a queue with a 0 before each variable's items | loops on the front item |
| Thue | `[1^a (state) 1^b]` | two rules, one with the bracket |
| Trml | `[1^a q 1^b]` | two rules, one with the bracket |

**Taglate.** Nothing but `h` and `t` makes the queue longer, and `h` uses up input. `t`
replaces the queue by the text of a URL that holds it. With each item below 10, this
has a group of three characters for each item, 47 characters before them and 13 after.
Two of the 47 and the 13 make five more groups. Adding up each group and taking off
what a 0 gives leaves every item as it was and five more at the end. So a counter `n`
is `5n` items. The rest of the 47 go.

### Counters as exponents

One number holds `2^a 3^b`. An increment multiplies, and a test divides.

- **FRACTRAN:** a prime for each state, and one to arrive by, so that a state can follow
  itself.
- **Emblema:** one register counts up to the other in steps of 2 or 3, and they meet
  between two steps if it does not divide.
- **REFRACTRAN:** a run goes down its list of fractions and up again. A prime that is there only
  for a moment makes a pair of fractions act on the way down and do nothing on the way up.
  Primes 3 and 5 hold the counters, and 2 a history: which of the ways into each state was
  taken, as digits.

### Bits on a tape

The loop "while this bit is 1" is enough with a tape that can grow. From a home cell that stays
0, flags for the states lie to the left, `a` is a row of 1s on cells 2, 4, 6, ..., and `b` one
on cells 3, 5, 7, .... A row ends at its first 0, so a loop that moves two cells finds
either end ([`bit_tape.py`](../../tests/support/bit_tape.py)). The program is one loop around a
loop on each flag.

- **Brainfuck**, **Boolfuck**, **Bit~**, **Nandypants**, **Painfuck** and **Dimensional**
  spell this directly. Dimensional only uses one dimension.
- **Circlefuck**'s tape is its own source, which is a circle. Moving right at the end puts two cells in.
- **ROTfuck** shifts each command as it runs. Each is spelled as eight steps, so that a
  character is always read at the same turn of the eight. Both directions work. In the forward one
  eight moves and changes never add up to a single one, so a bracket that does not jump is one of them.
- **Back**, **LaserFuck**, **Super SNUSP** and **Tubes** are grids.
  Loops nest, with a way back below each body. In the first three a mirror joins two ways:
  the cell tells them apart ([`mirror_loops.py`](../../tests/support/mirror_loops.py)).
- **Line** draws this as a path. The picture of a compiled machine takes minutes to trace, so
  the test draws Brainfuck programs with one loop after another and two inside a third.
- **Unary**'s program is a count of zeros, which spells Brainfuck in base 8. A compiled
  machine takes about `8^1000`, so the test runs what the zeros spell and checks the
  spelling for every program of up to four commands.

Languages that jump use the same rows with a list of steps
([`bit_steps.py`](../../tests/support/bit_steps.py)):

- **Turing Code** has a state for each step, and **BrainIf** a line for each value of a cell.
- **oBrainfuck**'s brackets cross: the first `]` ends the first `[`. Each block
  of the tape has a flag for each step. A step clears its flag, sets the next one's and
  jumps to a row of closing brackets, in which its own ends on a cell that is 0.

### Functions

A counter is a Scott numeral, a function that picks one of two arguments and gives it the
number less 1. The states are in a table that is given to itself, so each step ends in a
call of the next ([`lambda_machine.py`](../../tests/support/lambda_machine.py)).

- **Bruijndejx** writes the term as it is. **Kiss**, **Hot** and **1-866-025-4037** have
  it in `S`, `K` and `I`, which the last makes from its own combinators.
- **Unlambda** evaluates arguments first. So an endless state or a print must wait for
  an argument, and the translation keeps them waiting.
- **Yayimhere-like esolang II** has no combinator that drops an argument. What is not used goes into a
  chain that is passed along and ends up behind the end of the output.
- **Underload** has a counter as a program that takes two others off the stack and runs one.
- **Forbin** has a counter as a chain of functions `cell 1, (cell 1, ... (cell 0, 0))`. Each
  returns its flag for a 0 and the rest for a 1.

### Tag systems

**Cyclic tag**, **Bitwise Cyclic Tag** and **artppeice** go through a 6-tag system
([`tag_system.py`](../../tests/support/tag_system.py)), whose word is `2^a 3^b` units and a
head. To test for a factor 2 or 3 a unit has nine or eight symbols. Each step takes six, so the
place where it meets the head gives the remainder. Cook's encoding makes this a cyclic tag
system, and the units left at the halt are counted as they come off.

### Steps that can be undone

**Retrograde** only has steps with an inverse, as its page shows with a reversible
Bitfuck. Counters are the distance from a post to a mark on a tape. What a step
forgets, which way it came, is written on one more track at the place of a clock, which moves by 1
each round ([`reversible_tape.py`](../../tests/support/reversible_tape.py)).

**Backstroke**'s instructions permute those around them, so nothing is ever made or lost, and an
instruction can only tell blanks from others by being moved. The tape is to the left of the program,
with cells that are blank or `T = [(0) 1 3 2]`.

- *Moving.* One instruction moves the whole program by a group of four cells.
- *Testing.* One brings a cell, its own inverse and two others next to it. If the cell is `T` it
  runs and swaps the two. Then the inverse puts all back. This swaps two jumps, and the first
  runs.
- *Jumping.* An instruction swaps places with a blank somewhere else, and goes on there. The
  next instruction puts both back, so it has to know where the jump came from.
- *Joining.* Two ways meet if a cell tells them apart. Where a state can be entered
  from `k` others, which one is added to a history `h` as `h := k h + i`. So the tracks are `a`, `b`, `h` and a
  number to work with, each the distance between two `T`s.

### One endless pass

**A Painter Ant** and **`_@/"`** run one straight program again and again, where nothing branches but
the place of the head: a bit that is 1 moves it one cell further. What is written next
lands on the variable, or on a spare cell beside it. Cells that are always the same then bring
both places together. Moving the simulated head means turning a shift by one cell into a shift by a
whole block, which a row of fixed bits does
([`displacement.py`](../../tests/support/displacement.py)). A halted machine's pass changes nothing.
The first is tested by whether the ant ends where it began, the second by swapping cells.

### B-tapemark

A cell of the second grid is written once and then stays. So each step writes the counters anew, in rows
further down: a mark in the middle, one `3(a + 1)` columns to its right and one `3(b + 1)` to its
left.

- *Finding.* `?` on a blank swaps the grids, and the second one's blanks run until the next mark.
- *Testing.* A mark is `%`, with `\` below and `%` right of that. A `%` that runs on it going down
  comes back going right, and goes on down where there is no mark. A counter is 0 iff there is a mark three
  columns from the middle one.
- *Joining.* The same `%` leaves to the right whether it was reached going down on the mark's first
  cell, or going right on its second. So it joins two ways, which wires with mirrors lead to.

This is for the default reading of which marker moves after a swap. In the other one it is the
marker of the grid that ran the swap. Then a swap back runs the next command, on the far side of
the mark. So a mark has two more rows, steps are six rows apart, and a swap at the end of a join
leads both ways to the same cell.
