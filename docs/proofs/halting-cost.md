# How hard halting is below Turing completeness

Whether a program halts on a given input is decidable for the
[17 weaker languages](weaker-classes.md). This is the cost of deciding it as the program and
the input grow, under the readings in each interpreter's docstring. The languages split
widely: some finite-state ones are the hardest.

| Language | Halting | Why |
| --- | --- | --- |
| Decleq, Vines | EXPSPACE-complete | a short number gives a long memory |
| Flipscript, Smallfuck | PSPACE-complete | a bounded amount of memory for each character |
| BFStack, Bifunge | P-complete | one stack |
| Circuit Diagram, without functions | P-complete | [a value that lasts `W` generations lasts forever](circuit-diagram-halting.md) |
| Minsky Swap | L-complete | one large counter |
| Clockwise | in L | one counter |
| IEBEL | in L | 256 registers of a byte |
| Befunge-93 | in P | one stack; the program has bounded size, so only the input grows |
| Malbolge | constant memory | the same, without a stack |
| COD | open | decidable; no bound is worked out |
| CreativeScript v2, Deadfish, HQ9+, Nope. | always | total |

PSPACE is what a polynomial amount of memory decides, EXPSPACE an exponential one, and L
a logarithmic one. EXPSPACE is strictly larger than PSPACE, and PSPACE than L. So no
method decides Decleq or Vines in polynomial memory, and for Flipscript or Smallfuck a
polynomial-time one would mean P = PSPACE.

## The hard machine

A *ring machine* has finitely many states and a ring of `m` bits, all 0 at first. A step
reads the bit under the head, writes one, goes to a state, and moves the head on by one
cell. A state past the last one halts.

**Whether one halts is PSPACE-complete if `m` is written in unary, and EXPSPACE-complete if
it is written in digits.** There are `s m 2^m` configurations for `s` states, and one fits
in memory of about `m`. The other way, take a Turing machine on a tape of fixed length.
Each of its cells is a block of `2^j` bits, one block is a mark for the tape's ends, and `m` is a multiple
of `2^j`. The states write the input in the first round. A mark in a block shows where
the Turing machine's head is. A move to the right puts the mark on the next block. For a move to
the left the ring machine goes around once and shifts every other block by one, with
one block held in the state. Loop where the Turing machine rejects.

## Smallfuck

`n` characters have at most `n^2 2^n` states, and one takes `O(n)` bits. So halting is in
PSPACE.

A ring machine of size `m` with `s` states compiles to `O(m s (m + s))` characters. The ring is the first `m` cells. After
it there is a cell for each state, one for each next state and one that says that the machine
runs. The program is one loop with a part for each cell of the ring, so the place in the program is the place
of the head. Each part tests the states in turn, takes the bit off into one of two
flags, and lets that flag write the bit and the next state.

## Flipscript

There are at most as many [variables](weaker-classes.md#flipscript) as names in the source times a constant, if a
name has one value after it. Each takes a constant amount of memory, or points into the source. So
halting is in PSPACE.

A ring machine compiles to `m` lines that set `C(0)`, `C(1)`, ... to 0 and five for each state. `H` is
the head's place and `S` the state, and the next bit and state are sums with the bit read as a factor. From
`m = 2^53` on the cells need names of their own, with a part of the program for each, as for Smallfuck.

## Decleq

No value is above the greatest number in the source and input, so the store has at most
exponentially many cells in the length of the source. Each needs polynomially many bits,
with the [floor](weaker-classes.md#decleq). So halting is in EXPSPACE. The interpreter's
limit of `2^24` cells is left out.

A ring machine compiles to a program whose **length in numbers does not depend on `m`**. Only
the size of those that give the ring's far end and its length does. The ring
lies after the program and is read from its far end. Every state has its own
read and two writes, whose addresses all go down by 1 in each step, as `a a c` takes 1
off `a`. A counter tells when to put them all back to the far end. A 1 is stored as 2
and a 0 as 0, since reading tells only whether a value is at most 1. So a ring of `10^30` cells
takes a program less than five times as long as a ring of one.

## Vines

The seeds of a source with `n` characters give at most `2 * 16^n` cells of four bits, and a
generation depends on the plane alone. So halting is in EXPSPACE.

A ring machine with `m = 16^d` compiles to a source whose sides are polynomial in `d` and `s`. A
generation does one step, as a circuit of NORs: the plane holds the head's place as `d`
digits and a cell for each state.

- Vines need no wires between gates. Each gate writes its value in a cell of its own, and gates on a
  higher level read it. The vines of one gate stand side by side and lean together.
- `^` appends a vine's value to its neighbour's pointer. So the head's digits, read from
  their cells, point at the ring.
- Adding 1 to a digit takes shifts by `<` and `>` and NORs, and the carry goes to the next digit.
- Cells start at 0, so the first state's cell is upside down.

When the machine halts no state is left, nothing changes, and the plane ends a generation as it
began. While it runs, the head's place changes, so Vines goes on.

## One stack

For a given input a run of BFStack or Bifunge is that of a one-stack machine with
polynomially many states, and no input. Whether it halts is decided in polynomial time: for
each state and top item find where the run first goes below that item, if it does.

Finding the value of a circuit of ANDs and ORs is P-complete. A one-stack machine does it
by asking for the first input of a gate with the gate's name on the stack. The answer either
settles the gate, or the second input does and is asked for instead. It halts if the value is 0 and loops if
it is 1. The [compilers](weaker-classes.md#one-stack-in-full) turn it into programs of polynomial size, with
the names in binary where a byte is too small.

## One counter

Let the control of a one-counter machine have `K` keys in the sense of [one
stack](weaker-classes.md#one-stack). If the counter climbs by more than `K`, take the last visit to each
height on the way up. Two share a key, so the run goes on forever. So a run that halts stays below
`K` above its start and takes at most `K (K + 1)` steps. A counter up to that needs a
logarithmic number of bits, so halting is in L.

- **Minsky Swap.** A register is below `L`, the length of the program, whenever the other is larger. While one climbs above
  `L` the other is part of the control, so `K <= 2 L^2`. Following a path in a graph
  with one way out of each place is L-complete, and increments with jumps do it.
- **Clockwise.** The accumulator starts at 0 and the place in the input is part of the control.
  A step with it not 0 can be undone, so the L-hardness above does not carry over as it stands.

IEBEL's state is a line number and 256 bytes, and each takes a logarithmic number of bits or fewer.

## What is run

| Test | Programs |
| --- | --- |
| Smallfuck | rings of 1 and 5 cells, 20 machines each |
| Flipscript | rings of 1 and 7 cells, 20 machines each |
| Decleq | rings of 4 and 300 cells, 20 machines each |
| Vines | a ring of 16 cells, 6 machines; a head of two digits for 40 steps |
| Circuit Diagram | 150 circuits |
| BFStack, Bifunge | 60 circuits each |

Each ring machine ends with the cells that a [simulator](../../tests/support/ring_machine.py) gives,
and an endless one runs on. Each [circuit](../../tests/support/gate_circuit.py) halts iff its value is 0,
and both values come up. The upper bounds are not executed, but for Circuit Diagram's.
