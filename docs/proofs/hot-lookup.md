# Hot: stored lookup

`lookup(table)` emits `D N STEP 0 K c E`, where:

- `E` holds T/2 entries, high index first, one combinator for two rows:
  `C`, `B`, `0` and `D` for 00, 01, 10 and 11 (last input 0, then 1).
- `N` is the Church numeral n − 1, successors `S B m` from `1 = 0K`.
- `STEP k d s = k (W d) (AA0 s (d s))`, with `W d f = d (d f)`.
- `c = AA0 P Q`, with `P = S(SS(CB))0` and `Q = S(S(KB))(CC)`.

The leading `D` prints the frame bit. `N STEP 0` applies STEP n − 1 times to
the pair (dropper, selector), which starts at `(K, c)`. Level k's
dropper `D_k = W^k K` drops 2^k arguments. Each level reads one framed
input with `AA0`. On 1 it keeps the selector below. On 0 it first drops
the 2^k-entry high half. After n − 1 reads the chosen entry is `c`'s
argument, and `c` reads the last input to apply `P` on 1 or `Q` on 0.

Each reader then prints the pair's answer and a 0, which halts. Reducing
the eight cases with opaque symbols after the entry never brings one to the
head, so the remaining entries cannot matter:

| Entry | `P e` outputs | `Q e` outputs |
| --- | --- | --- |
| `C` | 0, 0 | 0, 0 |
| `B` | 1, 0 | 0, 0 |
| `0` | 0, 0 | 1, 0 |
| `D` | 1, 0 | 1, 0 |

The size is T/2 + |N| + 110 from n = 3, with |N| = 11n − 20: a successor
takes 11 characters.

| Part | Chars |
| --- | --- |
| leading `D` | 1 |
| numeral | \|N\| |
| `(STEP)` | 76 |
| `0K` | 2 |
| `(c)` | 31 |
| entries | T/2 |

Rewrites are at most 4T + 24n − 20, walked on a random table at n = 3..9.

An ignored input stores nothing. Its level is `IGN k d s = k d (A0A0 s)`, which
reads the bit and keeps the dropper, and each run of essential inputs has a
numeral and STEP of its own. `c` reads the ignored inputs past the last essential
one.

## Sums

Where few values of a weighted sum decide the table, `_counted` stores one entry
a value, highest first, as `C` or `D`. A read of weight w is
`S(AA0) d s = AA0 s (d s)` with `d = S(KK)(..K)` dropping w arguments: 1
keeps `s`, 0 first drops w entries. The entry left when every input is read
is the one at the sum of the set weights, and `P` prints it. A negative weight
drops on a 1, and an ignored input is `A0A0`.

Parity takes at most 10n + 12 characters and 7n + 7 rewrites, every row run
at n = 4..10.

## States

A table few states answer walks them. State j of k is the selector of its
j-th argument, and `T_j = AA0 h l` reads an input and leaves the state a 1 or a
0 goes to. `STEP x = x T_1 .. T_k`, so `M STEP s A_1 .. A_k` reduces the
innermost step first, reads the m inputs in order and prints the answer of the
state left, for the numeral `M` of m. Its size is a constant for the machine
plus |M|. Two adjacent ones take 215 characters at n = 12.
