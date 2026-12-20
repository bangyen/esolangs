# Globe runs Turing machines with a logarithmic slowdown

The [wiki page](https://esolangs.org/wiki/Globe) believes that Globe can run Turing
machines "slower by a factor of O(log n)", and says this "has not yet been proven"
(read 2026-12-19). It can. The proof follows the page's sketch, with a tape in place
of a stack or queue.

**Theorem.** For every one-tape Turing machine with `s` tape symbols there is a set
of Globe rules such that, from any tape, if the machine halts after `t` steps then
Globe halts after at most `(t + 1)(5b + s + 6)` steps with the same tape and head.
Here `b` is the bit length of `n`, the final number of cells with one end cell on
each side. Globe's string never exceeds `2n` symbols. If the machine never halts,
neither does Globe.

A step is Globe's own: it rewrites the whole string at once. An interpreter that
visits each symbol also pays the string's length.

The compiler is `compile_turing` in
[`test_globe_turing.py`](../../src/esolangs/languages/globe/tests/test_globe_turing.py).

**The string** is a left end, the tape's cells, a right end and a counter. Each cell
has its symbol and two flags, *head* and *marked*. Between the machine's steps only
the cell under the head has a flag, its head flag. With `n` cells, ends included,
the counter is `2^k` symbols, where `2^k <= n < 2^(k+1)`. So `b = k + 1`.

**Halving.** Let exactly the marked cells be odd. A marked cell then sees the parity
of the number of marked cells before it. Unmarking those that see an odd number keeps
the 1st, 3rd, 5th and so on: `m` becomes `ceil(m / 2)`, and the first one stays.
Unmarking the others leaves `floor(m / 2)`.

**The clock.** After each halving of the cells, one step halves the counter the same
way. Its total before that step is `2^k, 2^(k-1), ..., 1`, which is odd only at the
last, and the next state depends on that parity. So a loop runs exactly `b` times.
Counter symbols that were dropped keep a name of their own, and are restored after.

**One step of the machine**, in state `q`:

1. *Read.* One Globe state for each thing a cell can hold, except the last, makes the
   head's cell odd iff it holds that. The total's parity answers. At most `s + 1` steps.
2. *Write.* The head's cell is odd, gets its new symbol and loses the head. Cells
   before it see an even number and cells after it an odd one, so the same step marks
   just the cells on the side the head moves to. One step.
3. *Find the head's new cell.* To the right it is the first marked cell. There are
   between 1 and `n - 1 < 2^b` marked, so `b` halvings leave only that one: `2b`
   steps. To the left it is the last marked cell. It sees an even number iff the
   total is odd, so a step before each halving reads the total, and the halving keeps
   the parity that the last cell sees. The count still at most halves, rounded up:
   `3b` steps.
4. *Settle.* The marked cell becomes the head's and the counter is restored. One step.

**Growing.** If the read finds an end, the head has left the tape.

- One step puts a blank cell with the head inside that end, and marks every cell.
- Now there are `n <= 2^b` cells. Halving `b` times, rounded down, leaves
  `floor(n / 2^b)`: 1 if `n = 2^b`, else 0. That takes `2b` steps.
- One step reads which and clears the marks. One more restores the counter, doubling
  it if `n = 2^b`, which is when it has to be.
- The machine's step then goes on from 2, as the symbol read is known to be blank.

This adds `2b + 3` steps, for `5b + s + 6` in all. A pair of state and symbol with no
rule halts from 2, within the same bound, which is the `+ 1`.

The initial string is as long as the initial tape, to a constant factor, and the
number of rules does not depend on the tape.

**Corollary.** A machine started on `l` cells has `n <= l + t + 3`, so the slowdown
is `O(log(l + t))`.

**What is run.** The test compares tape, head, step bound and string length on random
machines and on one whose tape keeps growing. A wider run (2026-12-19) agreed on
815 random machines and on 58 growing ones. With the counter's doubling removed, 56 of
the 58 fail; the other two have the shortest tapes, which the first counter still
covers. Crossing a row of `l` cells and back took these Globe steps for each step of
the machine:

| `l` | 8 | 32 | 128 | 512 | 2,048 |
| --- | --- | --- | --- | --- | --- |
| steps | 15.7 | 19.6 | 24.2 | 29.1 | 34.0 |
