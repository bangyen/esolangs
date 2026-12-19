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

**The bound.** A remembered input is never forgotten, so the `S` of them change
at most `S` times, and between changes there are `2^W` presences. A run longer
than `2^W (S + 1)` generations repeats one and never halts. ∎

The full state, with bits for presence, is finite too. So without `t` a diagram is
a finite-state machine on a fixed number of input bits, and an endless run
prints an eventually periodic sequence.

[`test_circuit_diagram_class.py`](../../src/esolangs/languages/circuit_diagram/tests/test_circuit_diagram_class.py)
mutates the page's circuits and runs each on all its inputs. A wider run of
6,487 valid ones found no presence that moved with the input, while values did in
6,307; 2,451 never halt.
