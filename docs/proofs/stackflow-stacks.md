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
`push a on 1; push a on 2; pop 1`, but they cannot compare two numbers.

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
differ. With all of the input on one stack nothing is claimed, and whether halting is decidable for two
stacks is open.

The test looks for such a four among 3,000 random programs. Its control is three stacks, where
the compiled machine that compares its counters is one.
