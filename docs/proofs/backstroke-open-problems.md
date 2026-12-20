# Backstroke's open problems

The wiki page lists two. This settles the first, and one more length of the second.

## A finite set of instructions is enough

The page's compiler makes new instructions for each program. A set that does for all of them has to exist,
but "no such set has been identified yet". Here is one, of 870 instructions: the
different ones in one fixed *block* ([`universal.py`](../../src/esolangs/languages/backstroke/tests/universal.py)),
`[(0)]` and `T = [(0) 1 3 2]`.

**Claim.** For each two-counter machine and start there is a program of only these 870 that
halts iff the machine does, with its counters on the tape. A halted run goes on over the cells to the
right of the block, and each `T` there swaps two more. Undoing these swaps gives the tape.

The program is a tape of `[(0)]` and `T` and then the block. So only the tape depends on the machine. The
block moves along it and works as in the [Turing-completeness
proof](turing-completeness.md), with 22 tracks instead of 4. They hold a list of tokens and six counters.

**Tokens.** A group of the tape has one token: increment a counter, decrement it, halt, or
a bracket on a counter. A bracket can be undone, since its counter tells how it was
reached:

| Bracket | Runs its body | Needs |
| --- | --- | --- |
| `( )` | until the counter is 0 | 0 before it |
| `{ }` | if the counter is not 0 | not 0 after it |
| `[ ]` | if the counter is 0 | 0 after it |

**A round of the block.** It goes to the token, from group 0, by a mark on a track for the place in the program.

1. For the counter that the token names it swaps that counter's mark with one on a
   fixed track. This is the same for all tokens, so each later part is there once.
2. A bracket's test swaps two cells in the block if the counter is 0. A flag that `( )` and `[ ]` have
   swaps them once more. So they say whether to jump.
3. It adds or takes off 1, if the token says so, and puts the counter's mark back.
4. Without a jump the place goes up by 1. With one it moves from bracket to bracket, with a
   counter for the depth, until that is 0. The place is then that of the other bracket, where the two cells
   still say that there was a jump. So the two ways meet, and the next step undoes the cells by the same
   test as in 2.

**Machines as tokens.** The counters are the machine's two, its state, the number of an *edge*
from a state to the next, a history and one for loops. One loop on the state runs
until the halt, which is state 0:

1. By the state, and by whether its counter is 0, put the edge's number on the edge counter.
2. By the edge, change the machine's counter, and the state from the old to the new one.
3. Edges are numbered by the state they go to. So, by the state, take off the number of the first
   edge there. What is left is which of at most `k` ways was taken.
4. Multiply the history by `k` and add that number.

Each choice is made by a counter that the choice does not change, so all of it can be undone. ∎

The tests run 600 random machines' tokens against a simulator, and random tokens on the block against another. A
C stepper, not kept here, ran the two together: 12 random machines of one or two states took 0.8 to 7.1
million steps each, all with the right counters.

The set is not small, and neither are its members: the widest has 1,757 entries.

## Dryland Backstroke

Here the program has no blanks around it, and a run that leaves it is an error. The page asks for
the longest run of `N` instructions that ends without one.

| `N` | Page | Here |
| --- | --- | --- |
| 1 to 4 | 1, 3, 7, 15 | the same |
| 5 | 33 to 600 | **33** |
| 6 | 63 to 4,320 | at least 104 |
| 7 | 127 to 35,280 | at least 185 |
| 8 | 255 to 322,560 | at least 508 |

**`N = 5`.** [`dryland.c`](../../scripts/backstroke/dryland.c) tries every program, and takes
14 seconds. What an instruction does is chosen when it first runs. Only the places that it
changes matter there: `N!` choices at most, where the page counts 504 for each of the
five. A run that goes on is the same for all programs that share its choices, so this
takes 1,478,707,200 of them instead of 3 × 10^13 programs. A written entry that changes nothing can only
add errors, so leaving it out loses no run. For 1 to 4 it gives the page's numbers.

**6 to 8.** These come from simulated annealing, which also finds 33 for `N = 5`, and each is run
by a test. Nothing shows that they are the longest. They do show that the page's family, with `2^N - 1` steps, is
not the best for 6 to 8 either. For 5 the page has a better one itself.

```text
[(0)] [(1) 0] [1 (2) 0] [3 (2) 0 1] [5 2 (3) 1 0 4] [4 (2) 1 0 3]
[(0)] [(1) 0] [(0)] [(2) 1 0] [5 0 (4) 3 1 2] [4 0 2 (3) 1] [(3) 2 0 1]
[(0)] [(1) 0 2 6 4 3 5] [(1) 3 4 0 2] [(1) 0] [1 (2) 0] [(1) 2 3 0] [(1) 0] [1 (2) 3 0]
```
