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

Halting is PSPACE-hard and in EXP. A diagram either is no program or halts within `W + 1` generations or never, but
which takes widths that nested calls compute.

**A diagram that parses never raises.** To give each wiring its width, parsing runs each call on zeros of
its input widths (`_check_widths`). What a call can raise depends only on widths, labels and presence: an input of the wrong
width, a split of one wire, a `%` that removes every wire, a body that does not settle or prints no bits. Its real
bits change none of these. So once a diagram parses, the bound above holds.

**Hard.** A width can be computed: `>` adds, `<` halves, the upper half rounded down and the lower up, and `%` takes one
from another, failing below 1. Take a formula with quantifiers over `x_1, ..., x_n` and clauses. The width
`2^n + Σ b_i 2^(i - 1)` holds an assignment.

- A function for `x_i` calls the next at its width and at that plus `2^(i - 1)`, and halves the sum of the two answers:
  rounded down for `∀`, up for `∃`.
- The last finds each bit plus 2 as `x + 2 - 2 ⌊x / 2⌋`, then halves `x`. On values 2 and 3, half the sum rounded up
  is OR, rounded down is AND, and `5 - v` is NOT.

The diagram takes 2 off the answer, which fails iff the formula is false, and holds a loop that runs forever. Its size is
polynomial in the formula's.

**In EXP.** Calls do not recurse, so with `F` functions they nest at most `F` deep, and a body of `s` gates makes at most `s^F`
calls in all. A gate's width is at most the sum of its inputs', and a body prints at most `W + 1` generations of its wirings.
So each level multiplies the length of the widths in bits by a polynomial factor, and widths have exponentially many
bits. Run every call with its widths as numbers, each for `W + 2` generations. ∎

[`test_circuit_diagram_class.py`](../../src/esolangs/languages/circuit_diagram/tests/test_circuit_diagram_class.py)
mutates the page's circuits and runs each on all its inputs. A wider run of
6,487 valid ones found no presence that moved with the input, while values did in
6,307; 2,451 never halt. The bound held for all valid ones of another 40,000
mutants, and the test compiles 150 circuits and 40 formulas of up to three
variables, 13 false and 27 true, of which a control with the quantifiers swapped answers 21 wrong.
