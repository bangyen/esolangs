# Bleh is Turing complete

The [wiki page](https://esolangs.org/wiki/Bleh) calls this "suspected, but not
yet proven" (read 2026-12-19). A two-counter machine compiles to one function
a state.

A two-counter machine has counters `a, b >= 0` and finitely many states. Each
state either increments a counter and goes to `j`, or tests one: if it is
positive, decrement and go to `j`, else go to `k`. Whether such a machine halts
is undecidable (Minsky 1967), and it simulates any Turing machine with its
input encoded in `a`.

Counter `v` is the bitstring `1^v`. State `i` becomes:

| State | Function |
| --- | --- |
| increment `a`, go to `j` | `si : a, b = sj([1, a], b);` |
| test `a`, go to `j` or `k` | `si : [_, a..], b = sj(a, b) : [], b = sk([], b);` |
| halt | `sh : a, b = io::debug(a, 0, b);` |

The states on `b` are the mirror image, and `main : = s0(1^a, 1^b);` starts it.

**Claim.** The machine goes from `(i, a, b)` to `(j, a', b')` in one step iff
the call `si(1^a, 1^b)` returns whatever `sj(1^a', 1^b')` returns.

- Increment: the only branch binds both arguments, and `[1, a]` concatenates to
  `1^(a+1)`.
- Test: `[_, a..]` matches a string of at least one bit and binds the rest,
  which is `1^(a-1)`. It fails on the empty string, the one string `[]`
  matches. So exactly one branch is taken, by whether the counter is zero.

By induction the run calls the machine's states in order. It returns iff the
machine halts, after printing `1^a 0 1^b` for the halting counters. Delaying an
argument changes no value: it is made of literals, concatenations and matched
rests, none of which loops or prints.

Bitstrings have no length limit on the page, and it asks for tail calls not to
overflow the stack. An implementation that caps either is finite, like any
other.

[`test_bleh_class.py`](../../src/esolangs/languages/bleh/tests/test_bleh_class.py)
compiles seeded random machines and compares the halting counters with a direct
simulation; over 700 halt and all agree.
