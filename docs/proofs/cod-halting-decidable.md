# COD's halting problem is decidable

The [wiki page](https://esolangs.org/wiki/COD) lists COD's class as unknown
(read 2026-12-19). Under this package's reading, whether a program on a given
input halts, fails or runs forever is decidable, so COD is not Turing complete.

**The reading.** Two cods that meet raise, as does a junction the page calls
random ([Decisions](../../src/esolangs/languages/cod/interpreter.py)). The page
does not say what a blocked cod does. If it waited, cods could signal to each
other, and this proof would not apply.

Until two cods meet, none affects another. So take the *free run*, where cods
pass through each other and one that fails or reaches a read dot stops there.
Call a meeting, a failure or a read an *event*. Up to the first event the free
run is the real run.

**One cod.** A cod is a one-counter machine. Its state is its cell and heading,
at most `S = 4 * (open cells)` of them. A tick changes its value by at most 1,
and only `<` and `_` look at the value, testing it for zero. A `+` makes two
such machines with equal values.

**Without events, every cod dies iff the walk below is finite.** Walk the graph
of (state, value) from each start, whose value is 0.

- If a path repeats a node, the cod can repeat it forever.
- If a path reaches `|value| = S + 1`, take the last visit to each of the levels
  `1..S+1` before that. Two of them, `l < m`, share a state, and the path stays
  above `l >= 1` in between. No zero test there succeeds, so the cod repeats
  that stretch forever, `m - l` higher each time. Negative values are the same.
- Otherwise the walk covers finitely many nodes without a cycle, so every path
  ends, and a path ends only when its cod dies.

From a start value `v` the levels are `|v|+1..|v|+S+1`, and the bound `|v| + S`.

**Whether an event ever happens.** Feed a pushdown automaton a start value in
unary, then one letter a tick, while its stack holds the cod's value and its
control the sign and state. At a `+` it guesses which copy to follow. The
(value, tick) pairs at which a cod can be in a given state are then the Parikh
image of a context-free language, so they are semilinear and computable (Parikh
1966). The values with which cods reach a given `+` are semilinear the same way.

- A failure or a read: one such set is nonempty.
- A meeting: two cods last split at a common `+`, with one value `v`, or came
  from two starts. They meet iff, for some `v` reaching that `+` and some tick
  `t`, both copies are in states whose next moves collide. That is an
  intersection of semilinear sets, again semilinear and computable (Ginsburg
  and Spanier 1964), for each of finitely many pairs of states.

**The procedure.** Decide whether an event ever happens.

1. If none does, the walk says whether the run halts or goes on forever.
2. If one does, simulate to the first. A meeting or a failure ends the run.
3. A read takes one token and leaves finitely many cods with known values, so
   start again from them.

The input is finite and a read past its end fails, so step 3 happens finitely
often. ∎

[`test_cod_class.py`](../../src/esolangs/languages/cod/tests/test_cod_class.py)
checks the walk against real runs of seeded random programs without reads; a
bound of 0 is its control. The semilinear step is proved here, not executed.
