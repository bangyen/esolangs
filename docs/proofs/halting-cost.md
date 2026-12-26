# How hard halting is below Turing completeness

Whether a program halts on a given input is decidable for the
[17 weaker languages](weaker-classes.md). This is the cost of deciding it as the program and
the input grow, under the readings in each interpreter's docstring. The languages split
widely: some finite-state ones are the hardest.

| Language | Halting | On [some input](#some-input) | [Forever](#forever-on-some-input) on some input | Why |
| --- | --- | --- | --- | --- |
| Decleq, Vines | EXPSPACE-complete | the same | the same | a short number gives a long memory |
| Flipscript, Smallfuck | PSPACE-complete | the same | the same | a bounded amount of memory for each character |
| BFStack, Bifunge | P-complete | the same | the same | one stack |
| Circuit Diagram, without functions | P-complete | the same | the same | [a value that lasts `W` generations lasts forever](circuit-diagram-halting.md) |
| Circuit Diagram, with functions | EXP-complete | the same | the same | [nested calls compute widths](circuit-diagram-halting.md#with-functions) as long as a tape, which parsing checks |
| Minsky Swap | L-complete | the same | the same | one large counter |
| Clockwise | L-complete | NL-complete | NL-complete | one counter; `?` joins two ways |
| IEBEL | L-complete | NL-complete | NL-complete | 256 registers of a byte; jumps follow a path |
| Befunge-93 | [LOGDCFL-complete](#befunge-93) | constant time | constant time | one stack; the program has bounded size, so only the input grows |
| Malbolge | constant memory | the same | the same | the same, without a stack |
| COD | [P-complete](#cod) | [undecidable](cod-emptiness-undecidable.md) | [undecidable](cod-emptiness-undecidable.md#running-forever) | races to read evaluate a circuit; a value matters only near 0 |
| CreativeScript v2, Deadfish, HQ9+, Nope. | always | always | never | total |

PSPACE is what a polynomial amount of memory decides, EXPSPACE an exponential one, and L
a logarithmic one. LOGDCFL is L with a stack, in polynomial time. It lies between L and P. EXPSPACE is strictly larger than PSPACE, and PSPACE than L. So no
method decides Decleq or Vines in polynomial memory, and for Flipscript or Smallfuck a
polynomial-time one would mean P = PSPACE. EXP is what exponential time decides. It is strictly larger than P, so for
Circuit Diagram with functions there is none.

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

There are at most as many [variables](weaker-classes.md#flipscript) as names in the source times a constant, as a
name has at most one number after it. Each takes a constant amount of memory, or points into the source. So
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

## Befunge-93

There are finitely many programs, as a grid has 80x25 bytes. Without `?` each is a deterministic pushdown
automaton on its input, so the inputs on which it halts are a deterministic context-free language, and those are in
LOGDCFL.

**One program is LOGDCFL-hard.** Take a machine with logarithmic memory and a stack of bits that runs for `t` steps,
for a polynomial `t` (Sudborough 1978). On a given input it is a one-stack machine with polynomially many states. Its table lists
them in order: what each does, and the next states as numbers in unary. Write the table `t + 1` times.

The program has the stack of that machine, then a 0 and the state's number in 1s on top. For each entry of the table it
takes off a 1. The entry at which it finds the 0 instead is the state's. It does the push or the pop, copies the next state's number
onto the stack and skips the rest of this table. So each copy is one step. It halts at a halting state, and goes on forever after
the last copy. ∎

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
  It follows a path as well. Two ways into a node join at a `?`: one comes down with a 1 and turns left there, and the other
  comes from the right with a 0 and goes straight on. Then `S` makes it 0. Ways cross where the grid is empty. The goal leads back
  to the first cell, where the run halts, and a path that misses it ends in a cycle.
- **IEBEL.** Its state is a line number and 256 bytes, each a logarithmic number of bits or fewer. The other way,
  `0 1 0` sets register 0 to 1, as it equals register 1, and from then on `0 1 c` always jumps to `c`. So for a graph with one
  way out of each node, line `v + 2` is `0 1 w + 2` for the successor `w` of `v`, line 1 jumps to the start, and the goal
  jumps past the end: the run halts iff the path reaches the goal, and each line needs one successor. On 3,000 random graphs of up to 30 nodes the interpreter
  halts exactly when it does; with one node's line pointed past the end instead, 531 are wrong.

## COD

**Halting is in P.** Let the program have `n` open cells and `S = 4n` states (cell and
heading), and let `B = (S + 1)^2`. A cod's *class* is its value if that lies in `-B..B`, and
else its sign. Moves and commands only ask whether a value is 0, so the next state and
class follow from the state and class: a graph `X` of `S (2B + 3)` nodes. It is exact until
a cod of a signed class reaches 0, a *crossing*. An *event* is a failure, a read or a
meeting ([the decidability proof](cod-halting-decidable.md)). [`decide`](../../src/esolangs/languages/cod/tests/cod_decide.py) loops:

1. Search `X` from the cods, and from pairs of them, for the first event. A failure or
   read is a node, and a meeting a pair of nodes, so one comes within `|X|^2` ticks or
   never. If one comes, run exactly up to it.
2. Else no two cods share a cell, so at most `n` are alive at once. For each node and
   each `j`, tables give the cods `2^j` ticks later, with the change in value and the
   least change at a node of signed class. Jump by them to the tick before the first
   crossing, and run that tick exactly. A cod falling round a cycle crosses within
   `(V + |X|) |X|` ticks, for `V` the largest value, so there are polynomially many levels.
3. With neither, the run halts iff no cod is left.

Values grow by at most a factor of `|X| + 1` a loop, so with polynomially many loops they keep polynomially many
digits. A loop with no crossing ends at a read or ends the run. So it remains to bound those with one.

**Between two reads at most `S + n` loops have a crossing.** The start of the run counts as a read here. In such a loop some
cod's value goes from above `B` in size to 0. Two loops share no tick. Let `K = S^2 + S`, so `B = K + S + 1`, and call a cod *high*
while its value is above `K` in size. A high cod is not at 0, so its next state depends on its state alone, but for the choice at a `+`.

*Leaving a cycle.* Let a cod be high and go round a simple cycle of `p <= S` states, and let a copy leave it at a
`+` while high, at tick `t`. **Then the copy never gets to 0 before the next read.** Say it does. That takes more than `K` ticks, so
its states at ticks `t` to `t + S` repeat one: it is in `u` at ticks `t + i` and `t + i + q`, with `q >= 1` and `i + q <= S`. The first cod goes on
round its cycle, and a copy leaves in the same way every `p` ticks. Let the copy of tick `t` go round from `u` to `u` for `p` times, and
that of tick `t + pq` go to `u` once. Both are in `u` at tick `t + i + pq`, and two cods that meet end the run. No value on
the way is 0, as each has changed by at most `i + pq <= K` since tick `t`. So the run is over by tick `t + K`.

*The loops.* Take a crossing cod, with its past as the cod it was split from, at a tick of the loop at which it is above `B`. It has been high
since some tick, and is until some later tick `c` of the loop.

- *It was not high at some tick since the read.* Let `z` be the last. From at most `K` to above `B` it takes at least `S + 2` ticks, so it repeats
  a state in the `S + 1` ticks after `z`, and goes round a simple cycle. It does not leave that while high. When it has
  gone round once its value has never been above `K + S + 1 = B`. If a round does not make it smaller in size, it is high forever and
  there is no `c`. If a round does, it is never above `B`. So this does not happen.
- *It was high since the read, and `c` is at most `S` ticks after that.* At most `S` loops have one of these ticks.
- *It was high since the read, and `c` is later.* Then it repeats a state in the first `S + 1` ticks, goes round a simple cycle, and is on it
  until `c`. So the cod it was `S` ticks after the read fixes `c`. There are at most `n` such cods, and only one loop has the tick `c`. ∎

`B = S + 1` is not enough for counter machines in general. One that circles `p` states at a constant value of `S + 2`, and sheds a copy
into a cycle of `q` states where it falls by 1 a tick, has a crossing each round forever if `p` and `q` are coprime and `pq > S + 2`. With `p = 3` and `q = 4` that
is 444 in 4,000 ticks. With the larger bound the copies meet. No COD program that does this is known.

The test checks `decide` against runs of 140 random programs and 5 compiled ones, with
inputs up to 8,000, also mostly with `S + 1` for `B`, as the answer is right for any `B`. The control jumps past crossings and gets 5 wrong. Four
compiled programs take at most 10 loops each at inputs near 10^10 and 10^300. Programs whose
value cycles 0, 1, 2 take a loop per lap with `B = 1`. The loop count is also checked on
random counter machines, with the two cycles above as the control.

**Halting is P-hard.** Whether a monotone circuit of ANDs and ORs outputs 1 is
P-complete (Goldschlager 1977). [`circuit`](../../src/esolangs/languages/cod/tests/cod_circuit.py)
draws, in logarithmic memory, a program and input that fail iff it does, and halt otherwise.

- *A wire* is one cod, at its next read on tick `e` for a 1 and `e + 2u` for a 0, with
  `u = 6`. Cods never compare values, so the bit is in the time.
- *A gate* is a race to read. The input is `3 1` for each race, so the first reader gets 3. Its
  wires `x` and `y` reach their dots at `R + {0, 2u}` and `R + {u, 3u}`. After the read a
  shuttle passing odd values holds a cod `u` ticks for each 1 of its value. `x`'s cod reads
  first unless `x = 0` and `y = 1`, so it leaves at `R + 3u` if `x` or `y` is 1, and else at
  `R + 5u`. `y`'s cod leaves at `R + 2u` if both are 1, and else at `R + 4u`. These are OR and
  AND, again `2u` apart. The other cod is removed.
- *Fan-out*: a row of `+` copies the cod. Each copy passes `v` cells of `)` and a shuttle of
  period `p`, then turns up and back down at an adjustable height. That delays it by
  `(v - 1) p` plus any even amount below `2p`, enough to reach its next race on time.
- *Crossing*: copies run east on tracks, one row each, below the gates. They turn north into
  a gate. Later sources' tracks are higher, so the only crossings are a cod going north over
  a track going east. There a track holds value 0 and a wire value 1. Two `+` share one
  cell between them, and each copy that turns the wrong way is removed by a `<` beside the
  `+`, after a `(` for a 1.
- *The end*: the output races a 1. It reads 3 iff it is 1; `(<` removes a 1 and a 3 swims
  off the grid. Every other cod reaches a `-` or a `<` at 0.

Race `j` reads at `R_0 + jW`, plus 1 if a dot needs the other parity. `W` is a band's width
and the grid's height with room to spare. So each race's reads come `u` apart in their own
window, and race `j` (from 0) gets numbers `2j + 1` and `2j + 2`. At a crossing the track's cod is
bound for a later race, so it passes long after the wire's cod. In one band the two wires
are far enough apart that the track to the far one passes first. No two cods meet. Every path
length is a sum of fixed segments (the test measures them by running one cod), so the
program can be drawn in logarithmic memory. For `g`
gates it has about `17g` rows and `14g^2` columns (299 by 3,562 at `g = 16`). ∎

The test runs 8 random circuits of 2 to 5 gates on every input and checks each ending.
The control gives each race's 3 to the second reader.

## Some input

This is whether there is an input on which a program halts. NL is what a logarithmic amount of memory decides if it may
guess. It lies between L and P. The upper bounds guess the input as it is read, and forget it.

**The same as for a given input.**

- *Smallfuck, Vines* and *Minsky Swap* have no input, and [for Circuit Diagram](circuit-diagram-halting.md) it does not matter.
- *BFStack, Bifunge.* A one-stack machine that may guess is still decided in polynomial time: find for each two states and top item whether some
  run leads from one to the other and takes the item off.
- *Decleq.* What is read is one character, so the bound on the values still holds. Guessing adds nothing to EXPSPACE, nor to PSPACE (Savitch 1970).
- *Flipscript.* A `num` that is read is one of fewer than `2^64`. A string that is read can have any length. But strings are only copied, printed and
  compared for being equal. So give each one a short name: its own if the source has it, that of the same string if a variable holds it,
  and else one that no variable holds and the source does not have. All tests come out the same. With `v` variables `v + 1` names besides the source's are enough,
  so halting on some input is in PSPACE.
- *Malbolge* still has finitely many programs and states.

**Befunge-93: constant time.** There are finitely many programs, and now nothing else is given. So a table has the answers. It
can be computed, as a one-stack machine is decided.

**IEBEL: NL-complete.** Its state takes a logarithmic number of bits, and it reads a byte at a time. The other way, take a node with
ways out to `u` and `w`, and let register 0 be 1 and registers 1 and 3 stay 0. Then `2 2 -3` reads a byte into
register 2, `2 3 u` jumps to `u` unless it is 0, and `0 1 w` jumps to `w`. The goal is past the end.

**Clockwise: NL-complete.** The input starts again at its end, so it looks like something a program could check a run on, as [COD](cod-emptiness-undecidable.md) does.
But a run that halts has read finitely many bits. Give it those as its input, with any bits up to a whole
character. It reads each at most once and goes the same way. So it is enough to ask for bits that are
read once, which a machine with one counter can guess.

- **In NL.** Let that machine have `K` keys, with the sign and the last bit in them. Take a shortest run that halts, and a visit to its peak.
  For each height from 1 to the peak take the key at the last visit before it, and at the first one after it or that there is
  none. If the peak is above `K (K + 1)`, two heights have the same pair. Leave out what is between them on both sides, and lower what is left above
  them. That is a shorter run. So the peak is polynomial, and so is the run, as nothing in it repeats. Guess it one step at a time.
- **NL-hard.** Whether a graph has a path from one node to another is NL-complete. In the [program](#one-counter) for paths a node with two ways out
  reads a bit and turns at a `?`, so the input picks the path.

## Forever on some input

This is whether some input makes a program run forever. A run can also fail, as by reading past the end of its input, so
this is not the opposite of the last question. A run that goes on reads finitely many items, or it would come to the end.

**The same as for a given input.**

- *Smallfuck, Vines, Minsky Swap* have no input, and [for Circuit Diagram](circuit-diagram-halting.md) it does not matter. Each class
  here is closed under taking the opposite answer, and a run never fails in the programs that show hardness.
- *Decleq, Flipscript.* Guess the input as it is read, and then a state from which the run repeats without reading. Guessing adds nothing
  to EXPSPACE or PSPACE (Savitch 1970).
- *BFStack, Bifunge.* A one-stack machine that may guess goes on forever iff a key comes back with the stack never lower, by
  [the argument for one stack](weaker-classes.md#one-stack), which a polynomial number of summaries decides. The circuits' programs loop iff the value is 1.
- *Befunge-93, Malbolge* still have finitely many programs.

**IEBEL: NL-complete.** Guess the input, and then a state that comes back without a read; a state takes a logarithmic number of bits.
The other way, take a graph without cycles, two ways out of each node, and a goal. The program for [some input](#some-input) does it, with
each way out of the graph past the end and the goal's line `0 1 g`, which jumps to itself. Every other path halts. Whether a graph without
cycles has a path is NL-complete too.

**Clockwise: NL-complete.** The same graph in the [program for paths](#one-counter), with a node `t` that leads to itself and the goal
past all others, runs forever iff some input picks a path to `t`. The input comes round again, so the run is one on an endless periodic
word, and a long one can raise the accumulator a little each round. The argument for reading each bit once does not carry over.

A run that ends away from 0 is decided. A turn depends only on whether the accumulator is 0, so while it is not the places do not depend
on the input, and they go round one cycle. Every step is monotone in the accumulator and the bit read. So on the cycle the run that reads 1s
above 0, or 0s below, stays furthest from 0, and some bits keep it from 0 iff these do; they are periodic. Its parity is fixed after one lap.
If it gains from there, bits that reach the cycle, then many of these, run forever: the first bits cost a bounded amount each time they come
round in it. If not, a bit that comes round must leave the run as it is, which fixes the bits each read of the cycle allows, and bits that
reach the cycle using only those are found as for [some input](#some-input).

Otherwise no run ends away from 0, and the accumulator stays under a bound polynomial in the program. A stretch away from 0 starts at 1 or
-1 in one of the program's places, and its run on the furthest bits either reaches 0, loses each lap and so reaches 0, or repeats; every
other run stays between it and 0. The program is then a finite machine on what it reads. If bits `w` run it forever, the reads they lead
to from the first come round with some period `p` after `a` rounds, so `w` repeated `j` times, for `p` dividing `j` and `j >= a`, takes the
first read to some read `r` and `r` to itself. Bits that do both are a path in the machine's pairs of reads, from (first, `r`) to (`r`, `r`).
Both searches use logarithmic space, with an accumulator past the bound counted as a halt.

**COD: undecidable.** [The listing](cod-emptiness-undecidable.md#running-forever) can be made to run forever on a halting run instead.

## What is run

| Test | Programs |
| --- | --- |
| Smallfuck | rings of 1 and 5 cells, 20 machines each |
| Flipscript | rings of 1 and 7 cells, 20 machines each |
| Decleq | rings of 4 and 300 cells, 20 machines each |
| Vines | a ring of 16 cells, 6 machines; a head of two digits for 40 steps |
| Circuit Diagram | 150 circuits; 26 sweepers with functions |
| BFStack, Bifunge | 60 circuits each |
| Clockwise | 300 graphs of 2 to 9 nodes; 100 with two ways out of each; some input for 1,500 small programs; 60 graphs without cycles; ending away from 0 for 112 small programs against every input of up to 6 bits, and 2 whose parity changes in the first lap; running forever for the same 112, 5 that need a first bit that never comes round, and rings that need period 3 and 9 |
| IEBEL | 200 graphs of 3 to 9 nodes with two ways out of each; 200 without cycles |
| Flipscript, short strings | 400 programs that read, copy and compare |
| Befunge-93 | 80 one-stack machines, all on one program |
| COD | 8 monotone circuits of 2 to 5 gates, every input; `decide` on 145 programs; a listing that runs forever, with 4 changes to it |

Each ring machine ends with the cells that a [simulator](../../tests/support/ring_machine.py) gives,
and an endless one runs on. Each [circuit](../../tests/support/gate_circuit.py) halts iff its value is 0,
and both values come up. Of the upper bounds, Circuit Diagram's and COD's are executed. No halting run of 38,791 random programs for Minsky Swap and
15,662 for Clockwise passed the bounds for [one counter](#one-counter), in a script not kept here, but none came near them. The others are not executed.
