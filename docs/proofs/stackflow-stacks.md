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

A start of any length is covered, so no program with two stacks is universal.

The test decides 1,200 random programs this way, with tables guessed from runs. A plain simulation agrees on each that halts, and runs 3,000 steps
of each that is certified. The control lets a child that halts go without a wall. It certifies programs that halt.

### How long a run can be

**Claim.** The longest halting run grows like Ackermann's function in the number of symbols. So no primitive recursive
function bounds it. For each number of symbols, one does in the lengths of the start and of the words pushed.

**A long run.** Write `s: u | v, L` for the rule of `s` that pushes `u` on the left stack and `v` on the right one, and then pops the left one. For
`i = 1, ..., n`, with `C0 = D`:

| Symbol | Popped from the left | Popped from the right |
| --- | --- | --- |
| `Z` | `Z \|  , R` | |
| `D` | `  \| D, L` | `  \| E, L` |
| `E` | | `D \|  , R` |
| `Ci` | `C(i-1) \| Ci, L` | `Ci \|  , R` |
| `h` | | `  \|  , L` |
| `stop` | | halt |

The left stack starts as `Z`, `Cn` and the right one as `m` times `h` above `stop`, popped first. Let `G_i(m)` be how often the token
has left a `Ci` to the left when it has left it to the right `m` times.

- `G_0(m) = 2m`: `D` is left to the left twice, then to the right, and is `D` again.
- `Ci` puts a new `C(i-1)` to its left each time that it is entered from the right. The token goes left through all of them, and
  then back to `Ci` and out. The newest is entered once, and each other one as often as the one to its right is left to the left, and once in the round that made it. So
  `G_i(1) = G_(i-1)(1)` and `G_i(m + 1) = G_(i-1)(1 + G_i(m))`.

With `H = G + 1` and `H_i(0) = 1` this is `H_i(m + 1) = H_(i-1)(H_i(m))`, the recursion of Ackermann's `A`. By induction
`H_i(m + 2) >= A(i, m) + 2`. The run halts, after more than `G_n(m)` steps. It has `n + 5` symbols, and no rule pushes more
than one on a stack. With 7 symbols and `m = 3` it takes 262,175 steps, for `G_2(3) = 65,534`. With one more it takes more than a tower of 65,000 2s.

**A bound.** Let there be `k` symbols and at most `w` pushed by a rule. A box's *kind* is its symbol and stack, `K = 2k` in all. What a box does depends on its kind alone.

1. *A box that dies* has only children that die. None in it has its own kind, as that one would take fewer steps. So it takes at most `d = (w + 1)^K` steps.
2. *A box inside one of its own kind* has left to the left less often, at each time that the outer one leaves to the left. Else it would have left as often in fewer steps.
3. *Children.* Let a box leave to the left for the `l`th time, and let `c_1, c_2, ...` be its children from the left. After each time that `c_i` is left to the
   left, the box is left too, or the token comes back to the right through one of the children before `c_i`. So `c_i` was left to the left at most `l` times and as often as those were left to the
   right. If `c_i` was entered and has not died, the token left it to the left last, so all its steps came before one of these times.

Let `T(j, s, l)` bound the steps of a box until it leaves to the left for the `l`th time, if that happens, where all but `j` kinds
have a *cap*, a number that boxes of that kind in it stay below, and the caps add up to `s`. By 2 a child has a cap of `l` on the box's
own kind. If it had a cap before, that was more. So with 1 and 3

```text
g(x) = d + max(T(j, s - 1, x), T(j - 1, s + l, x))      x_0 = l,  x_i = x_(i-1) + g(x_(i-1))      T(j, s, l) = 1 + x_w
```

where a term with `j - 1` or `s - 1` below 0 is left out. For each `j` this only repeats the function for `j - 1`, a number of times
that is primitive recursive in `s`, `l`, `w` and `d`. So it is primitive recursive for each `j`.

*A run that halts.* The box that halts is in boxes of different kinds, as one of its own kind in it would halt sooner. So there are at most `K` levels.
In each, take the child that halts or holds it. The others on its right were left to the left last. As in 3 each was left so at most once more than those between it and that
child, with that child, were left to the right. So `T(K, 0, ...)` bounds their steps, one after the other, and its mirror image those on the left. The start is one more level, where a pop from an empty stack counts as a halt. ∎

So to decide halting it is enough to run the program for that long. The certificates above are usually found much sooner. Whether there is a
primitive recursive way to decide it is not known here.

The test runs the program for `n <= 3` on a simulator, as the interpreter keeps to the page's rule, and compares the steps with the recursion. On random programs it checks 2 and 3 at each time that a box is left, and that the boxes
around a halt differ in kind. The control
for 3 leaves out the ways back.
