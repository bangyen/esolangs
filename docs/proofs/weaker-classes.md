# Languages below Turing completeness

Whether a program on a given finite input halts is decidable for each language
here. Readings are the ones in each interpreter's docstring.

| Language | Class | Why |
| --- | --- | --- |
| Befunge-93 | pushdown | one stack of 32-bit values, an 80x25 grid of bytes |
| BFStack | pushdown, [exactly](#one-stack-in-full) | one stack of bytes; `,` adds finitely many other values |
| Bifunge | pushdown, [exactly](#one-stack-in-full) | one stack of bits, a grid that never changes |
| Clockwise | [less than one counter](#clockwise), more than finite | one accumulator; the input queue only turns |
| Minsky Swap | one counter, [exactly](#minsky-swap) | no jump while both registers are large |
| COD | [by what it reads](#cod): finite on bits, more on large numbers | one counter for each cod, which a read overwrites |
| Decleq | finite | [below](#decleq) |
| IEBEL | finite | [its own proof](iebel-finite.md) |
| Malbolge | finite | 59,049 words and three registers, all of ten trits |
| Smallfuck | finite | one bit for each character of source, so `n` characters have at most `n^2 2^n` states |
| Vines | finite | [below](#vines) |
| Circuit Diagram | halting is the same for every input | [its own proof](circuit-diagram-halting.md) |
| CreativeScript v2 | total | no jump, so each line runs once |
| Deadfish, HQ9+ | total | each character runs once |
| Nope. | constant | the source is not read |

Those called finite have finitely many states, apart from the input left to read.
"Exactly" means that every machine of the class compiles as well. Befunge-93 is not
exact: its grid has room for finitely many programs.

The wiki has Decleq in its Turing complete category, which is wrong. For Befunge-93,
BFStack, Bifunge, Malbolge, Minsky Swap and CreativeScript v2 it claims the
class given here. For Clockwise it says that every one-counter machine translates,
which is wrong if the machine reads input.

## One stack

Let a step depend only on a control with finitely many values and the top `w` items
of a stack, which hold finitely many values too. Call those together the *key*.

**The run goes on forever iff the key at one step comes back at a later one, and the
stack was never lower in between.**

- If it does, no step in between read below the first `w` items. So the same steps
  follow the second time, and so on.
- If the run goes on forever, either some height comes back infinitely often with
  nothing lower after some point, or each height has a last visit. Take those
  steps. There are infinitely many and finitely many keys, so two share one.

So a run that is followed until it halts or such a pair shows up always ends. The
[check](../../tests/support/lasso.py) keeps the keys at the heights that nothing has
been lower than since.

| Language | Control | Top items |
| --- | --- | --- |
| Befunge-93 | pointer, heading, string mode, the grid | 3, for `p` |
| BFStack | command, open loops | 1 |
| Bifunge | pointer, heading, the bits of the byte being printed | 2 |
| Clockwise | pointer, heading, the input queue's place, the bits being printed, the value's last bit | its sign, or 0 |

The input is finite and a read past its end fails, so it only adds to the control.
Befunge-93's `?` is left out: with it the question is whether some run halts, which
is decidable for a pushdown automaton as well. Bifunge's grid does not wrap, so a
pointer that leaves it goes on forever.

## One stack in full

A one-stack machine has finitely many states and stack symbols. A state pushes a
symbol, pops one and goes on by what it was or that there was none, reads a bit and
goes on by it, or prints one.

**Bifunge.** A symbol is its bits with a 1 on top. An empty stack pops 0, so the top
bit tells whether there is a symbol. Each state has four rows and a column that leads
to them from above and below. Wires cross where the grid is empty, and the grid has no
limit.

**BFStack.** The state's number lies on top of the stack, as digits from 1 to 255, and
two 1s lie at the bottom. The loop `[`...`<<]` runs one state a round and ends at a 0.
The language has only loops, so going on by the top value takes a trick. Let
`B1`, ..., `Bm` be code that ends with a 0 on top, and put

```text
C(m) = -<[Bm]>        C(i) = -[C(i+1)]<[Bi]>
```

`C(1)` takes the top value `v` off and runs `Bv`. Say `C(i)` starts with `v - i + 1`.

- If `v = i`, the `-` leaves 0 and the loop is skipped. `<` takes the 0 off and shows
  the value below, which is never 0. So `Bi` runs, and leaves a 0.
- If `v > i`, the loop runs `C(i+1)`, which ends with two 0s on top, so the loop ends.
  `<` leaves the other one, and `Bi` is skipped.

Either way `>` then makes it two 0s. `Bi` starts with the value below the one taken
off, so it can go on by that one the same way: first the digits, then the symbol.

## Clockwise

The pointer turns right at `R`, at `?` if the accumulator is not 0 and at `!` if it is.
A read `.` replaces the accumulator's last bit, and the input starts again at its end.

**While the accumulator is not 0, each step is one-to-one on places** (a cell and a heading):
the cell left decides the turn, and a turn is undone by the opposite one. So two places
never lead to the same one. A stretch
of steps with it not 0 runs through different places until it ends, or around one
fixed cycle. In a one-counter machine two states may lead to the same one at any
height.

**Some one-counter machine has no such program.** Let `x`, `y`, `z` be different
ASCII characters. The machine that halts on `x^p y x^q z` iff `p = q` counts the first run up and
the second down. Suppose a program does that.

1. Take a stretch that runs around a cycle. If it has an `S`, the accumulator is 0 within
   a round. If it has no `.`, each round adds the same.
2. Otherwise let it have `c` reads. Let the accumulator be `2k + b` after a read that
   gave `b`. The steps to the next read add a fixed number and the read replaces the
   last bit, so `k` changes by an amount that depends on `b` and on which of the `c` reads
   it was. An ASCII character has 7 bits. Within a run of `x` the pair of the read's number
   mod `c` and the bit's mod 7 moves by `(1, 1)`, and `y`, `z` are 7 bits long as
   well. So all runs of `x` in the stretch go through the same pairs, and each
   `lcm(c, 7)` reads within one change `k` by the same `d`.
3. A stretch starts at 1 or -1 and keeps its sign, since a step changes the accumulator by at
   most 1. Let it be 1; for -1 the two signs of `d` change places. If `d > 0`, long runs
   raise the accumulator by more than `y` and `z` can lower it, so it never comes back to
   0 from above some bound. If `d < 0`, it falls in each run and passes no bound. If
   `d = 0`, a run changes it by a bounded amount. After `c` times the whole input
   the pairs are the same again, so it grows forever or stays below a bound.
   A stretch that halts or leaves the grid does so in its first round.
4. So if `p` and `q` are large, a run that halts stays below a bound `B` that does not
   depend on them. Then it is a run of a finite machine, with some number `M` of states
   before a character's first bit. A character takes each state to a fixed one, so for
   `q >= M` each passage over `x^q` ends as one over `x^(q + M!)` does.
5. So the program halts on `x^p y x^(p + M!) z` too, for large `p`. Contradiction.

The proof needs characters of equal length. The interpreter gives a character past ASCII 8 bits or
more, so for `x = \xaa` two runs of `x` can change `k` by different amounts: a program in the test
halts with `p = q` and no bound on the accumulator. Whether one tells `p = q` there is open.

Both the machine and the program may go on forever when `p` and `q` differ. The
machine can also be given the input again and again.

**It is more than a finite machine.** This one halts on `3^i 0^j` iff `i <= j`, for
`i, j >= 1`, which is not a regular set. A round adds 2 for a `3` and takes off 2 for a `0`.

```text
 .?.....+.-.R

R ?         R
```

## Minsky Swap

`~` takes 1 off a positive register and goes on to the next command. It jumps only
if the register is 0. `*` changes which register is meant.

Let the program have `L` commands. If both registers are `L` or more, no jump
happens before the end, so it halts. So in a run that goes on forever one register
is below `L` at each step. With that register in the control, the other is a stack of
one symbol, until they change places. The check follows both cases at once.

The page gives this argument. Its talk page's idea of a Turing complete version needs
jumps that this language does not have.

Every one-counter machine, started at some `n`, compiles. The first register is the
counter and the second stays 0, where `~` jumps and changes nothing. Each state starts with the
second one meant. An increment is `*+*~`. A test is `*~*~`: at 0 its first `~`
jumps, to just after the next state's first `*`, and else its second one does.

## COD

Each cod is a one-counter machine ([halting is decidable](cod-halting-decidable.md)), but
a read overwrites the counter, and cods can only share the input, race or meet, which
raises. So the class depends on the numbers read. All programs named here are in
[`cod_compiler.py`](../../src/esolangs/languages/cod/tests/cod_compiler.py).

| Input | What COD can tell |
| --- | --- |
| numbers from a finite set, then an end mark | exactly the regular languages |
| one number `v >= 0` | exactly the eventually periodic sets |
| `k` numbers | only semilinear relations, and not all of them |

A *strand* is the path of one cod, with one copy followed at each `+`. A value is
*large* if its size is more than the number of states (cell and heading). A strand with
a large value passes no zero test until it has come down again. So it dies within a
fixed time whatever the value, or goes around a cycle that changes the value by a fixed
amount a round. In a cycle it stays forever, or gets near 0 after a time
proportional to the value.

**A finite set of numbers: at most regular.** The inputs on which a program halts are meant;
a failure is not a halt. What descends from one read, each cod followed until it reads again,
depends only on the number, the place and the time since. Let it neither fail nor meet itself.

1. A strand that never dies ends up in a cycle, and sends off copies at the same places
   in each round. If those lived ever longer, or forever, there would in time be more
   cods than cells, and two would meet. So they die within a fixed time, and the
   places taken are periodic from some time on.
2. So the descendants of a read have finitely many situations, apart from values that no
   longer matter. Each read with a living descendant holds a cell, so there are at most
   as many such reads as cells. Their situations, with the order of the cods, are the
   states of a finite automaton, and they tell who reads next and who meets.

**At least regular.** `automaton` compiles any finite automaton over 0 and 1 that ends at
a 2: the program halts iff it accepts. One wire runs past every state's read and back to
its start. A cod's value is its next state's number, and each read lets in only its own. The
reader goes back to the wire with the new state as its value. `+` also sends
copies the wrong way. They carry known values, so a `<` placed where that value is 0 kills them.

So COD cannot compare the numbers of 0s and 1s in its input, which a one-counter
machine does.

**One number.** `classify` prints 1 if `v` is in a given eventually periodic set and 0 if
not, and halts. A copy of `v` for each residue `r` goes back and forth, and gets out iff it
is 0 at one end, which is iff `v` has that residue. By the next paragraph no other set can be
told.

**`k` numbers: at most semilinear.** Run the [halting proof](cod-halting-decidable.md) with the
numbers as unknowns. The time of the next event, and each cod's place and
value then, are Presburger-definable from those after the last event: the automaton also
writes a letter for each `)` and `(`, so the relation of start value, time and
value is semilinear. Up to a meeting there are no more cods than cells, so they form a
bounded tuple, kept in order. Take a print as an event as well. There are at most `k` reads,
and a given answer has finitely many prints, so the tuples on which the program prints it and
halts are semilinear too. No program tells whether `a * b = c`.

**Not all of them.** For odd `y` and `z` and even `x`, read in the order
`x`, `y`, `z`, the program `total` tells whether `x = y + z`. One cod counts off `x`, `y` and
`z` in turn, and two copies of `x` take twice as long over it. But no program
tells whether `z = x + y`, not even for such parities.

1. Say one does: it has finitely many answers, and for `z = x + y` it halts with one that
   no other `z` gets. Let `x` and `y` be large and `z = x + y`. In a run that
   halts no strand stays in a cycle. So one with a large value `v` dies within a fixed
   time, or gets near 0 after `r * v` ticks, up to a constant, with one of finitely many rates
   `r > 0`: a cycle's length over its change. Call that its end.
2. Let `N` be even and a multiple of `c * l` for each cycle's change `c` and each
   cycle's length `l`. Adding `N` to `z` puts more rounds into the cycles of `z`'s
   strands and moves their ends by `r * N`, a multiple of every cycle's length. `N` does not depend
   on `x` and `y`. If no other strand ends or starts within a constant, larger than every
   `r * N`, of the end of a strand of `z`, the same cods meet and the same prints
   come in the same order: at both ends the others are at the same places in their
   cycles. The answer is the same, and wrong.
3. So for all large `x` and `y`, some strand of `z` ends within a constant of the end
   `E` of a strand not of `z`: `Tz + r(x + y) = E`, up to a constant. `Ty` and `Tz` are the times of the
   reads. A read comes at a constant time or soon after a strand's end, or after another
   read by a constant. So `Ty` is `ax` or a constant, and
   `Tz` is `bx`, `Ty + cy` or a constant. `E` is `dx`, `Ty + ey` or a constant.
4. Which strand comes first may depend on `x` and `y`, but there are finitely many such equations. Each that is not an identity in `x` and `y` holds only near
   a line, and finitely many lines leave large `x` and `y` uncovered. So one is an identity.
   The left side has `y` in it, so `E = Ty + ey`. If `Tz = Ty + cy`, then `rx` is
   left over. Otherwise the `x` in it gives `Tz = Ty - rx`, up to a constant. But
   `Tz >= Ty`, since the numbers are read in order. Contradiction.

**More than one stack.** [`sorter`](../../src/esolangs/languages/cod/tests/test_cod_class.py)
reads three different odd numbers with three cods and prints which is the least, the
middle and the greatest, in that order. Each loses 2 in a round of 44 ticks. All three
read on the same tick, and their ways in and out differ by at most 38, so a lesser number
is printed first. A one-stack machine that reads the numbers in unary, one after the
other, cannot do this: the triples with `i < j < k` would make a context-free language,
and they do not.

So COD is neither weaker nor stronger than a one-counter or a one-stack machine. Which
semilinear relations it can tell is open.

For one-stack machines it is decidable whether some input makes them halt. For COD it
[is not](cod-emptiness-undecidable.md), though it is for each given input.

## Decleq

`a b c` sets `b` to `a - 1`. Every value written is 1 less than a value that was
there, so no value is ever above the greatest in the source or the input read so
far. A store that only grows up to an address is then bounded too.

Values can fall without end. But one below every address behaves as any other such
value: it is no cell, and the jump only asks whether it is at most 0. So put a floor
under the values, and finitely many states remain. A run goes on forever iff one
comes back.

## Vines

The seeds on the last line fix the size of the memory plane, so a source with `n`
cells of plane has at most `16^n` planes. A generation regrows every vine from the
seeds, takes at most as many steps as there are rows, and depends on the plane alone.
So a run that goes on forever repeats a plane.

The talk page asks whether Vines is total. It is not: this one reads a cell, negates
it and writes it back, so each generation differs from the last.

```text
    @
    o
    *
\   |
 1  0
```

## What is run

Befunge-93, BFStack, Bifunge, Clockwise, Decleq and Minsky Swap have a
`test_*_class.py` that decides 1,500 to 5,000 seeded programs on the real
interpreter. Every one halts or shows its repeat, and both happen in each test. Decleq's
answers are also compared with plain runs of 500 steps.

The compilers for BFStack (300 machines with digits up to 255 and up to 2), Bifunge (300)
and Minsky Swap (1,500) are compared with a
[simulator](../../tests/support/stack_machine.py), and wrong exits or a wrong start
give wrong answers. COD's sorter is right on all 210 triples of odd numbers up to 13, and
fails on some if its rounds are shorter than its ways out. Its automata are run for 12 random
ones on all inputs of up to 4 bits, `classify` for four sets up to 39 and `total`
for 300 triples, each but `classify` with a control. Its upper bounds are not executed. Clockwise's comparison is run for
`i, j <= 10`, and its steps are one-to-one on 400 random grids. Its proof
above is not executed.
