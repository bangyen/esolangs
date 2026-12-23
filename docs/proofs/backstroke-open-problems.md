# Backstroke's open problems

The wiki page lists two. This settles the first, and one more length of the second.

## A finite set of instructions is enough

The page's compiler makes new instructions for each program. A set that does for all of them has to exist,
but "no such set has been identified yet". Here is one, of 31 instructions: the
different ones in one fixed *block* of 61 ([`universal.py`](../../src/esolangs/languages/backstroke/tests/universal.py)),
`[(0)]` and `T = [(0) 1 3 2]`.

**Claim.** For each two-counter machine and start there is a program of only these 31 that
halts iff the machine does, with its counters on the tape. A halted run goes on over the cells to the
right of the block, and each `T` there swaps two more. Undoing these swaps gives the tape.

The program is a tape of `[(0)]` and `T` with the block in it. So only the tape depends on the machine. The
block moves along it, and a cell that is `T` can swap two others, as in the [Turing-completeness
proof](turing-completeness.md).

**The tape.** It has groups of eight cells. Four are the flags of a *token*, and token `t` is in
group `t`. A fifth is for marks: one at the token that is next, and one for each of 11
counters, where counter `c` with value `n` is at group `c - 11(n + 41)`. So all marks that
token `t` can meet by steps of 11 groups are its own and that of counter `t mod 11`, and no
instruction has to say which counter it is for. The other three cells are always the same. They say where a counter
is 0, where the run ends, and where it started.

**Tokens.** The block has a switch `J` and a direction. A token can do these, in this order:

- `TEST` changes `J` if the counter is 0.
- `ACT` adds 1 to the counter if `J` is on, or takes 1 off if it has `DOWN` too.
- `TURN` changes the direction. Then the next token that way is up.

**A round of the block.** It starts at the counter's mark, with the token's flags in the block.

1. If the cell says that the run is over, the jump at the end of this round goes out instead.
2. Do `TEST` and `ACT`. For the latter the flags choose whether an instruction
   runs that takes the mark 11 groups up or down.
3. Go up by 11 groups until there is a mark. Put the flags back, take the mark to the next token and get its flags.
4. Go down by 11 groups until there is a mark, and jump to 1.

Nothing here branches but the two searches and the last jump. Each place that a jump comes to can
also be reached from the left, and a cell tells which it was: for a search the mark, and for the round the cell
where the run started. No later round may start there. What lies between two cells that decide something
is always the same permutation, so it is one instruction.

**Machines as tokens.** The tokens run forward, turn, run back, and turn again. One counter, `back`, is 1
on the way back. Another, `wait`, gets 1 for each condition of a step that does not hold, and for
`back`. If it is 0 the step runs. Then the same conditions take all of it off again, so a
step may not change what its conditions are on. Nothing runs on the way back.

First make the machine one that can be undone. Where `k` ways meet in a state, the `i`th puts `i` on a spare counter.
One loop takes 1 off the history and adds `k` to the spare until the history is 0, and a second moves the spare to the history.
The conditions `spare = i`, `spare >= k`, `history = 0` and `history > 0` tell the ways into each state of this apart.
Then each pass forward does one step of it:

1. By the state and counters before the step, put the step's number on a counter `next`.
2. By `next`, change the counters and the state.
3. By the state and counters after the step, take the number off again.

The state is never again what it was at the start, so a counter that only the first step raises has its
0 as the cell where the run started. ∎

The tests run 200 random machines' tokens against a simulator, and 30 random programs of tokens on the block
against another. The block also runs one whole machine, with no states. A C stepper, not kept here, ran 30 more
of one or two states, in 4 to 139 million steps each, and 1,500 random programs of tokens, all with the right
counters. In a copy of the block where `DOWN` adds 1 too, 1,001 of the 1,500 went wrong.

The widest of the 31 has 153 entries. Nothing shows that 31 is the least.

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

**6 to 8.** The same search for 6 has about 3.5 × 10^15 choices, by the estimate of Knuth (1975), which gives 1.5 × 10^9 for 5. That is some 400
CPU-days, so it was not run. Two shortcuts fail on small `N`: no branch point's state repeats, even with the
instructions not yet run relabelled (1,964 of 1,964 distinct at 4), and a longest run
takes most of its steps after its last choice (up to 11 of 15 at 4), so a bound on the
rest prunes nothing. The numbers here come from simulated annealing, which also finds 33 for `N = 5`, and each is run
by a test. Nothing shows that they are the longest. They do show that the page's family, with `2^N - 1` steps, is
not the best for 6 to 8 either. For 5 the page has a better one itself.

```text
[(0)] [(1) 0] [1 (2) 0] [3 (2) 0 1] [5 2 (3) 1 0 4] [4 (2) 1 0 3]
[(0)] [(1) 0] [(0)] [(2) 1 0] [5 0 (4) 3 1 2] [4 0 2 (3) 1] [(3) 2 0 1]
[(0)] [(1) 0 2 6 4 3 5] [(1) 3 4 0 2] [(1) 0] [1 (2) 0] [(1) 2 3 0] [(1) 0] [1 (2) 3 0]
```
