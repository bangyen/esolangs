# Turing completeness by two-counter machines

The wiki lists Collatz Multiverse, EGL, Fargo and Shakespeare under "Unknown
computational class" and calls Bleh's Turing completeness "suspected, but not
yet proven" (read 2026-12-19). Each runs every two-counter machine.

A two-counter machine has counters `a, b >= 0` and finitely many states. A
state either increments a counter and goes to `j`, or tests one: if it is
positive, decrement and go to `j`, else go to `k`. Whether such a machine halts
is undecidable (Minsky 1967), and it simulates any Turing machine with its
input encoded in `a`.

Each section gives the form that holds whenever the program is about to run
state `i`. One state's code takes that form to the form of the next state, so
by induction the program follows the machine step for step, and stops iff it
halts.

**What is assumed.** Integers, strings and recursion depth have no limit. The
Bleh page asks for tail calls not to overflow; the others set no bound. An
implementation that caps them is finite, like any other.

**What is run.** Each language's `test_*_class.py` holds its compiler and
runs seeded machines, with states added to print the halting counters, against
a [simulator](../../tests/support/counter_machine.py): all 161 of 300 that halt
within 300 steps agree. Swapping a test's two exits is caught on 43 of 45.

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
