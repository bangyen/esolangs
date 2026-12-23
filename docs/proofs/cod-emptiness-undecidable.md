# No algorithm tells whether some input makes a COD program halt

Whether a COD program halts on a given input is
[decidable](cod-halting-decidable.md), under this package's reading, in which cods that
meet raise. Whether there is an input on which it halts is not.

For a two-counter machine `M` this builds a program that halts iff its input lists a
halting run of `M`. Whether `M` halts when started with empty counters is undecidable
(Minsky 1961). Let `M` empty its counters first. Then it halts from some start iff it
halts from the empty one.

**The listing.** The counters `a` and `b` are the number `c * 3^a * 5^b`, where `c` is prime
to 30 and stays the same throughout. The program has a *site* for each state of `M`, with
one cell where it reads. An *edge* from site `s` to site `t` applies to a number `x` at `s` by whether `x`
is a multiple of `m`, and asks for a number `y` at `t` with `above * y = below * x`:

| Step of `M` | Applies if | `below`, `above` |
| --- | --- | --- |
| increment | always | `p`, 1 |
| decrement | `p` divides `x` | 1, `p` |
| the counter is 0 | `p` does not divide `x` | 1, 1 |

Here `p` is 3 or 5. Just one edge applies to a number at a site, and the site of the halt
has none. Sites in between, with an edge `y = x`, see to it that no edge is a loop and no two
have the same ends.

**The parts.** A number that is read goes down one arm for each thing done with it. An arm
is a *shuttle*: a U with a `_` at the top of each side, in which a cod takes 1 (or `m`) off
for each trip and gets out only if it is 0 at the far `_`. A `<` kills it if it is 0 anywhere else.

- *Pond.* It adds 1 and keeps a cod that gets out going up and down forever. So a program that halts has
  read no even number from 0 up.
- *Send.* A cod that gets out becomes a signal, after a time that is a multiple of the
  number, plus a constant. An even shift, by `)` or `(`, and two shuttles with fixed rounds set the constant.
- *Block.* The number goes back and forth and dies at the far end. Meanwhile a certain signal may come in
  at that end. It goes through to the near end and dies.
- *Wire.* One loop carries all signals to all sites. A signal is a cod with a value from 1
  to `K`, its tag. A round adds `K`, and only a raised tag is let off, at its own
  place. After a second round it dies. At each join `+` sends a copy the wrong way, and these die at a
  `<` too, since the possible values are known.

**A block raises iff the signal comes before the number is gone.** The signal enters at the
far end and moves one cell a tick. If the number is coming the other way they meet. If it
is moving away it turns at the near end and they meet. It can only die at the far end, where
the signal came in.

**The timing.** Let `x` be read at `s` at time `T`. Each time below is up to a constant that depends only
on the program, and `U = 8`.

- For each edge from `s` and each residue of `x` that it applies to, a send gets out after `64x` iff `x` has
  that residue. It makes `t` read the next number, `y`, at `T' = T + 64x`.
- For each edge from `s`, a block holds `x` until `T + (64 + U * below) x`, and a send gets out at
  that time. Its signal goes to the block at `t`.
- For each edge into `t`, a block holds `y` until `T' + U * above * y`, and a send gets out
  at that time. Its signal goes to the block at `s`.

All these times are exactly linear in `x` and `y`. Set the constants so that if
`above * y = below * x`, both signals of the edge come 0 to `2U - 2` ticks after the end of their
blocks (4 to 14 in the program). Then for all `x` and `y` the signal from `s` comes
`U * (below * x - above * y)` later than that, and the one from `t` as much earlier.

**If the program halts, the input lists a halting run.** A shuttle never lets a negative number go, and
each site has a block or a send whose shift is not positive. So every number `x` read was positive, and odd since
the pond is empty. A shift is even, so `x` is not 0 after it either. Nor is it
negative, or the cod would go on forever. So each send for `x` got out, but for those of other residues, which
died. Just one of them makes a site read, for the edge that applies. The numbers are thus read in the order of the input, and at the sites of
one path. Take such a step from `x` to `y`.

- The signal from `s` comes `U * below * x` after `T'`, plus a constant that is the block's own
  at `t` or more. So `y` had entered its block. If `above * y > below * x`, the difference is at
  least 2, as both sides are odd. Then the block lasts `2U` longer than if they were equal, so the signal came
  before its end and raised.
- If `above * y < below * x`, the signal from `t` came before the end of the block at
  `s` and raised.

So `above * y = below * x`, which is the step of `M`. The last site has no edge, so it is the halt.

**If `M` halts, some input makes the program halt.** List its run with a `c` above some bound that depends
on the program. All signals get through
their blocks, and every cod dies in the end. It remains that no others meet.

- *Arms.* A site is not read again before its cods from the last time are gone: no edge is a loop, so
  another number `y` is read in between, and `64y` is more than `U * below * x = U * above * y`, as
  `above <= 5`. So a signal for an edge not taken finds its block empty, and goes through.
- *Wire.* A signal is gone a fixed time `D` after it got out. Two that get out at times with different
  multiples of `c` are further apart than that if `c` is large. All edges from a site
  have the same `below`. So the only ones at the same multiple are, for a step along the edge `e` at
  `T + (64 + U * below) x`, the signals from `s` for all its edges `f`, and those from `t` for
  all the edges `g` into it with the same `above` as `e`.
- Give each edge a *slot*, and let the read that it causes come `slot * D'` early. The
  constants then put the signal of `f` at `-slot(f) * D'` and that of `g` at
  `(slot(g) - slot(e)) * D'`, up to a bound that does not depend on `D'`. Choose slots that make
  these numbers different for each `e`, and `D'` large. Different powers of 3 will do: no edge is both an `f` and a
  `g` but `e` itself, and `slot(e) = slot(f) + slot(g)` is impossible, since the sum of two powers of 3 is not
  one. The program takes the smallest slots that do. ∎

So it is also undecidable whether two COD programs halt on the same inputs. For one-stack machines
it is decidable whether some input makes them halt, as it is whether a pushdown automaton accepts anything.

## Running forever

Whether some input makes a COD program run forever is undecidable too. The listing for a machine `M` changes in three ways:

- A site comes first that nothing leads to, with an edge `y = x` to the first state's. So the first number is read once.
- Each site's pond lets an even number from 0 up out, as before, but into a `+` whose copies meet. The first site has two
  more shuttles that add, one after adding 1. A negative number gets out of one and meets its copy, and a positive one goes on in both forever.
- A send takes off at most its number's residue, and a block adds a constant instead of taking one off. So a small odd number
  never turns negative. The timing takes these into account.

Now the run never halts, as the two cods of the first site never die.

**If it runs forever, the input lists a halting run.** Every number read is positive and odd: the first by the arms that add, and
any later one, or it would never leave its block, where the signal from the step before meets it. So the proof above goes through.
The reads come one after another, so the run reads all its input, which is finite. Then all but the two cods of the first site die,
and no failure comes later.

**If `M` halts, some input runs forever:** its listing with a large `c`, as above, read twice at the start.

[The test](../../src/esolangs/languages/cod/tests/test_cod_listing.py) runs it for one machine. On the listing all cods but the two die. The listing cut short
fails, and one with the first number negative or even, or a later one 2 off, raises. Without the arms that add, a negative first number runs forever.
Of 367 random inputs near listings with `c` up to 15, not in the test, none that ran forever was wrong. Three right ones raised, as `c` was too small. With sends and blocks that take from their numbers, as in the halting listing, 19 of 23 random small inputs that are no listing ran forever, and with them 0 of 70.

## What is run

[`cod_listing.py`](../../src/esolangs/languages/cod/tests/cod_listing.py) is the compiler. It draws the
program, times each signal alone, and draws it again with the delays set.

[`test_cod_listing.py`](../../src/esolangs/languages/cod/tests/test_cod_listing.py) runs the programs for two
machines on the interpreter. Each halts on its listing, fails on one cut short, and raises
if any later number is 2 off. A sweep with a faster runner (2026-12-19, not in the tests) took 48 random machines
of 2 to 4 states. All 45 listings of the 17 that halt made their program halt. Of 560 changed
listings 25 did, each of which is a run itself. A second search read 4,495 short inputs for one
machine: the 11 that halt are runs. With any one of the four blocks on that run's path cut off from its signal, an
input that is no run halts. The listings of 18 machines that run forever were too
long to try.
