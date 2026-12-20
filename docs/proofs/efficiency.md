# Which languages run Turing machines fast

A two-counter machine takes exponential time to do what a Turing machine does, since a tape
is one number there. So [Turing completeness](turing-completeness.md) says nothing about speed.

A language is *efficient* here if for each Turing machine there is a compiler that takes an
input `w`, in time polynomial in its length, to a program that halts iff the machine does, and
within a polynomial in `t` steps if the machine halts after `t`. The program may read `w` instead.

Of the 88 Turing complete languages 68 are efficient, 7 are not unless two complexity classes
are equal, and 13 are not worked out.

## Efficient

**Two stacks of bits are enough**, since they are a tape with a head between them. Each of these 61 has a
compiler for them, whose programs take polynomially many steps for each one of the machine:

`///`, 1 + i, 1-866-025-4037, 3x, 6-5, `_@/"`, A Painter Ant, Algebraic Programming Language,
Back, Bitdeque, bit~, Bleh, Blindfolded Arithmetic, Boolfuck, brainfuck, BrainIf, Bruijndejx,
Chicken, Circlefuck, Collatz Multiverse, Combientièm, Dimensional, Eval, FALSE, Fargo, Fish,
Forbin, Hot, Inject, INTERCAL, Kiss, LaserFuck, moar cheese :3, Nandypants, Nybbleist,
oBrainfuck, Painfuck, Piet, Pilas, Q-BAL, Quassaunt, Retrograde, ROTfuck, S*bleq, Shakespeare,
Smu, Sonata, StackFlow, Stisp, Subleq, Super SNUSP, Thue, Trml, Tubes, Turing Code, Unary,
Underload, Unlambda, Very logical esolang, Whitespace, Yayimhere-like esolang II.

Of these, 43 are tested with two stacks. The other 18 only spell the steps of a program that one of the 43
runs, and their tests with counters check the spelling:

| Tested | Same steps |
| --- | --- |
| brainfuck | Back, bit~, Boolfuck, Circlefuck, Dimensional, LaserFuck, Nandypants, Painfuck, ROTfuck, Super SNUSP, Tubes, Unary |
| Turing Code | BrainIf, oBrainfuck |
| Bruijndejx | 1-866-025-4037, Hot, Kiss |
| A Painter Ant | `_@/"` |

The tests run up to 60 random machines each and compare both stacks with a
[simulator](../../tests/support/two_stacks.py). One more turns 24 bits around, which with
[counters](../../tests/support/counter_machine.py) would
take about `2^24` steps. Slow languages run fewer machines and 4 to 12 bits. The control
pushes the other bit.

- *Numbers.* Where a language divides, a stack is a number `n`. A bit `b` on top makes it `2n + 1 + b`,
  and 0 is empty. 1 + i has no remainder, and tells the bit by `(-1)^n`.
- *Tapes, strings and queues.* Each bit is a cell or a character. A queue holds both
  stacks, one from each end or with a mark between them.
- *Functions.* A stack is a function that picks one of three arguments, for a 1, a 0 and the bottom.
- *Calls.* FALSE returns to one of two places, and INTERCAL stashes one of three values.
- *6-5* names a jump's target by one character, so it has about a million. A machine needs a fixed
  number, and the input is written without jumps.
- *Unary*'s source is a count of zeros, exponential in what it spells. So its program is fixed
  and reads the input.

The other seven:

- **Cyclic tag**, **Bitwise Cyclic Tag** and **artppeice** are cyclic tag systems, and these run Turing machines in
  polynomial time (Neary and Woods 2006). **Monotonic Boolfuck** runs them too: the word is a row of
  cells that only grows, and one bit of each is set once it is read. Its test compares every bit read by 40
  random systems.
- **Globe** takes [a logarithmic factor](globe-turing.md).
- **SendStuff** runs any [one-dimensional cellular automaton](turing-completeness.md#sendstuff) with a blank
  background, a fixed number of commands for each generation.
- **Line** [draws Brainfuck programs](turing-completeness.md#bits-on-a-tape), and follows a constant number of lines for each
  command.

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

EGL's grid is declared in digits, so it can have exponentially many cells. The same argument one level up then gives
2EXP = EXPSPACE.

These run a Turing machine with an exponential slowdown, as two-counter machines do.

## Not worked out

2D-Reverse, B-tapemark, Backstroke, Caballo, !dragon!eater!67!loves!eating!children!,
IRC trench, kxgxyo, Lorry, Qrain, SLOW ACV MAMMALIAN, Suffolk, Taglate and Unsquare. Their
data can grow in more ways than the claim allows, and no fast compiler is known here.
