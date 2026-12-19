# Languages below Turing completeness

Whether a program on a given finite input halts is decidable for each language
here. Readings are the ones in each interpreter's docstring.

| Language | Class | Why |
| --- | --- | --- |
| Befunge-93 | pushdown | one stack of 32-bit values, an 80x25 grid of bytes |
| BFStack | pushdown | one stack of bytes; `,` adds finitely many other values |
| Bifunge | pushdown | one stack of bits, a grid that never changes |
| Clockwise | one counter | one accumulator; the input queue only turns |
| Minsky Swap | one counter | [below](#minsky-swap) |
| COD | one counter for each cod | [its own proof](cod-halting-decidable.md) |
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

The wiki has Decleq in its Turing complete category, which is wrong. For Befunge-93,
BFStack, Bifunge, Clockwise, Malbolge, Minsky Swap and CreativeScript v2 it claims the
class given here.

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

## Minsky Swap

`~` takes 1 off a positive register and goes on to the next command. It jumps only
if the register is 0. `*` changes which register is meant.

Let the program have `L` commands. If both registers are `L` or more, no jump
happens before the end, so it halts. So in a run that goes on forever one register
is below `L` at each step. With that register in the control, the other is a stack of
one symbol, until they change places. The check follows both cases at once.

The page gives this argument. Its talk page's idea of a Turing complete version needs
jumps that this language does not have.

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

## Open: kxgxyo

The [wiki page](https://esolangs.org/wiki/Kxgxyo) says its instructions are "not
established to be Turing-complete" (read 2026-12-19). That stands. It has one stack of
unbounded integers: push, add the top two, duplicate, drop, and a loop while the top
is not 0.

**Why a compiler is hard.**

- A number reaches the one below only by being added to it, and nothing can be put
  under the top but a copy of it. So two counters cannot change places.
- A loop always ends with 0 on top. What it computed is left only in what lies below.
- `z g k -1 x r` turns `t` into `t, t-1, ..., 0`, which keeps `t` as a height. Reading it
  back starts with `0, 1, 2, ...` whatever `t` was, and the reader has to notice where the
  list ends.
- Let the reader hold a sum `A`, with `A := p(A + next) + q` in each round. For `A` to
  follow the list as `-c j + d` takes `c = p / (p - 1)`, more than 1. It is then 0 past
  the end only if the number there is about `c t`. But what a program can put under such
  a list before it makes `t` is at most `t`, up to a constant.

The last point rules out that one family of loops, not every program.

**Why a decision procedure is hard.** The section on one stack needs finitely many
values in the stack. Here a loop such as `z x r` goes on down until the sum is 0, so
where it stops depends on many unbounded numbers at once.
