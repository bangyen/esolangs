# Hot: stored lookup

`lookup(table)` emits `D N STEP (K c) K E`, where:

- `E` holds T/2 entries, one combinator for two rows, by the other inputs'
  bits reversed, high first:
  `C`, `B`, `0` and `D` for 00, 01, 10 and 11 (last input 0, then 1).
- `N` is the Church numeral n − 1, from `1 = 0K` by successors `S B m` and
  powers `b a` = a^b.
- `STEP y d = AA0 u (d u)`, with `u = y (W d)` and `W d f = d (d f)`.
- `c = AA0 P Q`, with `P = S(SS(CB))0` and `Q = S(S(KB))(CC)`.

The leading `D` prints the frame bit. `N STEP (K c)` nests n − 1 levels over
`K c`, which ignores its dropper, and the outermost takes the dropper `K`.
Level k, reading input k, has `D_k = W^k K`, which drops 2^k arguments. It
reads one framed input with `AA0`: on 1 it goes on with the levels below, on 0
it first drops 2^k entries. So input k weighs 2^k, and after n − 1 reads the
entries dropped are the sum over the inputs at 0. The next one is `c`'s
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

The size is T/2 + |N| + 82 from n = 3, with |N| at most 11n − 20: a successor
takes 11 characters, and a power is taken where shorter (n = 9 to 14: 39, 39,
50, 61, 72, 83).

| Part | Chars |
| --- | --- |
| leading `D` | 1 |
| numeral | \|N\| |
| `(STEP)` | 46 |
| `(Kc)` | 34 |
| `K` | 1 |
| entries | T/2 |

Rewrites are at most 4T + 133, on ten rows of a random table at each n = 3..11.

An ignored input stores nothing. Its level is `IGN y d = A0A0 (y d)`, which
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
plus |M|. Two adjacent ones take 164 characters at n = 12.
