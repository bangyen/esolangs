# IEBEL is a finite-state machine

The [wiki page](https://esolangs.org/wiki/IEBEL) lists IEBEL's class as unknown
(read 2026-12-19). It is not Turing complete, and its halting problem is
decidable.

"Every register has the values of 0-255", and an instruction names its registers
by literals. A program of `N` instructions names at most `R <= 2N` of them and
never changes itself. Registers it does not name stay 0, so its state is the
current instruction and the named registers: at most `N * 256^R` states, and
halted.

Each step depends on the state alone, except that control `-3` also takes one
byte of input. So a program is a finite-state machine from input bytes to output
bytes. This needs no bound on how many registers there are.

**Halting.** Run the program on a given input and record each state with the number
of bytes read. That number never falls and is at most the input's length, and a
read past the end fails. So within `(length + 1) * N * 256^R` steps the run halts,
fails, or repeats a record and never halts. ∎

Whether some input makes it halt is decidable too: ask whether a halting state
can be reached in the finite graph of states, with 256 ways out of each read.
