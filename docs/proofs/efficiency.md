# Which languages run Turing machines fast

A two-counter machine takes exponential time to do what a Turing machine does, since a tape
is one number there. So [Turing completeness](turing-completeness.md) says nothing about speed.

A language is *efficient* here if for each Turing machine there is a compiler that takes an
input `w`, in time polynomial in its length, to a program that halts iff the machine does, and
within a polynomial in `t` steps if the machine halts after `t`. The program may read `w` instead.
The compilers for A Painter Ant and cheeseburger write programs that never halt, and show the halt [another way](turing-completeness.md#one-endless-pass).

Of the 93 Turing complete languages 80 are efficient, and 13 are not unless two complexity classes
are equal.

## Efficient

**Two stacks of bits are enough**, since they are a tape with a head between them. Each of these 70 has a
compiler for them, whose programs take polynomially many steps for each one of the machine:

`///`, !dragon!eater!67!loves!eating!children!, 1 + i, 1-866-025-4037, 2D-Reverse, 3x, 6-5,
`_@/"`, A Painter Ant, Algebraic Programming Language, B-tapemark, Back, Bitdeque, bit~, Bleh, Blindfolded Arithmetic, Boolfuck, brainfuck, BrainIf, Bruijndejx,
cheeseburger, Chicken, Circlefuck, Collatz Multiverse, Combientièm, Dimensional, Eval, FALSE, Fargo, Fish,
Forbin, Hot, Inject, INTERCAL, Jumpless Language, Kiss, LaserFuck, moar cheese :3, Nandypants, Nybbleist,
oBrainfuck, Painfuck, Piet, Pilas, Q-BAL, Qrain, Quassaunt, Retrograde, ROTfuck, S*bleq, Shakespeare,
Smu, Sonata, StackFlow, Stisp, Subleq, Super SNUSP, Taglate, Thue, Trml, Tubes, Turing Code, Unary,
Underload, Unlambda, Vertical bar, Very logical esolang, Whitespace, Yayimhere-like esolang II, ZTOALC L.

Of these, 59 are tested with two stacks. The other 11 only spell the steps of a program that one of the 59
runs, and their tests with counters check the spelling:

| Tested | Same steps |
| --- | --- |
| brainfuck | Back, bit~, Boolfuck, LaserFuck, Painfuck, ROTfuck, Tubes, Unary |
| Turing Code | BrainIf, oBrainfuck |
| A Painter Ant | `_@/"` |

The tests run up to 60 random machines each and compare both stacks with a
[simulator](../../tests/support/two_stacks.py). One more turns 24 bits around, which with
[counters](../../tests/support/counter_machine.py) would
take about `2^24` steps. Slow languages run fewer machines and 3 to 12 bits. The control
pushes the other bit.

- *Numbers.* Where a language divides, a stack is a number `n`. A bit `b` on top makes it `2n + 1 + b`,
  and 0 is empty. 1 + i has no remainder, and tells the bit by `(-1)^n`.
- *Tapes, strings and queues.* Each bit is a cell or a character. A queue holds both
  stacks, one from each end or with a mark between them.
- *Qrain* has a bit in each queue of its tape. With no output `+` adds the inverse of the front, where an empty queue
  counts as 0, so `+-+[-++]--` turns 0 or nothing into 1, and 1 into nothing.
- *Functions.* A stack is a function that picks one of three arguments, for a 1, a 0 and the bottom.
- *Calls.* FALSE returns to one of two places, and INTERCAL stashes one of three values.
- *6-5* names a jump's target by one character, so it has about a million. A machine needs a fixed
  number, and the input is written without jumps.
- *Unary*'s source is a count of zeros, exponential in what it spells. So its program is fixed
  and reads the input.

### At a constant cost

**Claim.** In 46 of these a run of `t` steps of the machine takes at most `c (t + 1)` steps of the interpreter, where `c` depends on
the machine and not on `t` or the stacks.

A step is one of the interpreter's: a command, a rule applied, or in `///` a replacement. It may act on a
whole number or string at once, so this does not count bits.

**Proof.** Each compiler gives a state a fixed piece of code. It has no loop that goes round more often on a higher
stack, for the reason in the table. Where a round goes past the code of all states, that is as long for each.
Three [make copies](#copies-that-are-not-shared) that cost more the longer they are kept. ∎

| Why | Languages |
| --- | --- |
| A stack is a number or a string, and a push or a pop is a fixed number of operations on it | 1 + i, Algebraic Programming Language, Bleh, Blindfolded Arithmetic, Fargo, Piet, Q-BAL, Quassaunt, Shakespeare, Smu, Super SNUSP, Whitespace |
| A rule matches the state and a top at once, and a fixed number of rules apply | `///`, Inject, Sonata, Stisp, Thue, Trml |
| A command acts on the top, or on either end | Bitdeque, Eval, Fish, INTERCAL, Pilas, StackFlow, Underload |
| A cell holds the place of the top | 3x, cheeseburger, Chicken, Collatz Multiverse, Jumpless Language, S\*bleq, Subleq |
| Each stack has a tape of its own, and its top is under the head | Dimensional, Nandypants |
| `{` and `}` put cells in and take them out, so both tops stay beside a fixed number of cells | Circlefuck |
| One stack is the calls that are open, and a pop returns from one | FALSE |
| A state calls the next by name, and a stack is a function of what a pop does | Bruijndejx, Forbin |
| A state runs the next from [a chain of copies](#copies-that-are-not-shared) | 1-866-025-4037, Hot, Kiss |
| A copy costs nothing to pass on, as `C`, `G` and `O` hand over the last argument as it is | Very logical esolang |
| Arguments are evaluated first, so the table a state passes on is a value | Unlambda |
| One fixed program runs the machine from its input, and a step has no branch | ZTOALC L |
| `y` makes the states anew at each step, and a stack is a function of what a pop does | Yayimhere-like esolang II |
| One stack is the back of the deque, the other that of a block, which gets back its deque at each call | Nybbleist |

Six have a cost that falls due later, but only once for each step:

- Algebraic Programming Language, FALSE, Fargo and Forbin end the open calls after the halt, each in a fixed number of steps.
- Bleh works out a pushed stack when it is first looked at, and keeps the result.
- `///` moves the halting state past one stack, a bit at a time.

Bruijndejx's [compiler for counters](../../src/esolangs/languages/bruijndejx/tests/test_bruijndejx_class.py) passes a table of
states to itself, and its machine wraps a passed variable in a new closure without looking it up. So the table is one more link deep
at each step. On the machine that moves up to 64 bits, moving 32 bits twice more takes 42,745 steps with it, and 1,600 with the
compiler by name. The table grows with the machine: on one whose top is 32 bits it takes 34,425. Yayimhere-like
esolang II's table given to itself grows the same way, as its reduction does not update a shared argument.
The old compilers for Nybbleist and 3x pushed on one end of a queue and moved along a tape.

[Each class test](../../tests/support/two_stacks.py) moves 2, 4 and 8 bits from one stack to the other and back, with programs of the same size.
In 41 the last 4 bits cost exactly twice what the 2 before them do. cheeseburger never halts, and its test
counts one pass, of a fixed length, for each step. Blindfolded Arithmetic runs all of its program at each pass, and
its test finds no more passes than steps. Hot and Kiss start one round of the chain more or less, and each take 1,201 and 2,397 steps more for the 2 and 4 bits. Very logical esolang
takes too long for this, so its test counts up in bits: an increment with `k` carries takes 38,689 + 38,677 `k` steps, however late it comes. The control is brainfuck, whose compiler moves
along the tape to the top. There they cost 2.6 times as much.

Forbin runs a `for` inside a function as one step, so its test counts calls. No loop there goes round more than once.

#### Copies that are not shared

Hot, Kiss and 1-866-025-4037 rewrite only the head, and a copied argument is not evaluated once for all its copies. `S x y z` is
`x z (y z)`, so one copy of `z` comes out in a *wrapper*, `y z`, which costs a step or more to take off. A table of the states that is given to itself
is copied from its last copy, so it has one more wrapper at each step, and `t` steps cost `t^2`.

Let `f` be one step of the machine, as a function of the steps after it. The compilers write the fixed point `A A`, with

    A y = y (f . y),    (f . y) w = f (y w).

Let `y_0 = A` and `y_(k+1) = f . y_k`. Then `A y_k = y_k y_(k+1)`, which is `f (f (... (A y_(k+1))))` with `k` times `f`. So a *round*
does `k` steps of the machine and starts the next, longer one.

- *Outside `f`.* `f . y` is `S (K f) y`, and `S (K f) y w` takes two steps to `f (y w)`. `A` is `S I (S (K f))`, and `A y` takes a fixed number of steps to
  `y (f . y)`. Both leave `y` and `w` without a new wrapper. So `y_(k+1)` holds the `y_k` that the round before ran, and a round
  costs a constant for each step and one more. 1-866-025-4037 has `S` only as a term that may wrap more. It takes `A = o (r f q)` and
  `f . y = q y f`: `o x y` is `y (x y)`, `r f q y` is `q y f`, and `q y f w` is `f (y w)`.
- *Inside `f`.* Its arguments are the steps after it and two stacks. A state's code is fixed, so a step adds a bounded number of wrappers to
  each. Of the copies made only one is ever run, as one state is chosen and one of three branches. So each wrapper is taken off
  once at most, and all of them cost no more than was added.

So `t` steps cost at most `c (t + 1)`, though a single one can cost more. The tests also count to 16, 32 and 64 in bits, which takes up to 437 steps. Hot
and Kiss take 107 steps for each one in the second and in the last part of the run, and 1-866-025-4037 takes 1,365. With the table given to itself
that grows from 421 to 755, and from 1,543 to 1,710.

Very logical esolang copies the same way, but its table given to itself needs no chain. From its combinators `W x y = x y y` can be made so that both copies come out bare, and so can
`S x y z`, whose first `z` does. With `S x I` for `W x` instead, the second copy is wrapped, and an increment without carries grew from
40,087 to 46,439 steps over 204 of them.

The chain was found by a search: of the terms of 8 letters `S`, `K` and `I`, those that print forever at a steady pace in Kiss are few, and `SII(SI(S(KK)))` is `A A` for `f = K`.

### Not at a constant cost

Let the machine also read: a state goes on by the next letter of a word, whose last letter marks its end. A machine that reads
is compiled to one program for all words, with each letter spelled by a fixed number of characters. The program halts iff the
machine does.

**Claim.** In Bit~, Boolfuck, brainfuck, BrainIf, Monotonic Boolfuck, oBrainfuck, ROTfuck and Unary no compiler has
a constant cost, and [in 6-5](#6-5) neither. For one machine, no program at all takes `c (t + 1)` steps on the words that it accepts, for any `c`.

**Proof.** Li and Vitányi ([1985](https://ir.cwi.nl/pub/6341/6341D.pdf), Theorem 2.1) give a language that a machine with two stacks accepts in linear
time, and for which a deterministic Turing machine with one tape and one head, that reads its input once from left to right, needs
time in the order of `n^2`. Let the machine here halt iff the word is in that language.

A program in one of the eight is such a Turing machine. Its tape has cells with finitely many values, at most 256, and one
pointer. The rest of its state is bounded by the program: the place in it, the turn of the commands in ROTfuck, and the
bits left of a character that is read by the bit. A step looks at eight cells at most, moves the pointer by one at most and reads
at most one character. So `T` steps on a word of `n` letters take a time in the order of `T + n`
on the Turing machine. With `T <= c (t + 1)` and `t` in the order of `n` that is linear, for a language that needs `n^2`. ∎

#### 6-5

The claim holds for 6-5 too. Its tape has one pointer, which moves by two cells at most, but its cells are integers without a bound. A step changes one by 6 at most,
or sets it to a character, of which finitely many spell the letters. Marks and the numbers that a cell is compared with are part of the program.

**Proof.** A Turing machine with one tape and one head runs `T` steps of such a program in a time of `T^1.5`, up to a power of `log T`. If `T` is linear in `n` that is
less than `n^2`, and the theorem applies as above.

- *Blocks.* A cell is a block of binary digits with its sign. The head takes a count `t` of the steps along on a second track. To move past a
  block, to change it or to compare it takes a power of `log t`.
- *Widths.* A block made at time `t` gets `2 log2 t + c` digits. After `t` steps no value is above `6t + c'`. So it is full only at a time in the order of `t^2`. It
  then gets `2 log2 t' + c` digits for the time `t'` it is by then.
- *Room.* To widen a block, move all that lies beyond it, digit by digit. That takes the length of the tape, `T log T`, times a power of `log T`.
- *How often.* By time `T` only blocks made before a time in the order of `T^0.5` were ever full, and a step makes two at most. Each time the width
  about doubles, so each was full at most `log log T` times. That is `T^0.5 log log T` times in all. ∎

So the values in the cells do not help, as it takes long to fill one. This is argued, not run.

For the other 16 of the 70 it is not known. Of these:

- A Painter Ant, Back, moar cheese :3, Retrograde, Turing Code, Vertical bar and
  !dragon!eater!67!loves!eating!children! have no input, so the theorem does not apply.
- 2D-Reverse has a pointer for each of two planes. But each command can be undone, so a machine that forgets has to leave
  [a record](turing-completeness.md#2d-reverse), which is a third thing that grows.
- B-tapemark has two grids, but one of the two markers is the place in the program.
- Tubes has a plane of cells and one pointer.
- LaserFuck has a tape of 32-bit cells and one pointer. With at most a fixed number of lasers a program is a machine as above and has no constant cost. But `*` adds
  lasers without a bound, and both ways that one can go may lead to the same place. They take turns, so they are a second thing that grows.
- Painfuck has one pointer, but its cells have no bound and can be squared, so that a few steps fill one.
- Taglate has a queue, and its `t` changes all of it in one step.

### The other ten

- **Cyclic tag**, **Bitwise Cyclic Tag** and **artppeice** are cyclic tag systems, and these run Turing machines in
  polynomial time, [as below](#cyclic-tag-systems). **Monotonic Boolfuck** runs them too: [the word](turing-completeness.md#monotonic-boolfuck) only
  grows. Each one's test compares every bit read by 40
  random systems.
- **im a queue** runs [cyclic tag systems](turing-completeness.md#im-a-queue) with three bits to each of theirs, and
  at least half of what a pass removes is the system's. So the slowdown is by a constant that the system fixes.
- **SLOW ACV MAMMALIAN** runs [a ring in two arrays](#arrays-that-lose-their-middle).
- **Globe** takes [a logarithmic factor](globe-turing.md).
- **Lorry** [brings its fuel](lorry-turing.md) in loads that grow with the way.
- **SendStuff** runs any [one-dimensional cellular automaton](turing-completeness.md#sendstuff) with a blank
  background, a fixed number of commands for each generation.
- **Line** [draws Brainfuck programs](turing-completeness.md#bits-on-a-tape), and follows a constant number of lines for each
  command.

### Cyclic tag systems

Neary and Woods (2006) prove this. Here is a construction that is run.

**A ring.** The tape is a ring of cells. Each step reads a cell, writes it and moves right. Two
stacks are the ring `$`, first stack, `#`, second stack from its top, with blanks anywhere.

- *Pop.* The second stack's top is the first bit after `#`. For the first stack's, each bit moves on to the
  place of the next, so the last one is in hand at `#`.
- *Push.* The bit is put in with a mark, and each cell moves on by one up to a blank. If the mark
  comes round first there is none, and the step puts a blank after every other cell. So the ring only
  doubles if it is full, and has less than twice the most cells ever in use.

**A ring of `2^k + 1` cells as a word.** A symbol is one 1 among 0s. Its place names the symbol, and its length adds a fixed
amount to the *phase*, the place in the list of productions. So the phase can hold a parity and a state,
and what a symbol appends may depend on both.

The cell just written leads the word and has the state. The `2^k` others are candidates, and each changes the
parity. On a pass those read at parity 1 drop out, so the first stays and the number halves. Once it is 1 the leader
finds the parity odd. The last candidate, which is the next cell, drops out on the pass after, and is the only one
to do so then. The leader now puts the state in the phase for one pass, and the next cell acts on it, becoming the leader.
All others become candidates again, each with a blank after it if the ring doubles. That gives `2^(k+1)`.
In the halting state they append nothing, so the word empties.

A step takes `k + 3` passes over `2^k + 1` symbols, whose length is fixed by the machine. So `t` steps
of the stacks take `O(t^3 log t)`. [The tests](../../tests/proofs/test_turning_ring.py) compare the stacks of 61 machines, one of
which turns 24 bits around, and require that twice the bits take less than `2^6` times the steps. They skip
the 0s of a word, and check on a small system that this reads what the definition does.

### Arrays that lose their middle

In SLOW ACV MAMMALIAN `EXCRETE` adds to the end of an array and `CONSUME` takes the item at `(n - 1) // 2`. If
each `CONSUME` is followed by an `EXCRETE`, the items from the middle on are a queue, and those before stay. The
ring above is in this queue, three bits to a cell. An array that grows would lose its front item to the other half.
So to double, the ring goes round twice: first a second array gets an item of padding for each bit, then the new ring.

A 2 or 3 stands for a bit. After `CONSUME`, `SPRINT` reads item 2 or 3 of the array, which is padding and can hold any
value. So it goes to one of two arrays, where `EXCRETE` counts up, and the test of a counter does the rest.

This is tested in two parts. [61 machines](../../tests/support/middle_queues.py) run on lists that lose their middle, and
random programs for such lists run in the language. A whole machine's program is too large.

## Not efficient

**Claim.** Let the data of a program of length `n` be at most `p(n)` registers, for a polynomial `p`, and let a step change each
by at most `2^p(n)`, or copy or clear it. If the language is efficient then EXP = PSPACE.

After `t` steps each register is below `(t + 1) 2^p(n)`, apart from its start, so all of them take
`p(n) (p(n) + log t)` bits, up to a constant. Take any problem in EXP and a Turing machine that decides it in
time `2^q(n)` and halts iff the answer is yes. Compile it, and run the program for the polynomial in
`2^q(n)` steps that it may take. That needs polynomial memory, with the count of steps. ∎

| Language | Registers |
| --- | --- |
| FRACTRAN, REFRACTRAN | the exponent of each prime in the source |
| OwO | seven cells |
| Emblema | two registers and the count of the block |
| Container | the containers, which rules add constants to |
| Markont | how many orders of each kind the book holds |
| EGL | the grid |
| Backstroke | the place of each instruction |
| Suffolk | the cells and the accumulator |

Backstroke's instructions [permute those around them](turing-completeness.md#steps-that-can-be-undone), so a program of `n` always has
the same `n`, and one step moves each by less than the longest one's length.

Suffolk's pointer goes back to the start at each `<` and `!`. So it stays within the first `n + 1` cells, or the program has neither
and never changes one. `!` makes a cell at most 1 more. So after `t` steps each cell is at most `t`, and the accumulator
at most `t^2 + C t`, as `,` adds at most `C = 1,114,111`, the largest character code: `,.` reading `1` holds 49 after one step.

EGL's grid is declared in digits, so it can have exponentially many cells. The same argument one level up then gives
2EXP = EXPSPACE.

These run a Turing machine with an exponential slowdown, as two-counter machines do.

### IRC trench

**Claim.** If IRC trench is efficient then EXP = PSPACE.

It has one stack, and layers without end that could be another. But deep ones are slow to reach.

**Lemma.** If layer `k` ever moves, at least `2^(k-1)` steps have passed.

Layer `k` is *executed* if layers 1 to `k - 1` are all on `!`, as layer 0 executes `!`. Let `f(k)` be the least number of steps
between two times at which layer `k` is executed on different cells. Then `f(1) >= 2`, as layer 0 has to execute a
`^` and a `!`. For `k > 1` layer `k` moves in between, so layer `k - 1` is executed on `!`, then on `^`, and then on `!`.
So `f(k) >= 2 f(k - 1)`, and `f(k) >= 2^k`.

Layer `k` starts halted, and only moves once layer `k - 1` was executed on `,` and later on `^`. That takes `f(k - 1)`
steps, and for `k = 1` at least one. ∎

[A search](../../src/esolangs/languages/irc_trench/tests/test_irc_trench_class.py) over all layers that could be, in which a layer that moves lands on any cell
it likes, finds `2^k` steps or more up to `k = 7`.

So after `t` steps only `log2 t + 1` layers have moved. The others are all on the first cell. If that is `!`, executing
one never ends. If not, only the first of them is ever executed. So a run of `t` steps is that of a machine with one
stack and `O(log n log t)` bits besides.

**One stack and `s` bits, for `2^s` steps, take memory polynomial in `s`.** Let the machine empty its
stack at the end. Call the bits with the top of the stack a *surface*. An alternating machine checks
these claims, for surfaces `P`, `Q`, `R`, `S` and `h` steps:

- from `P` to `Q` in `h` steps, with the stack at the end as it was and never below that,
- the same with a gap: from `P` to `R` and from `S` to `Q`, where the stack is as high at `R` as at `S` and
  nothing below that is touched between.

A run is a tree of pushes with their pops and of runs one after the other. A claim of the first kind is split at the
deepest node with more than `h / 2` steps, into one with a gap and two without, each of at most `h / 2`. One with a gap
is split at the deepest node that holds the gap and has more than `h / 2` steps. Both parts with gaps then have at most
`h / 2`, and a part without one is split next. The machine guesses the surfaces and checks every part, so it takes
`O(s)` rounds of `O(s)` steps. Alternating polynomial time is PSPACE (Chandra, Kozen and Stockmeyer 1981).

Now take a problem in EXP, as above. The compiled program runs for `2^p(n)` steps, for a polynomial `p`. So `s` is
polynomial in `n`, and the problem is in PSPACE. ∎

### Unsquare

**Claim.** If Unsquare is efficient then EXP = PSPACE.

It has one stack of integers, an accumulator, and a list of open loops that is no longer than the program. A number is only used
by `+`, `-` and `x` on the accumulator, which add 2, take off 2 and double, and by a loop, which asks if
it is 0 or 1. If `m` steps are left and a number is more than `2m + 1` from 0, then one step later it is still more than
`2(m - 1) + 1` from 0, on the same side. So no loop will find it to be 0 or 1, and only its sign has to be known. The others take
`O(log t)` bits. So a run of `t` steps is that of a machine with one stack and `O(n log n + log t)` bits besides, as
[above](#irc-trench). Output changes nothing. ∎

<a id="kxgxyo"></a>
### kxgxyo

**Claim.** If kxgxyo is efficient then EXP = PSPACE.

It has one stack of integers. `x` adds the top to the number below, so two numbers with as many bits as the run has steps can be
compared, and the argument for Unsquare does not do. But they are only compared for being equal: `z` asks if the top is 0, and nothing else looks
at a number but `y`, which fails if it is not a character.

Let a program of length `n` run for `T` steps. Each number is below `10^n 2^T`. Take a random prime `p` with a fixed multiple of `n + log T` bits, and keep
all numbers modulo `p`. At a `z` the run goes wrong only if `p` divides a number that is not 0, and at a `y` only if it divides the number's difference to one of
1,114,112 characters. Each of these has at most `O(n + T)` prime factors, and there are at most `1,114,113 T` of them. So for enough bits nearly all `p` make no mistake.

Modulo `p` this is a machine with one stack and `O(n + log T)` bits besides, two numbers and the place in the program and the input. Its stack has a symbol for each number, which
is part of the surface. So [as above](#irc-trench) a run takes polynomial memory, and a majority over all `p` gives the answer. ∎

The prime has to be random. Modulo `2^61 - 1` a number that is doubled comes back after 61 times, and [some of the test's](../../src/esolangs/languages/kxgxyo/tests/test_kxgxyo_class.py)
400 random programs go wrong. Modulo a random prime of 128 bits none do.

### Caballo

**Claim.** If Caballo is efficient then EXP = PSPACE.

Its data gives integers to stacks of naturals, and there can be exponentially many stacks. But each command acts on one stack at
a time and adds up the results, so it is a *linear* map. So is `(x+y)`, and so is `[x]`, which is the sum of `x^k` over all `k`
up to the first for which nothing is left.

**Paths.** Take a run of `T` steps. No loop goes round more than `T` times in it. Let each loop always add up its first `T` rounds. Then
nothing changes: once nothing is left, all further rounds give nothing, as the map is linear. So the data at a place in the run is a sum over
*paths*. A path goes through the program with one stack. It picks a branch at each `(x+y)` and a number of
rounds at each loop, and counts as 1 or -1 by how many `-` it meets.

A path needs the top nine numbers, as `2` to `9` swap with those, how often each open loop has gone round, and
one stack of naturals. With loops nested `d` deep it can be about `n T^d` commands long, more than the run, as each loop always goes round `T` times or
fewer. A command adds at most 1, so its numbers are no larger than that, and take `O(log n + d log T)` bits. So it is a run of a machine with one stack and `s` bits besides, for `s`
polynomial in `n` and `log T`, and takes at most `2^s` steps. Zeros at the bottom are not kept, so that equal stacks look the same.

**Is anything left?** Let stack `w` get the number `c(w)`. Something is left iff the sum of all `c(w)^2` is not 0. That is the sum
over pairs of paths that end in the same stack. Such a pair is one path, then the other one backwards, so it is a run from the
empty stack to the empty stack. It remains to add up the signs of all these runs, in memory polynomial in `s`.

**Adding up.** Let `V(P, Q, h)` be the sum over the runs of `h` steps between surfaces `P` and `Q`, of the first kind
[above](#irc-trench), and `G` that for the runs with a gap. A run is in just one way a first step and the rest, or a push, what is
above it, the pop and the rest. So it is one tree with at most two branches at a node, and the split above is in one
place only. Then `V` is a sum, over all surfaces and lengths at that place, of products of at most three values of `V` and `G`
for at most `h / 2` steps. The same holds for `G`, but for one `V` that is split next. So the recursion is `O(s)` deep. Each level
keeps the surfaces it is at and one partial sum.

The sums are below `2^(2^q)` for a polynomial `q` in `s`. So count modulo `m`, for each `m` up to `2^(2q)`. A number that is 0 modulo all of those is a
multiple of all primes up to there, whose product is larger, so it is 0. Then all numbers take polynomially many bits.

**The run.** Keep the place in the program, with how often each open loop has gone round, and a count of steps. At each
command and at the end of each round ask whether anything is left, which is all that decides what is next. So whether a program halts
within `T` steps takes memory polynomial in `n` and `log T`. Now take a problem in EXP, as above. ∎

On random programs the sums over `T` rounds agree with the interpreter.

### How hard these are

Ask if a program halts within `T` steps, with `T` in binary. For an efficient language this is EXP-hard, by the argument above. It is easier
for twelve of the thirteen here, unless EXP = PSPACE.

**Claim.** It is EXP-complete for EGL, and PSPACE-complete for the others.

**EGL.** `T` steps can be run one by one in time exponential in the length of `T`, and they reach at most `T` cells. The other way, take a
[ring machine](halting-cost.md#the-hard-machine) with `m` bits, for `m` in digits. It runs a Turing machine for exponentially many steps, if `m` is
at least as large. EGL has a block of cells for each bit, and the head's block also holds the state. A loop tests the cell on which it was opened, wherever the
pointer is by then. So `(->>>)` moves on if that cell is 1, and the main loop goes on while a cell in the first block is 1.
A mark on the last block tells the head to go around, and `|` gets there from the first block and back. So only the declared width depends on `m`.
[The test](../../src/esolangs/languages/egl/tests/test_egl_class.py) runs rings of 1, 5 and 40 bits. This does not make EGL efficient, as one grid has to do for every `t`.

**In PSPACE.** The proofs above run `T` steps in memory polynomial in the program and `log T`.

**PSPACE-hard.** Take a machine with `n` bits of memory, that halts iff the answer is yes. Its program tests and flips bits, and has polynomially
many states. If it halts then within `2^q(n)` steps, so `T` has polynomially many digits. Hold bits `x_1, ..., x_n` as

    N = p_1^x_1 ... p_n^x_n

with the first `n` primes. Then `N` is at most `2^O(n log n)`. A bit is tested by dividing by `p_i`, and flipped by dividing or multiplying.

- *Two counters* do that in `O(N)` steps, with `O(p_i)` states. [The compilers](turing-completeness.md) for Caballo, Container, EGL, FRACTRAN, Markont, OwO,
  Suffolk and Unsquare give programs of polynomial size, and a step of the two-counter machine takes polynomially many in the counters' size.
- **Emblema** holds one number, and multiplies and divides it by 2 and 3. It can do so by `n` primes.
- **kxgxyo** holds one number too, and [divides](turing-completeness.md#kxgxyo) by `D` with a number of states polynomial in `D`.
- **Backstroke** and **REFRACTRAN** only take steps that can be undone. The compilers keep a history as a number, which grows exponentially
  with each step. But polynomial memory is as strong if each step can be undone (Lange, McKenzie and Tapp 2000). Then one bit tells the two ways into a state apart, so
  no history is needed. Each bit has a track in Backstroke and a prime in REFRACTRAN.
  [Two](../../src/esolangs/languages/backstroke/tests/test_backstroke_class.py) [tests](../../src/esolangs/languages/refractran/tests/test_refractran_class.py)
  run such a program, which counts through all values of `n` bits in about `2^n` rounds.
- **IRC trench**'s [compiler](turing-completeness.md#irc-trench) holds one number and multiplies and divides it by 2 and 3, or by `n` primes. But it needs a new layer for each three
  operations, which takes 30 times as long. If the number stays below `30^k`, then `k` layers on the ring are enough, with one more on a ring of its own. That one's has `1`s on it
  too, so layer 0 finds the next stretch of `30^k` ticks again and again. From the ramp the last layer goes down the left side of the common ring, whose
  corner turns it away to the left. There it passes a `1`, and a wide tick takes it over a corner onto its ring. `N` needs `k` polynomial in `n`, and an operation takes `2^O(k)` steps.
  [The test](../../src/esolangs/languages/irc_trench/tests/test_irc_trench_class.py) counts through all values of two and three bits. ∎
