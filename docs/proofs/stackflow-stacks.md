# StackFlow needs three stacks

The wiki page compiles two-stack machines to four stacks, and asks what three or two can do.
Three are Turing complete. Two are finite-state, and one always halts.

This takes the syntax as the page gives it: "all mentioned stack numbers in a set of rules must be
different". So a rule pushes at most one symbol on each stack, and none on the one that it pops
next. The page's construction for four does not keep to that: it pushes the next state on
stack 1 and then pops stack 1. Nor does its sketch for The Waterfall Model, which pushes several
symbols on a stack in one rule.

## Two stacks or one

With two stacks a rule pushes at most one symbol, on the stack that it does not pop. So
it takes one symbol off and puts at most one back, and the stacks together never hold more
symbols than at the start. There are finitely many such states. A program
halts or repeats one, and which of these is decidable. A further stack that is only
printed on changes nothing, as no rule pops it. ∎

It can take long to repeat: one with 12 symbols did after 350,203 steps.

With one stack a rule pushes nothing. The symbol at the tail has to halt or push itself back,
so it halts.

## Three stacks

**Claim.** Each two-counter machine has a program with three stacks that halts iff the
machine does, with the counters as the heights of two of them.

Stacks 2 and 3 hold a counter each, as `1`s on a tail `end`. Stack 1 has the state on top. What is under it is
left over and never popped again.

A rule knows only the symbol it runs for. So the state and the symbol read can
meet in just one way: which of the symbols that know the state is popped. Let
state `s` read stack `R`, and let `O` be the other counter's.

1. `s` puts `one` on 1 and `split` on `O`, and pops `R`.
2. The symbol read puts its value on 1 and pops `O`. The tail `end` also puts itself back.
3. `split` puts `left` on `R` and `right` on `O`, and pops 1.
4. The value pops `R` if it is 0 and `O` if it is 1.

Now one of `left` and `right` runs first, and all of these but the value and `right` know `s`:

- **On 0:** `left` puts `pass` on `R` and `zero` on 1, and pops `O`. There `right` pops 1, so `zero` runs.
  It puts the next state on 1 and pops `R`, where `pass` pops 1.
- **On 1:** `right` pops 1, so `one` runs. It puts `was one` on `O` and pops `R`. `left` does
  the same as before and pops `O`, but now `was one` runs. It puts the next state on 1
  and pops `R`, where `pass` pops 1. `zero` stays under the state.

Either way stacks 2 and 3 are as they were, less the `1` if one was read. That is a decrement with a test. `pass` is there
since no rule may push a state and then pop it.

**Increment.** Read the other counter. On 0, `zero` also puts a `1` on `O`. On 1, both
counters need one: `was one` puts `add` on `O` and `restore` on 1, and pops `R`, where `pass` pops
1. `restore` puts the `1` back on `R` and the next state on 1, and pops `O`. There `add` puts a
`1` on `O` and pops 1. ∎

The [test](../../src/esolangs/languages/stackflow/tests/test_stackflow_class.py) compiles 301 machines
and compares those that halt with a simulator. They print on a fourth stack, which is never popped.
It also runs 300 random programs with two stacks until they halt or repeat a state.

## If rules may push anywhere

The page's own programs break its rule, so take it away: a rule may push any symbols on any
stack and then pop any. Three stacks are still enough. Two can now grow forever, by
`push a on 1; push a on 2; pop 1`, but [halting is still decidable](#halting-is-decidable), so they
are not Turing complete. Nor can they compare two numbers.

**Claim.** Let a program with two stacks start with `u` or `u'` on the left one and `v` or `v'` on the
right one. Then it is not possible that it halts from just `(u, v)` and `(u', v')`, or from just the other two.

Colour each symbol by the stack that it starts on, and give what a rule pushes the colour of the
symbol that it runs for. A *turn* is a longest run of pops of one colour.

1. When a turn starts, each stack holds its own colour only. This is so at the start. In a turn
   of the left colour, all that is pushed has that colour, and no symbol of the right colour is
   popped. So the left stack stays pure, and the right one is pure up to a height and has
   left-coloured symbols above that. The turn ends when a right-coloured symbol is popped, and by
   then all above it are gone.
2. A rule depends only on the symbol and its stack. So what a turn does depends only on the
   word that its own stack holds, and it leaves the other word as it was. Each stack's words at
   its turns then follow from its first word alone.
3. So each first word has at most one turn at which the run ends, by halting or by never ending that turn. The
   earlier of the two words' turns decides. Two turns of different colours are never at the same time.
4. Of the four words, take one with the earliest such turn. It decides both of its pairs, so they
   end alike. But in the claim, each word is in one pair that halts and one that does not. If no
   word has such a turn, nothing halts. ∎

So with the input on the two stacks no program halts iff two numbers are equal, or iff two bits
differ. With all of the input on one stack this says nothing.

The test looks for such a four among 3,000 random programs. Its control is three stacks, where
the compiled machine that compares its counters is one.

### Halting is decidable

**Claim.** It is decidable whether a program with two stacks halts, if its rules may push any words on both.

**Boxes.** Put the stacks end to end: the left one from the bottom up, a token, the right one from the top
down. To pop a stack is to move the token over the next symbol on that side. That symbol gives way to
the words that its rule pushes, with the token between them, and the token moves again. The token carries
nothing. So call a symbol and all that comes from it a *box*. A box is always one piece of the line. When the token
leaves it on one side, what is left of it is all on the other, where the token next enters it. So the
sides where the token leaves a box, in order, depend on the box's symbol and stack alone, not on what is around it.

Run each symbol's box alone, sending the token straight back whenever it leaves. The box *dies* if nothing is
left of it, *halts* if it meets a halt rule, or else it is *lasting*. A lasting box leaves to the left `l` times in all and to the
right `r` times, each a number or ∞. It may also keep the token forever.

**Certificates.** Take a table which says of each symbol that it dies, that it halts, or that it is lasting with bounds on `l` and `r`.
The first two are checked by running the box. For a lasting symbol, its rule gives a line of boxes, its children. Run it
for some number of steps, the token sent back at both ends. In that time it must not halt, die or pass a
bound. One child at least must be lasting. A *wall* to the left is a lasting child which the token is in or to the right of,
and which has left to the left as often as its bound allows. The run must come to

- a wall to the left if `l` is bounded, and one to the right if `r` is, and
- for each child that halts, a wall between it and the token.

The start is checked like a rule, with both bounds 0, as a pop from an empty stack would end the run.

*A table that passes is right.* Suppose that each lasting box keeps to the table for fewer than `t` steps inside it.
The first step in a box pops its symbol, so in `t` steps of a box each child has fewer than `t`. Then no wall is passed, so the bounds hold,
and no child that halts is entered after its wall. A lasting child does not die, so the box does not. So it keeps to the table for `t` steps,
and by induction forever. The start then never halts.

*If the program never halts, a table passes.* Take the true one, with the true `l` and `r`. A lasting box has a
lasting child: otherwise no child has steps without end, and the box dies or halts. Let `l` be finite, and
look at the box after it last leaves to the left. Of the children that have the token infinitely often, or forever, take the
leftmost. It neither dies nor halts, so it is lasting. It leaves to the left finitely often, since each time
the token then enters a child further left, or leaves the box. After the last time it is a wall. The right is alike. A child
that halts has the token finitely often, else it would have halted the box. After the last time the token stays on
one side of it, and the child nearest to it on that side that has the token infinitely often is a wall in the same way.

So run the program, and at the same time try every table with every number of steps. One of the two ends. ∎

The number of steps before that has no bound here. A start of any length is covered, so no program with
two stacks is universal.

The test decides 1,200 random programs this way, with tables guessed from runs. A plain simulation agrees on each that halts, and runs 3,000 steps
of each that is certified. The control lets a child that halts go without a wall. It certifies programs that halt.
