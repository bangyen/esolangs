# Languages below Turing completeness

Whether a program on a given finite input halts is decidable for each language
here, at a [very different cost](halting-cost.md). Readings are the ones in each interpreter's docstring.

| Language | Class | Why |
| --- | --- | --- |
| Befunge-93 | pushdown | one stack of 32-bit values, an 80x25 grid of bytes |
| BFStack | pushdown, [exactly](#one-stack-in-full) | one stack of bytes; `,` adds finitely many other values |
| Bifunge | pushdown, [exactly](#one-stack-in-full) | one stack of bits, a grid that never changes |
| Clockwise | [less than one counter](#clockwise), more than finite | one accumulator; the input queue only turns |
| Minsky Swap | one counter, [exactly](#minsky-swap) | no jump while both registers are large |
| COD | [by what it reads](#cod): finite on bits, more on large numbers | one counter for each cod, which a read overwrites |
| Decleq | finite | [below](#decleq) |
| Flipscript | finite | [below](#flipscript) |
| IEBEL | finite | [its own proof](iebel-finite.md) |
| Malbolge | finite | 59,049 words and three registers, all of ten trits |
| Smallfuck | finite | one bit for each character of source, so `n` characters have at most `n^2 2^n` states |
| Vines | finite | [below](#vines) |
| Circuit Diagram | halting is the same for every input | [its own proof](circuit-diagram-halting.md) |
| CreativeScript v2 | total | no jump, so each line runs once |
| Deadfish, HQ9+ | total | each character runs once |
| Nope. | constant | the source is not read |

Those called finite have finitely many states, apart from the input left to read.
"Exactly" means that every machine of the class compiles as well. Befunge-93 is not
exact: its grid has room for finitely many programs.

The wiki has Decleq in its Turing complete category, which is wrong. For Befunge-93,
BFStack, Bifunge, Malbolge, Minsky Swap and CreativeScript v2 it claims the
class given here. For Clockwise it says that every one-counter machine translates,
which is wrong if the machine reads input.

## One stack

Let a step depend only on a control with finitely many values and the top `w` items
of a stack, which hold finitely many values too. Call those together the *key*.

**The run goes on forever iff the key at one step comes back at a later one, and the
stack was never lower in between.**

- If it does, no step in between read below the first `w` items. So the same steps
  follow the second time, and so on.
- If the run goes on forever, take the steps whose height no later step goes
  below. There are infinitely many: the least height reached from any point on
  is reached at such a step. The stack is never lower between two of them, and
  there are finitely many keys, so two share one.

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

## One stack in full

A one-stack machine has finitely many states and stack symbols. A state pushes a
symbol, pops one and goes on by what it was or that there was none, reads a bit and
goes on by it, or prints one.

**Bifunge.** A symbol is its bits with a 1 on top. An empty stack pops 0, so the top
bit tells whether there is a symbol. Each state has four rows and a column that leads
to them from above and below. Wires cross where the grid is empty, and the grid has no
limit.

**BFStack.** The state's number lies on top of the stack, as digits from 1 to 255, and
two 1s lie at the bottom. The loop `[`...`<<]` runs one state a round and ends at a 0.
The language has only loops, so going on by the top value takes a trick. Let
`B1`, ..., `Bm` be code that ends with a 0 on top, and put

```text
C(m) = -<[Bm]>        C(i) = -[C(i+1)]<[Bi]>
```

`C(1)` takes the top value `v` off and runs `Bv`. Say `C(i)` starts with `v - i + 1`.

- If `v = i`, the `-` leaves 0 and the loop is skipped. `<` takes the 0 off and shows
  the value below, which is never 0. So `Bi` runs, and leaves a 0.
- If `v > i`, the loop runs `C(i+1)`, which ends with two 0s on top, so the loop ends.
  `<` leaves the other one, and `Bi` is skipped.

Either way `>` then makes it two 0s. `Bi` starts with the value below the one taken
off, so it can go on by that one the same way: first the digits, then the symbol.

## Clockwise

The pointer turns right at `R`, at `?` if the accumulator is not 0 and at `!` if it is.
A read `.` replaces the accumulator's last bit, and the input starts again at its end.

**While the accumulator is not 0, each step is one-to-one on places** (a cell and a heading):
the cell left decides the turn, and a turn is undone by the opposite one. So two places
never lead to the same one. A stretch
of steps with it not 0 runs through different places until it ends, or around one
fixed cycle. In a one-counter machine two states may lead to the same one at any
height.

**Some one-counter machine has no such program.** Let `x`, `y`, `z` be different
ASCII characters. The machine that halts on `x^p y x^q z` iff `p = q` counts the first run up and
the second down. Suppose a program does that.

1. Take a stretch that runs around a cycle. If it has an `S`, the accumulator is 0 within
   a round. If it has no `.`, each round adds the same.
2. Otherwise let it have `c` reads. Let the accumulator be `2k + b` after a read that
   gave `b`. The steps to the next read add a fixed number and the read replaces the
   last bit, so `k` changes by an amount that depends on `b` and on which of the `c` reads
   it was. An ASCII character has 7 bits. Within a run of `x` the pair of the read's number
   mod `c` and the bit's mod 7 moves by `(1, 1)`, and `y`, `z` are 7 bits long as
   well. So all runs of `x` in the stretch go through the same pairs, and each
   `lcm(c, 7)` reads within one change `k` by the same `d`.
3. A stretch starts at 1 or -1 and keeps its sign, since a step changes the accumulator by at
   most 1. Let it be 1; for -1 the two signs of `d` change places. If `d > 0`, long runs
   raise the accumulator by more than `y` and `z` can lower it, so it never comes back to
   0 from above some bound. If `d < 0`, it falls in each run and passes no bound. If
   `d = 0`, a run changes it by a bounded amount. After `c` times the whole input
   the pairs are the same again, so it grows forever or stays below a bound.
   A stretch that halts or leaves the grid does so in its first round.
4. So if `p` and `q` are large, a run that halts stays below a bound `B` that does not
   depend on them. Then it is a run of a finite machine, with some number `M` of states
   before a character's first bit. A character takes each state to a fixed one, so for
   `q >= M` each passage over `x^q` ends as one over `x^(q + M!)` does.
5. So the program halts on `x^p y x^(p + M!) z` too, for large `p`. Contradiction.

The proof needs characters of equal length. The interpreter gives a character past ASCII 8 bits or
more, and then a program can tell. For `x = \xaa`, `y = !` and `z = "` this one halts on `x^p y x^q z` iff `p = q`:

```text
.S      R
 R    ..?.......!-?+R
        -         R R
        -
        -
        .
        .
        +
 R+..+..R
R               R
```

A round of the ring has eight reads, so `x` always meets them at the same bits. Each adds 4 in the first run. The `y` has 7 bits, so in the second run the bits
are one read off, and each `x` takes off 4. The accumulator is 0 at the `?` near the end of the `p`th `x` there. If `q > p` the next character is an `x` and not `z`, and
a bit tells which. If `q < p` it is never 0. A round of the input has an even number of bits more than a multiple of 8, so after four the ring is where it was, and has gained `16 (p - q) - 4 > 0`. Within
these the tests see the same numbers for each `p - q`, and 4 more or the same if that is one more. So it is enough that none is 0 for `p - q = 1`, which the test checks.

Both the machine and the program may go on forever when `p` and `q` differ. The
machine can also be given the input again and again.

**It is more than a finite machine.** This one halts on `3^i 0^j` iff `i <= j`, for
`i, j >= 1`, which is not a regular set. A round adds 2 for a `3` and takes off 2 for a `0`.

```text
 .?.....+.-.R

R ?         R
```

## Minsky Swap

`~` takes 1 off a positive register and goes on to the next command. It jumps only
if the register is 0. `*` changes which register is meant.

Let the program have `L` commands. If both registers are `L` or more, no jump
happens before the end, so it halts. So in a run that goes on forever one register
is below `L` at each step. With that register in the control, the other is a stack of
one symbol, until they change places. The check follows both cases at once.

The page gives this argument. Its talk page's idea of a Turing complete version needs
jumps that this language does not have.

Every one-counter machine, started at some `n`, compiles. The first register is the
counter and the second stays 0, where `~` jumps and changes nothing. Each state starts with the
second one meant. An increment is `*+*~`. A test is `*~*~`: at 0 its first `~`
jumps, to just after the next state's first `*`, and else its second one does.

## COD

Each cod is a one-counter machine ([halting is decidable](cod-halting-decidable.md)), but
a read overwrites the counter, and cods can only share the input, race or meet, which
raises. So the class depends on the numbers read. All programs named here are in
[`cod_compiler.py`](../../src/esolangs/languages/cod/tests/cod_compiler.py).

| Input | What COD can tell |
| --- | --- |
| numbers from a finite set, then an end mark | exactly the regular languages |
| one number `v >= 0` | exactly the eventually periodic sets |
| two numbers `>= 0` | exactly the semilinear relations |
| three numbers | the semilinear relations [whose boundaries fit one of three families](#three-numbers) for each residue of the first |
| three numbers, then one ignored | the same, but [a ray may split the families](#a-spare-number) |
| four numbers | the boundaries of [one cell of a table](#four-numbers) |
| `k` numbers | exactly those [a race tree decides](#race-trees), all semilinear |

A *strand* is the path of one cod, with one copy followed at each `+`. A value is
*large* if its size is more than the number of states (cell and heading). A strand with
a large value passes no zero test until it has come down again. So it dies within a
fixed time whatever the value, or goes around a cycle that changes the value by a fixed
amount a round. In a cycle it stays forever, or gets near 0 after a time
proportional to the value.

It can also leave the cycle at a `+` after some rounds, while the cod it was copied from stays. Then such a copy leaves in each round. Those that
[live on meet](halting-cost.md#cod), and those that read come to the end of the input, if the value is large enough. Both raise. So they all die
within a fixed time, and all they can do is print, in each round.

**A finite set of numbers: at most regular.** The inputs on which a program halts are meant;
a failure is not a halt. What descends from one read, each cod followed until it reads again,
depends only on the number, the place and the time since. Let it neither fail nor meet itself.

1. A strand that never dies ends up in a cycle, and sends off copies at the same places
   in each round. If those lived ever longer, or forever, there would in time be more
   cods than cells, and two would meet. So they die within a fixed time, and the
   places taken are periodic from some time on.
2. So the descendants of a read have finitely many situations, apart from values that no
   longer matter. Each read with a living descendant holds a cell, so there are at most
   as many such reads as cells. Their situations, with the order of the cods, are the
   states of a finite automaton, and they tell who reads next and who meets.

**At least regular.** `automaton` compiles any finite automaton over 0 and 1 that ends at
a 2: the program halts iff it accepts. One wire runs past every state's read and back to
its start. A cod's value is its next state's number, and each read lets in only its own. The
reader goes back to the wire with the new state as its value. `+` also sends
copies the wrong way. They carry known values, so a `<` placed where that value is 0 kills them.

So COD cannot compare the numbers of 0s and 1s in its input, which a one-counter
machine does.

A program *tells* a relation if on every tuple it halts, raising on none, with one of finitely many outputs, and no output it gives on a tuple in
the relation is one it gives on a tuple outside. Without a limit on the outputs, a program that prints its numbers would tell every relation. With it, no copy that
leaves a cycle as above prints, for large values.

**One number.** `classify` prints 1 if `v` is in a given eventually periodic set and 0 if
not, and halts. A copy of `v` for each residue `r` goes back and forth, and gets out iff it
is 0 at one end, which is iff `v` has that residue. By the next paragraph no other set can be
told.

**`k` numbers: at most semilinear.** Run the [halting proof](cod-halting-decidable.md) with the
numbers as unknowns. The time of the next event, and each cod's place and
value then, are Presburger-definable from those after the last event: the automaton also
writes a letter for each `)` and `(`, so the relation of start value, time and
value is semilinear. Up to a meeting there are no more cods than cells, so they form a
bounded tuple, kept in order. Take a print as an event as well. There are at most `k` reads,
and a given answer has finitely many prints, so the tuples on which the program prints it and
halts are semilinear too. No program tells whether `a * b = c`.

**Two numbers: all semilinear.** `compare` tells whether `p x <= q y + c`, for `p` and `q` above 0. Two cods
read `x` and `y` at the start, and each number has an arm for even and one for odd values. An arm
of `x` takes 1 off in `8p` ticks and one of `y` in `8q`. Their ways in are as long as it takes to
make the ends differ by `8(p x - q y - c) - 4` ticks, so the order of the two prints tells. A semilinear relation on two
numbers is a Boolean combination of such inequalities, of residues, and of inequalities that
all but finitely many pairs, or values of one number, decide the same way. For the last two
there are the arms of `classify`. All of it fits on two trees, `x` to the left and `y` to the right, in which each
arm prints a different tag.

<a id="one-linear-equation"></a>
**One linear equation.** Let no `a_i` be 0 and not all have the same sign. A program tells whether
`a_1 v_1 + ... + a_k v_k = c`, for numbers `>= 0` read in this order, iff **one of the signs has a single
term, and that is the first or the second**. So COD can tell `x = y + z` and `y = x + z`, but not `z = x + y`,
and not `x + w = y + z` in any order.

*If.* Read `v_1` and `v_2` at the start, and each later number when the one before it, without the
single one, is counted off, at `U |a_i|` ticks for each 1. Let that chain end twice, just before and just after the time that the
single one would take for equality. Then the order of the prints tells. `total` is this for
`x = y + z`, with `x` even and the others odd. For all residues the sends of the [other
proof](cod-emptiness-undecidable.md) do it: they start the next read at a time that is exactly linear.

*Only if.* Say a program tells it.

1. It has finitely many answers, and where the equation holds it halts with one that no other
   tuple gets. Let all numbers be large and the equation hold. In a run that
   halts no strand stays in a cycle. So one with a large value `v` dies within a fixed
   time, or gets near 0 after `r * v` ticks, up to a constant, with one of finitely many rates
   `r > 0`: a cycle's length over its change. Call that its end.
2. Let `N` be even and a multiple of `c * l` for each cycle's change `c` and each
   cycle's length `l`. Adding `N` to `v_k` puts more rounds into the cycles of its
   strands and moves their ends by `r * N`, a multiple of every cycle's length. `N` does not depend
   on the numbers. If no other strand ends or starts within a constant, larger than every
   `r * N`, of the end of a strand of `v_k`, the same cods meet and the same prints
   come in the same order: at both ends the others are at the same places in their
   cycles. The answer is the same, and wrong.
3. So some strand of `v_k` ends within a constant of the end of a strand of another number, or of a constant time.
   A read comes at a constant time or soon after a strand's end, or after another
   read by a constant. So, up to a constant, each end is a sum `r_i v_i + r_j v_j + ...` along a *chain*, in which each number
   is read when the one before it ends. Two chains then have equal sums. There are finitely many such
   equations. One that is not a multiple of the given one holds only near a
   smaller part of the plane. So for almost all large tuples on the plane it is a multiple.
4. Then each number is in one of the two chains. What is before a number that both share is the same in both and
   cancels. So only the first of both can be shared, and that is `v_1`, as a chain reads in order. The others are
   in one chain if their sign is plus and in the other if it is minus. If `v_1` is shared, its rates `r` and `s` in
   the two differ by `|a_1|`, up to the common factor, and `r` is the one in its own sign's chain.
5. Let `v_1` and `v_2` have the same sign and `v_b` be the first with the other one. Then `v_2` is read after `r v_1`.
   But `v_b` is read after `s v_1`, or at the start if `v_1` is not shared. That is earlier, though
   the numbers are read in order. Contradiction.
6. Let them have different signs and each sign one more term. Say `v_3` has the sign of `v_1`, and `v_d` is the
   next with that of `v_2`. Take `|a_1| v_1` much larger than `|a_2| v_2`; the later numbers can make up for it. Then `v_3` is read after
   `r v_1` and `v_d` after `s v_1` and `v_2`, or after just `v_2`, which is earlier. Contradiction. If `v_3` has the sign
   of `v_2`, take `|a_2| v_2` much larger. ∎

<a id="three-numbers"></a>
**Three numbers.** Read `x`, `y` and `z` in that order. Fix the residue of `x` modulo some `M` and that of `y`, and cut the plane of `x`
and `y` into finitely many sectors by rays. Then whether a tuple is in the relation, for `x` and `y` above some bound, changes
with `z`, besides by the residue of `z`, only within a constant of finitely many points `z = p x + q y + c`, with `p`, `q` and
`c` rational. (Below the bound a number's reader knows it exactly, and what is left is a relation of two numbers.) Call
such a point of type `x` if `q = 0 < p`, `y` if `p = 0 < q`, `y - x` if `p < 0 < q`, `x - y` if `q < 0 < p`, and `x + y` if both
are positive. A point with `p = q = 0` fits every family below.

A program tells the relation **iff for each residue of `x` all its points, over every residue of `y` and every sector,
are of types `x` and `y`, or `x` and `y - x`, or `y` and `x - y`.**

*Only if.* A cod knows of a large number only the residue, once a strand of it has ended, and only of
the numbers it descends from. There are three reads, and the reader of `z` has to know when to read.

1. The cod that reads `x` decides, from its residue, how `y` and `z` are read. Either the reader of `y` reads `z` just after,
   at once, which leaves it no time to learn anything of `y`. Or a strand of `x` reads `z`, at `b x` up to a constant. Or the
   reader of `y` does, at `t + s y` if it read `y` at `t`. The rates may depend on the residue of `y` in the last case only.
2. Let `y` be read at `a x`, or at a constant time with `a = 0`. A strand of `z` ends at `t_z + r z`, and other strands at
   `r' x` or `a x + r' y`, with any rates. By step 2 of the equation proof a point where the relation changes is one where
   two of them meet, so `z` is a fixed multiple of the difference of their starts. With `z` read just after `y` that gives
   types `x` and `y`. With `t_z = b x`, `b > a`, it gives `x` and `y - x`, and with `t_z = a x + s y` it gives
   `y` and `x - y`. Two linear functions that are not the same agree within a constant only near a line. ∎

*If.* By the [race-tree theorem](#race-trees) it is enough to give, for each residue of `x`, attempts for `y` and `z` and ends
whose order, with the classes, decides the relation. Read `y` at an end `a x` of `x`, `a > 0`, so its reader knows the residue of `x`.
Each boundary is an end of a copy of `z`, at a rate `r` of its own, against an end of `x` or `y`; matching coefficients gives the rates:

| `z` is read at | boundary | compared with | rates |
| --- | --- | --- | --- |
| `a x + c`, just after `y` | `z = p x` | `r' x` | `r' = a + p r` |
| | `z = q y` | `a x + r' y` | `r' = q r` |
| `b x`, `b > a` | `z = p x` | `r' x` | `r' = b + p r` |
| | `z = q y - p x` | `a x + r' y` | `r = (b - a) / p`, `r' = q r` |
| `a x + s y` | `z = q y` | `a x + r' y` | `r' = s + q r` |
| | `z = p x - q y` | `r' x` | `r = s / q`, `r' = a + p r` |

Every `r` and `r'` is positive, the constant of a boundary is that of the end, and `z = c` is an end of `z` against an end
with `r = 0` at its read. Where a constant depends on the residue of `y`, which the reader of `z` may not know, there is an
end for each residue and the classes pick one. A ray `y = m x` is `r' x` against
`a x + r'' y` with `r' = a + m r''`, so sectors need no read. Where membership changes within a constant of a boundary, one end for each offset in that
range tells which it is. A small `x` is known exactly to its reader, and the rest is a relation of two numbers; a small `y` is known to its
reader, which reads `z` just after it, the first row. [`sorter`](../../src/esolangs/languages/cod/tests/test_cod_class.py)
reads three odd numbers at once: the first row, which holds with `a = 0` too.
[`parity`](../../src/esolangs/languages/cod/tests/cod_compiler.py) reads `x >= 4` and odd `y` and `z`, and tells
`y >= x + z` for even `x` and `x > y + z` for odd `x`. For an even `x` one strand of `x` reads `y` at the bottom, and
another, twice as slow, reads `z`. For an odd one a cod reads all three in turn, as in `total`. It is right on the 328 tuples
within 3 of the boundary with `x <= 19`, `y <= 23` and `z <= 15`, and on all 14,400 up to 39.

So `z = |x - y|` cannot be told, since every residue has points of types `y - x` and `x - y`, though `y = x + z` and `x = y + z`
can. The union of two relations that COD tells need not be one. Nor can it tell `y >= x + z` for even `y` and `x > y + z` for odd `y`.

<a id="a-spare-number"></a>
**A spare number.** Read a fourth number `w` after `z`, and let the relation not depend on it. Then a program tells a relation of `x`,
`y` and `z` **iff for each residue of `x` and of `y` its points are of types `x` and `y`, or `x` and `y - x`, or `y` and `x - y`, or a ray
`y = m x` splits them into `x` and `y - x` above it and `y` and `x - y` below.** So `z < |x - y|` can be told now.

*Only if.* Two reads are left after `y`, so two cods can race for them: the first gets `z`, and the other `w`, which
it does not need. A third would read past the end, which raises. So, as in step 1 of the three-number proof, `z` is read at the
smaller of two times from `b x`, `a x + s y` and just after `y`. Only `b x` against `a x + s y` gives a ray, with `b > a` as `y` is read
first. Strands of `w` may be compared as well, but the answer does not depend on `w`: take `w` in a fixed class and larger than
every end of `x`, `y` and `z`. By the race-tree theorem below, the answer then depends only on the classes and on the order of the ends,
in which those of `w` with `r > 0` come last. Its other ends are within a constant of its read, an end of `x`, `y` or `z`, so as in step 2
the relation changes only where an end of `z` meets one of `x`, `y` or a constant. Above it a strand of `x` reads `z`, and step 2 gives `x` and `y - x`; below it the reader of `y` does, and gives `y` and `x - y`. ∎

*If.* Each candidate prints a tag when it reads, so the order of those tells which got `z`, and then runs the three-number construction for
its side with tags of its own. [`gap`](../../src/esolangs/languages/cod/tests/cod_compiler.py)
reads odd `x`, `y` and `z`: the strands of `x` and `y` each print a tag when they end, and the first to end reads `z`, counts it off and
prints. Its print comes before the other's first iff `z < |x - y|`. It is right on all 1,728 odd triples below 24. The same program
on three numbers raises, as the second cod reads past the end.

<a id="race-trees"></a>
**`k` numbers: race trees.** This is the class without the machine. A number's *class* is its value if that is below some
threshold, and else its residue modulo some `M`. A *race tree* is a set of *attempts*, each at a time: a constant, or an *end*
`t + r v + c` of an earlier attempt, with `t` that attempt's time, `v` its number, `r >= 0` and `c` rational. The `i`-th attempt
in time order gets `v_i`, ties in a fixed order, and there are never more than `k`. Which ends an attempt has, and which of
them make attempts, depends only on the classes of the numbers on its chain; a large number's class is known only at its
ends with `r > 0`. A program tells a relation **iff for some race tree whether a tuple
is in it depends only on the classes of the numbers and the order of the ends.**

*Only if.* Each read is an attempt. The cod that makes it descends from earlier reads along one chain and knows only their
classes. A strand of a large value dies within a fixed time or ends at `t + r v`, up to a constant that depends on the class,
so the times are ends; a cod that has not counted a large number off does not know its residue. A read past the last number raises. Between ends nothing depends on the values, so which cods print,
meet or read, and in what order, depends only on the classes and on the order of the ends, with constants as close as
the program needs.

*If.* Each attempt is a cod on its way to a read dot. It splits by class as in `classify`, and copies count the number off
at the rates of its ends, as in `compare`. Each end prints a tag of its own or walks to the next read dot, so the
tags print in the order of the ends. Ways cross as in [the circuit
proof](halting-cost.md#cod), with a filter for each known value. In `gap` the two strands of `x` and `y` make the
attempts that race for `z` and `w`: its first prints tell `z < |x - y|`, for every `w`, and its second ones `z < w + |x - y|` for odd `w`;
an even `w` dies without its print.
That is right on the 1,588 odd `x`, `y` and `z` below 24 off its boundary. Read as `z < |x - y|` instead, the second
prints give 145 wrong answers.

The one-equation, three-number and spare-number theorems are this read in the plane.

<a id="four-numbers"></a>
**Four numbers.** Read `x`, `y`, `z` and `w`, all large, with fixed classes. A *type* is a boundary's sign pattern, as for
three numbers. A program tells a relation **iff its boundaries in `z` and in `w` fit one cell of this table, on each side
of at most one ray in `x` and `y`**, with each choice made only from classes the reading cod knows:

| `z` is read | `w` right after `z` | `w` at an end of `x` | of `y` | of `z` |
| --- | --- | --- | --- | --- |
| right after `y` (`z`: `x`, `y`) | `x`, `y`, `z` | `x`, `y - x`, `z - x` | `y`, `x - y`, `z - y` | `z`, `x - z`, `y - z` |
| at an end of `x` (`x`, `y - x`) | `x`, `y - x`, `z` | `x`, `y - x`, `z - x` | ray | `z`, `x - z`, `y - x - z` |
| at an end of `y` (`y`, `x - y`) | `y`, `x - y`, `z` | ray | `y`, `x - y`, `z - y` | `z`, `y - z`, `x - y - z` |

*Ray:* an end of `x` and one of `y` race for `z`, as in `gap`. Where the end of `x` comes first `z` gets `x` and `y - x`
and `w` gets `y`, `x - y` and `x + z - y`. Below, `z` gets `y` and `x - y` and `w` gets `x`, `y - x` and `y + z - x`.

*Proof.* By the race-tree theorem each read is at the start, right after the one before, or at an end. With at most four
attempts, an end of `x` and one of `y` are the only pair that can swap order for large numbers: the other times grow along
one chain. A boundary in `w` is `w = (E - T) / r`, for an end `E` of `x`, `y` or `z` and the read time `T` of `w`; reading
off `E - T` in each case gives the cell. ∎

All boundaries in `w` share one `T`, so in a cell types of three numbers share the ratio of two coefficients: the ratio of `x` to `z`
in `y - x - z`, for one. In the ray's cell, the `x` and `y` part of `x + z - y` or `y + z - x` vanishes on the ray. The types
that never occur are `x + y`, `x + z`, `y + z`, `x + y + z`, `x + y - z` and `z - x - y`.

**More than one stack.** [`sorter`](../../src/esolangs/languages/cod/tests/test_cod_class.py)
reads three different odd numbers with three cods and prints which is the least, the
middle and the greatest, in that order. Each loses 2 in a round of 44 ticks. All three
read on the same tick, and their ways in and out differ by at most 38, so a lesser number
is printed first. A one-stack machine that reads the numbers in unary, one after the
other, cannot do this: the triples with `i < j < k` would make a context-free language,
and they do not.

So COD is neither weaker nor stronger than a one-counter or a one-stack machine. Races for
every read but the last decide which cod gets which number.
The order of two ends can decide an equation on a part of the plane only: `x + w = y + z`, read as `x`, `y`, `z`, `w`,
where `y <= x`.

For one-stack machines it is decidable whether some input makes them halt. For COD it
[is not](cod-emptiness-undecidable.md), though it is for each given input.

## Decleq

`a b c` sets `b` to `a - 1`. Every value written is 1 less than a value that was
there, so no value is ever above the greatest in the source or the input read so
far. A store that only grows up to an address is then bounded too.

Values can fall without end. But one below every address behaves as any other such
value: it is no cell, and the jump only asks whether it is at most 0. So put a floor
under the values, and finitely many states remain. A run goes on forever iff one
comes back.

## Flipscript

The page does not say how large a `num` can be. Here it is a double, so `2^53 + 1 - 2^53` is 0,
and there are fewer than `2^64` of them. A string is one from the source or the input, as no
operation joins two. A variable's name is a name from the source with a number shown after
it. So a program has finitely many variables, each with finitely many values, and
a `decay` counts down from a `num`.

If a `num` had no limit, two of them would be counters and the language Turing complete: `1 % (A + 1)`
is 0 iff `A` is 0, and the target of a jump is computed. The tests run two-counter machines
that stay small.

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

The compilers for BFStack (300 machines with digits up to 255 and up to 2), Bifunge (300)
and Minsky Swap (1,500) are compared with a
[simulator](../../tests/support/stack_machine.py), and wrong exits or a wrong start
give wrong answers. COD's sorter is right on all 210 triples of odd numbers up to 13, and
fails on some if its rounds are shorter than its ways out. A program that prints three numbers gives 2,197 outputs on as many triples. One that sheds a copy in each
round prints as often as it goes around, and fails if the copies go into a second cycle. Its automata are run for 12 random
ones on all inputs of up to 4 bits, `classify` for four sets up to 39, `total`
for 300 triples and `compare` for 1,352 pairs with eight sets of factors, 405 of them in the test.
The automata and `total` have a control. The criterion for an equation agrees with a search over all pairs of chains, not kept here,
at 400 random points of the plane for each of the 52 patterns of signs on two to five numbers. Its upper bounds are not executed, but for the time that a value
takes: 23 programs with a loop, changed at random from those here, halt after a time that is linear in the number read, along steps of 120, in a script not kept here. Clockwise's comparison is run for
`i, j <= 10`, and its steps are one-to-one on 400 random grids. Of its proof
above, step 3's `d` was the same in both runs of `x` in 99 random programs, in a script not kept here. It differed in 9 with characters of 8 bits.
