# Circuit Diagram's halting does not depend on its input

The [wiki page](https://esolangs.org/wiki/Circuit_Diagram) calls circuits
Boolean circuits, but lets them feed back (read 2026-12-19). Under this
package's reading a diagram either halts on every input or on none, and which
one is decidable, so Circuit Diagram is not Turing complete.

**The reading.** A value lasts one generation, a gate remembers the last value
on each of its inputs, and it fires when all have had one and at least one
arrives now. A function that depends on itself raises
([Decisions](../../src/esolangs/languages/circuit_diagram/interpreter/__init__.py)).
The page does not say whether a function may; this proof does not cover that.
Functions are covered [below](#with-functions).

**Presence.** Call the *presence* of a generation which of the `W` wirings carry
a value and which of the `S` gate inputs have had one. Widths are fixed by the
source, and input is read in generation zero only, with a 0 for each bit past
its end.

The next presence follows from this one alone. Whether a gate fires asks only
which inputs have values, and a gate that fires always writes: every bit of
input gives an output bit, 0 or 1, never Null. A function is such a diagram
itself, run to its end. By induction on the depth of calls, whether it settles
and how many bits it returns follow from its widths, so its errors do too. The
clock `t` supplies bits, not presence.

A run halts when no wiring has a value and no gate fires, which is a fact about
presence. So two runs of one diagram, on any inputs and at any times, halt in the
same generation or both run forever.

**The bound.** A run halts within `W + 1` generations or never. If a wiring has a value in generation `W`, follow it
back: a gate that fired drove it, and one of that gate's inputs had a value the
generation before, and so on to generation zero. That chain has `W + 1` wirings, so one comes
twice. The gates between the two fired, so all their inputs are remembered for good, and each fires again whenever
one input arrives. So the value goes around this loop forever. ∎

So for a diagram without functions halting is decided in polynomial time. It is
P-complete. Say that a wiring is 1 if it ever has a value. Then a gate with two inputs is an AND of
them and a wiring that two gates drive is an OR, whatever the gates compute. Let the last
wiring drive a loop of two `~`. The diagram halts iff the value of the circuit is 0.

The full state, with bits for presence, is finite too. So without `t` a diagram is
a finite-state machine on a fixed number of input bits, and an endless run
prints an eventually periodic sequence.

## With functions

Halting is EXP-complete. A diagram either is no program or halts within `W + 1` generations or never, but
which takes widths that nested calls compute.

**A diagram that parses never raises.** To give each wiring its width, parsing runs each call on zeros of
its input widths (`_check_widths`). What a call can raise depends only on widths, labels and presence: an input of the wrong
width, a split of one wire, a `%` that removes every wire, a body that does not settle or prints no bits. Its real
bits change none of these. So once a diagram parses, the bound above holds.

**Hard.** A width can be computed: `>` adds, `<` halves, rounded down on its upper side, and `%` takes one from another, failing
below 1. Two widths cannot be chosen between by a third, as all three are linear but for the rounding. So the machine is one that
does the same to its long widths at each step.

A *sweeper* goes along a tape of `2^l` cells and back, a cell a step, `2^k` times in all. Each step takes the symbol and the state to a
symbol to write and a state. It does what a Turing machine does on as many cells. A cell can hold the head and its state, and the
ends of the tape are marked, so the sweeper's state knows its direction. Of a move against it, it leaves a note in the cell, and makes it on
the way back. So each step of the Turing machine takes at most two sweeps. Once that accepts, the sweeper stays in its last state.

With `2^c` symbols, three widths hold it:

- `x` has the cells ahead, `c` bits for each, with the next one lowest and a 1 above all. `y` has those behind in the same way.
- `s` is the state and 1.

*A step.* The next cell is `x - 2^c ⌊x / 2^c⌋`, with 1 added first, as no width is 0. Then `x` becomes `⌊x / 2^c⌋` and `y` becomes `2^c y` and the symbol that
is written. That and the state come from a table, at the place `v` that is `2^c` times the state plus the cell. It is a sum of steps, one for each entry `a`, as
`⌊(v - a) / 2^h⌋ + 4` is 4 if `v >= a` and else 3, for `2^h` above the size of the table.

*Many steps.* Three functions of `x`, `y` and `s` give the three widths after a step. Three more call them and then
one of them on the results, which is two steps. So `3 l` more make a sweep. That leaves 1 for `x`, so the next goes back
if `x` and `y` change places, and `3 k` more make `2^k` sweeps. The first `x` is `2^(c 2^l)`, by `l + 1` functions of one width, plus
the input and the mark at the far end.

The diagram takes the number of the last state off `s`, which fails iff the sweeper is in another, and holds a loop that runs forever. So it is
a program iff the machine accepts, and then never halts. Its size is polynomial in `l`, `k` and the input's length. ∎

Since EXP is larger than P, no method decides this in polynomial time.

**In EXP.** Calls do not recurse, so with `F` functions they nest at most `F` deep, and a body of `s` gates makes at most `s^F`
calls in all. A gate's width is at most the sum of its inputs', and a body prints at most `W + 1` generations of its wirings.
So each level multiplies the length of the widths in bits by a polynomial factor, and widths have exponentially many
bits. Run every call with its widths as numbers, each for `W + 2` generations. ∎

[`test_circuit_diagram_class.py`](../../src/esolangs/languages/circuit_diagram/tests/test_circuit_diagram_class.py)
mutates the page's circuits and runs each on all its inputs. A wider run of
6,487 valid ones found no presence that moved with the input, while values did in
6,307; 2,451 never halt. The bound held for all valid ones of another 40,000
mutants, and the test compiles 150 circuits. It also compiles 26 random sweepers with 2 or 3 states, 2 or 4 symbols and up to 8 cells and 8 sweeps, and
compares each with a simulator. The control is the same sweeper unable to write, which gives 6 of them the other answer.
