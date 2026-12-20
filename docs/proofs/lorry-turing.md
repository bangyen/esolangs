# Lorry runs Turing machines with a polynomial slowdown

A lorry that takes a fixed load each time needs exponentially much fuel to bring one unit to depot `n`. One loop can do better:
it takes fuel from each depot that it passes, so what it carries grows with the way it goes.

**Theorem.** For each Turing machine there is a Lorry program that halts iff the machine does, with the same tape, and takes
`O(t^3 log t)` steps if the machine halts after `t`. An input is written by `n` more states.

The compiler is `compile_machine` in [`test_lorry_class.py`](../../src/esolangs/languages/lorry/tests/test_lorry_class.py). The machine has two
symbols and never goes left of its first cell.

## Blocks

Four depots near home count things. After them each cell of the tape has a *block* of `B` depots: a *store*, its *fuel*, the bit, a
mark, two flags, and two flags for each state. Between commands the lorry is at a block's fuel with an empty tank.

A loop ends only with an empty tank, so a test has to leave the lorry where there is fuel. For a flag `k` places on: take `2k` units, go there, take
the flag, and come back. Now the tank holds the flag, and `[` skips if it is 0. For "is there as much as `m`": take `m` and
put `m - 1` back. If there was less, all of it is back and the tank is empty. If not, the tank holds 1.

So each test and each change of a flag costs a fixed amount of the block's own fuel, and a fixed program can run in a block. To go one block to
the right it brings `u` units along. That is enough to find out if the block has fuel, and to go home if not.

**Home.** `[` take `B + 1`, go `B` to the left `]`, started with `B` in the tank. Each round costs what it takes. In front of the first block is a depot that is always
empty. There the `B` units bring the lorry to depot 0, and the tank is empty.

## A round of fuel

**A sweep** is one loop from home: `[` take `a` from the store, put `b` to the fuel, go on to the next block `]`. A round costs `K = b + B + 1`, and
`a = 3K`. A store holds a multiple of `a`. So if `L` stores have something, the sweep reaches `3L + 1` blocks and gives each `b`. It starts with `b + 1` in
the tank, so in the last block it ends just when `b` is put down. That is fuel to go home with, which costs each block `B + 1`.

**A stage.** Go out as far as there is fuel. In each block move fuel to the store, `a` for `a + 3`, while there is enough. Then sweep until the
first store is empty. If each of `L` stores has `n a`, then `3L` blocks get `n (b - B - 1)`. As `b >= 7B + 10`, that is at least
`n (a + 3) / 4`. So the next stage has `n / 4 - 2` times `a` in each of `3L` stores or more.

**Round `p`** puts `8^p a` in the first store and runs `p` stages. After it the first `3^p` blocks have `(2^p - 3)(b - B - 1)` units or
more.

## The machine

Before each step the block's fuel is tested. If it may not do for the step and what follows, the lorry puts a mark, goes home, runs the next round, and
goes out to the mark. If it gets to a block with too little fuel on the way, it goes home and runs one more.

*No run gets stuck.* The lorry only leaves a block to the right if its fuel is above a bound, and what it leaves pays for the way home and for
coming back from the right. This holds for each block to the left of the lorry, as it went through all of them since it was last at home.

*Time.* Take the first `p` with `3^p > t` and `2^p` above a constant times `t`. After round `p` all blocks that the machine uses have
fuel for `t` steps and the ways out. So there are `O(log t)` rounds. Each round of any loop burns a unit of fuel, so a run takes at
most a constant times as many steps as it took units at depot 0. In round `p` that is `O(p 8^p)`: the counts near home take `O(8^p)`, and each
sweep and each way out takes a constant. As `8^p = O(t^3)`, the sum is `O(t^3 log t)`. ∎

## Checks

The test runs 24 random machines, of 5 to 11 steps, and one that needs two rounds, and compares all depots but the fuel. Ten random machines that do not halt ran against a simulator
in a script not kept here, for 122 to 830 steps and four rounds each. The tape, the head and the state were right before each step.
