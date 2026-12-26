# How few numbers or stacks are enough

The [compilers](turing-completeness.md) use two counters, or two stacks. This is whether one fewer does,
for languages where that has a short answer.

**One of them is never enough if it can only be counted on or stacked on.** If the rest of a program's state has
finitely many values, it is then a machine with one counter or stack, whose halting is
[decidable](weaker-classes.md#one-stack).

| Language | Enough | One fewer |
| --- | --- | --- |
| StackFlow | [three stacks](stackflow-stacks.md) | finite-state |
| INTERCAL | two variables that are stashed | one stack |
| FALSE | the stack, with calls that nest without a limit | one stack |
| Eval | [one stack](#eval) of 0, 1 and 2, with three items on the other | one stack |
| Container, EGL, Emblema, Markont, OwO | two numbers that grow | one counter |
| 3x | [two numbers](#3x) under fixed keys | halting is decidable |
| Pilas | [two numbers](#pilas-and-others-that-add), at fixed heights of the stacks | halting is decidable |
| 6-5, Suffolk | [two cells](#pilas-and-others-that-add) on a tape of fixed length | halting is decidable |
| kxgxyo, Unsquare | [two numbers](#pilas-and-others-that-add), at a fixed height of the stack | halting is decidable |
| S*bleq, Subleq | [two cells](#pilas-and-others-that-add) in a memory of fixed size | halting is decidable |
| 1 + i | [one complex number](#1--i-and-chicken), at a fixed height of the stack | one stack |
| Chicken | [one cell](#1--i-and-chicken) that holds a number | one stack |
| Fish | [one number](#fish), at a fixed height of the stack | one stack |
| FRACTRAN, REFRACTRAN | its one number | finite-state |
| Qrain | [one queue](turing-completeness.md#qrain) of bits | finite-state |
| SendStuff | its one number, with two sends waiting | one stack |
| Algebraic Programming Language | functions of one argument | no data |
| Blindfolded Arithmetic | [two registers](#blindfolded-arithmetic), one of them scratch | the input does not matter |
| Piet | one number on the stack and [one item above it](#piet) | one stack |
| Q-BAL | one variable | finite-state, but for the line number |
| Shakespeare | one character with a value | no data |
| Super SNUSP | [one cell](#super-snusp) and two items on the stack | one stack |
| Whitespace | one number on the stack and one item above it, without the heap | [no data](#whitespace) |

- **INTERCAL.** A variable has 16 or 32 bits and at most 80 `NEXT`s are open. So only what is stashed
  grows, a stack for each variable.
- **FALSE.** Numbers have 32 bits. So `ø` reaches only so far down, and what it can read is part of the top.
  If calls nest to a fixed depth, only the stack grows. If the stack stays below a fixed height, only
  the calls do, which are a stack of places in the source.
- **Those with two numbers.** Each step changes a number by a bounded amount and tells only which of finitely many cases
  holds. The numbers that stay bounded are part of the control.
- **FRACTRAN.** A run is its number and nothing else.
- **Qrain.** Every command but a move acts on the current queue, and the output holds at most seven bits. So with
  that queue bounded too a run is finite-state. The [class test](../../src/esolangs/languages/qrain/tests/test_qrain_class.py)
  runs every machine with no move.
- **REFRACTRAN.** A run is its number, the fraction it has reached and which way it searches. The
  [proof](turing-completeness.md#the-other-languages) keeps the counters and a history in its powers.
- **SendStuff.** The [proof](turing-completeness.md#sendstuff) runs the machine as cells in the bits of the
  one number sent. A node with one target and one result leaves nothing waiting, so only the side chain
  that prints does, and the class test finds at most two sends waiting. In general what waits is a
  stack of places and results; with every number bounded, that is all that grows.

## One number

The last seven multiply and find remainders. So one number `2^a 3^b` holds both counters: an
increment multiplies it by 2 or 3, and a test is whether it divides. No other value is kept from one step to the
next.

Each has a second compiler in its class test that does this. They run the 162 machines of
[the others](turing-completeness.md) that halt within 300 steps, and print or return the same counters.

**Nothing bounded is needed besides,** but in Blindfolded Arithmetic, Piet, Super SNUSP and Whitespace.

- **Algebraic Programming Language.** Each function has the number as its one argument.
- **Blindfolded Arithmetic.** The number is `i`, and holds the state too. Each rule sets `a` before it
  reads it: [below](#blindfolded-arithmetic).
- **Piet.** The state is the place in the picture, and the stack holds two items at most: [below](#piet).
  With every value bounded the stack can still grow, as a loop that pushes 1 does, so one fewer is one stack.
- **Q-BAL.** The number is the one variable. The remainder is added to the line number at once.
- **Shakespeare.** Two characters, and only Juliet's value matters. Romeo speaks, and his value is only set to be
  printed. With one character nothing has a value but 0, since a sentence sets the other one on stage.

### 1 + i and Chicken

**1 + i.** The number is `a + bi`. It and its conjugate add to `2a` and differ by `2bi`, which are 0 iff the counter
is. The state is above it, and the stack never holds more than seven values. If the height is fixed and the numbers are bounded,
only the calls grow. If it is not, `(` and `)` move values between top and bottom, so the stack is a queue, and no number has to grow.

**Chicken.** The number's decimal digits are a queue: a 4, then a 1 for each of one counter, a 2 for each of the
other and 3s, in any order. `+` with a string joins texts, and a load from a string reads its first digit `d`.

- `n` joined with `w` puts the digit `w` at the back.
- `1` joined with `n`, less `n`, is `10^L` for `L` digits. `10^L d` less takes `d` off the front.

An increment puts its digit at the back. A decrement turns the queue until its digit is in front and makes that a 3, or
until the 4 is, when the counter is 0. Then it turns the queue until the 4 is in front again. If numbers and strings are
bounded, only the array's end grows.

The tests of [1 + i](../../src/esolangs/languages/one_i/tests/test_one_i_class.py) and
[Chicken](../../src/esolangs/languages/chicken/tests/test_chicken_class.py) run the 162 machines this way.

### Fish

The number is `n = 3^x 5^y`, and the state is the place in the box. `*` and `%` are exact, but `,` gives a float, which is
wrong for `3^40 / 3`. So `n / p` is `n^2 % (p n - 1)`: for `n = p m` that is `p^2 m^2` mod `p^2 m - 1`, where `p^2 m`
is 1. The stack never holds more than four values. If its height is fixed and the numbers are bounded, only the
stacks that `[` opens grow. If it is not, `{` and `}` make it a queue, and no number has to grow.

[The test](../../src/esolangs/languages/fish/tests/test_fish_class.py) runs the 162 machines this way.

### 3x

Here the stack has a fixed height and the keys of the variables are fixed. Else one number is enough: the
[first compiler](turing-completeness.md#the-other-languages) keeps a tape of bits, a key for each cell, and
only the head's place grows.

**Two.** The counters are two variables and the state a third. Loops that run once pick the state's lines.

**One.** Say that what is kept past a loop's test is one number `N` and a rest with finitely many cases, and
that nothing is read. `x` is `(c - b) / a`, so every value is a rational function of `N`, which the place and the
rest give. A test only tells whether one is 0, and a key only whether one is a fixed key. So each case has finitely
many `N` that are told apart, or on which `x` divides by 0. All others go the same way, which halts or comes
round to a cycle that puts `G(N)` for `N`, with `G` a rational function. Whether `N, G(N), G(G(N)), ...` meets
one of the finitely many `N` that leave the cycle is decidable:

- If `G` is constant, look at two rounds.
- If `G` has degree 1, `N` is a ratio of two sequences that a 2 by 2 matrix makes. Meeting a given value is a zero
  of a linear recurrence of order 2, which is decidable.
- If `G` has degree 2 or more, the size of numerator and denominator grows from some bound on, which `G` gives.
  Below it there are finitely many fractions. So the sequence repeats, or passes every one of the `N` for good.

If it does, the run goes on from one of finitely many pairs of a case and an `N`. So it halts, stays in a cycle, or
comes to a pair again. ∎

[The test](../../src/esolangs/languages/three_x/tests/test_three_x_class.py) runs the compiler with two numbers.

### Pilas and others that add

Here what holds values has a fixed size: Pilas's stacks, the tapes of 6-5 and Suffolk, the stacks of kxgxyo and Unsquare and the
memory of Subleq and S*bleq. With bounded numbers instead, that has to grow.

**Two.** The [first compilers](turing-completeness.md#the-other-languages) keep two counters and the state, and every other
value is a constant, or near a multiple of a counter or a sum of two. kxgxyo's holds both counters in `2^a 3^b`, and a
division keeps copies of it and the quotient it builds.

**One.** Say that nothing is read, and that a run keeps to finitely many cases. A case fixes the place in the program, whose turn it is in Pilas,
the size of what holds values and, for each value, integers `c` and `d` that make it `c N + d`, for one number `N`. A copy of
`N` or a multiple of it is thus no second number.

A step adds, subtracts, doubles, copies or sets a value, so it takes a case to one form in `N`. A step looks at a value only
to compare it with a constant: Pilas's `{` and 6-5's `7` ask if it is equal, kxgxyo's `z` if it is 0, Unsquare's loops if it is 0 or 1, Subleq's jump if it is at most 0,
Suffolk's `!` stops at 0, and a value that prints must be a character. Subleq also reads an address, or jumps to one, from a value, and asks of it
what the memory holds there. If `c = 0` each asks nothing of `N`. Else all `N` above some bound get the same answer, and so do all below
its negative. So set the finitely many `N` between apart. If the form after a step is no case, or is one with another number `N'` in it, compare the two:

- If they are the same line of points, `N'` is `g N + h` with fixed rational `g` and `h`.
- If not, they share at most one point. So only finitely many `N` go on in one of the finitely many cases.

Set these apart too. All other `N` above the bound go the same way, and so do those below its negative, which halts or comes round to a cycle that puts
`g N + h` for `N`. Whether that meets a given number is decidable: the sequence is constant from its second term on if `g = 0`,
repeats if `g = -1`, and moves by `h` each time if `g = 1`. Else its distance from `h / (1 - g)` is multiplied by `|g|` each time.
If it meets one that is set apart, the run goes on from one of finitely many pairs of a case and an `N`. So it halts, stays in a cycle,
or comes to a pair again. A run of Suffolk ends when its state comes back, and this tells that too. ∎

The class tests of [Pilas](../../src/esolangs/languages/pilas/tests/test_pilas_class.py) and
[6-5](../../src/esolangs/languages/six_five/tests/test_six_five_class.py), [kxgxyo](../../src/esolangs/languages/kxgxyo/tests/test_kxgxyo_class.py), [Suffolk](../../src/esolangs/languages/suffolk/tests/test_suffolk_class.py),
[Unsquare](../../src/esolangs/languages/unsquare/tests/test_unsquare_class.py), [Subleq](../../src/esolangs/languages/subleq/tests/test_subleq_class.py)
and [S*bleq](../../src/esolangs/languages/s_bleq/tests/test_s_bleq_class.py) check this. The others run machines whose counter 0 is first doubled
seven times, from 16 and from 64. Every value but the program's own constants stays within 100 of a sum of at most two of its values, each
taken up to twice, and they keep as many values. Two controls fail: a cell that counts the increments as well, which is 4 / 3 of the counter,
and 6-5's compiler for a tape of bits. A division in kxgxyo takes `N` steps, so its counters start at 12 and 14, and
the bound is 1,000, above the states' numbers.

### Eval

**One.** `*` reverses the stack, so it is a queue: its top is the front, and an item goes in at the back as `*`, a push, `*`.
[`compile_cyclic`](../../src/esolangs/languages/eval/tests/test_eval_class.py) runs a cyclic tag system on it, with
the word above a 0, a bit `b` as `b + 1`. The right stack holds one string, a round of the productions,
which runs itself last unless the word is empty. A test parks the bit on the right stack, over that string, as the
two-counter compiler does, so it never holds more than three. Each call but the last returns, and the last has nothing
after it, so a call that waits on another only does so for the length of a test.

**One fewer.** If both stacks keep below some height and their numbers below some size, then only the calls grow, which are a
stack of places in strings from the source. Then a run is a machine with one stack.

The test runs 40 random systems, and finds the right stack at most three high, the left one's numbers at most 2, and at
most two calls waiting. Both other compilers fail it: the
two-counter one keeps the heights but its numbers grow, and the two-stack one keeps a string for each state, on a stack
18 high for a machine of 14 states.

### Blindfolded Arithmetic

**Two.** `i` starts as the input, `n = 3^x 5^y P`, with a prime `P` for each state. The program is a list of
rules "if `q` divides `n`, multiply it by `p / q`", which run in order, over and over. An increment in state
`P` is `P -> 3P'`. A decrement is `3P -> P'` and then `P -> P''`; if `P' = P`, the first goes to a second
prime for the state, and a third rule leads back. Each rule uses only `a` besides:

1. A constant `c` is `a = c i`, by doubling and adding `i`, and then `a / i`. To add `c` to `a`, multiply
   it by `i` first. Bits of `c` add `i`, `2i`, `4i` and so on, so `i` ends up doubled; step 5 undoes it.
2. Take `2^k` above `p` and `q`, and `M = floor(2^k n / q)`. It is 0 mod `2^k` iff `q` divides `n`.
3. A residue mod `2^k` needs only doubling: `a = i / 2^k`, doubled `k` times, and `a = i - a`.
4. `(M + a - 1) / M` is `b`, 0 if the residue is 0 and else 1. `(b + c)^2 = c^2 + (2c + 1) b`, so
   squaring, doubling and adding a constant make it `p` for 0 and `q` for 1.
5. Multiply `M` by that and divide by `2^k`, rounded up. The floor in 2 took off less than 1 of this, so
   it is `n p / q` or `n`.

To halt in state `P`, divide by `b` for `q = P`: `i` is then `2^k 3^x 5^y`.

**One.** If it is not `i` it starts at 0, and if it is `i` it starts positive. `+` and `*` keep 0 and positive
as they are, `-` gives 0, and `/` gives 1 or halts. So whether and when it halts does not depend on the
input, and it is within two passes or never.

[The test](../../src/esolangs/languages/blindfolded_arithmetic/tests/test_blindfolded_arithmetic_class.py) runs
the 162 machines on `a` and `i` alone, in at most 1,422 lines.

### Super SNUSP

The cell is `n = 3^x 5^y P` and the program the rules of [Blindfolded Arithmetic](#blindfolded-arithmetic), in
a loop. It never leaves the one cell. The stack starts with a `C` that every `q` and `2^k` divide, so
`n / q` is `n (C / q) / C`: a constant to multiply by goes above `C` and comes off again.

A test puts `M = floor(2^k n / q)` above `C` and `2^k - 1` in the cell, and `&` leaves the residue of `M`. `?` then
picks one of two rows, which multiply `M` by `p` or by `q`. So the stack never holds more than two items.

[The test](../../src/esolangs/languages/super_snusp/tests/test_super_snusp_class.py) checks that on each machine.

### Whitespace

A constant has to be pushed before it is used. So the question is how high the stack gets.

| Stack | With calls | Without |
| --- | --- | --- |
| three items | Turing complete | Turing complete |
| two | Turing complete | halting is decidable |
| one | halting is decidable | finite-state |

**Three, without calls.** Copy `N`, push 2 or 3 and take the remainder, then jump on it.

**Two, with calls.** The copy and the 2 do not both fit. So a subroutine takes 2 off `N` and calls itself, until `N` is 0 or negative.
It puts 0 or 1 above `N` to say which. After each call it jumps on that, adds the 2 again, and puts the same answer back.
So `N` is as it was, with the answer above it, and the calls that are open have counted.

**Two, without calls.** Take a program that never goes above two items and runs no call. If the stack
holds nothing but constants that the program pushes there are finitely many cases. Else it holds a computed number `N`, and the other
item is such a constant or a copy of `N`, since to change it with a constant takes a third. So `N` can only
become `N + c`, `c - N`, `c N`, `N / c` rounded down, `N^2`, or a number that is bounded or
`N + c`: `N % c`, `c / N` and `c % N`. A jump only tells whether a constant or `N` is 0 or
negative.

So while `|N|` is above some bound `T` that the program gives, the next place and sign depend only on the place and
the sign. They then go around one loop. If that squares `N`, or multiplies it by more than it divides, then `|N|`
grows forever from some point on. If it divides by more, `|N|` falls below `T`. If the two are equal, a lap adds to `N` an amount
that depends only on `N mod M`, with `M` the product of the divisors, and `N mod M` after the lap depends only on
that too. So the amounts repeat, and their sum over a period tells whether `N` grows, stays or falls below `T`. Each case is
decidable. Below `T` there are finitely many states. So the run halts, repeats one, or stays above. ∎

**One.** No arithmetic is possible, so the stack holds one of the program's constants or nothing. What grows is
only the stack of calls.

The tests run 150 machines with two items, and measure the height, which is three for the compiler without calls. They
also run 300 random programs with two items and no calls from two numbers of 81 digits. Both go through the same places
while both numbers are large. The control, with three items, tells odd from even.

### Piet

Two items are enough, unlike in Whitespace without calls: `pointer` turns by a copy of `N` mod 4, and
`N` stays below it.

| Stack | Piet |
| --- | --- |
| two items | Turing complete |
| one | finite-state |

**Two.** A test makes `N` into an `M` whose residue mod 4 turns the pointer, then copies `M` and turns by it.
Each way out works `N` back from `M` and takes 2 or 3 off it if it divides.

- *By 2,* `M = 2N + 1`, which is 1 mod 4 if 2 divides `N` and 3 if not: down or up. `N = (M - 1) / 2`.
- *By 3,* write `N = 3q + r`. Then `M = floor(4N / 3) + 3 = 4q + r + 3`: up, right or down for `r` = 0,
  1 or 2. `q = floor((M - 3) / 4)`, and `N = 3q + r`.

Each step needs `N` and one constant, or `M` and its copy. Each state is a row. Its ways out run on white
tracks of their own to a column for the state they go to, down it, along the bottom and up a column at
the left into that state's row. White turns clockwise when black stops it and goes straight across white,
so the tracks cross and join without commands.

**One.** No command takes two values, so a value is pushed, read, or the result of `not`. A number read
from the input acts only through `not`, its residue mod 4 or 2, and being printed.

[The test](../../src/esolangs/languages/piet/tests/test_piet_two_items.py) runs the 162 machines, which
print the same counters with never more than two items. With the ways out of either test swapped they
do not.
