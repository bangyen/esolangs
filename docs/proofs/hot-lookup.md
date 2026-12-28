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

## Three rows an atom, readers turning

`_rotated(table)` emits `D N STEP y ROT R_0 R_1 R_2 E`. `E` holds ⌈T/3⌉ atoms,
three rows each, in the lookup's order. The list is padded with 0s to a multiple
of three. Every level, the last input's too, is one `STEP`, and `N` is the
numeral n. The first dropper is `ROT u a b c = u b c (K a)`, not `K`. So a level
that reads a 0 drops 2^k rows: it turns the three reader slots 2^k times, and
each reader that leaves the first slot gets wrapped in `K`. After R rows the
first slot holds `K^(R//3) R_(R%3)`. Its `K`s drop R//3 atoms, and `R_(R%3)`
reads bit R%3 of the next atom. `y = K(A0 .. S(KK)K)` ignores its dropper. `A0`
reads the end marker, and `A0A0` reads each ignored input after the last kept
one. Then `S(KK)K` keeps the first slot.

Every row therefore reads exactly one bit past its input, the end marker. An
atom runs only after that read, and from then on the stream is 0s. That makes
`A`, which runs `x 0`, the eighth atom. A reader hands the atom a fixed list of
arguments, then prints the bit and `C`'s 0, which halts. The outputs for each
atom:

| Reader | `C` | `D` | `K` | `S` | `F` | `A` | `B` | `0` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `R_0`, row 3q | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 0 |
| `R_1`, row 3q + 1 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| `R_2`, row 3q + 2 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 |

The eight atoms give all eight codes of three bits, so no flag and no group is
needed. Every atom is one character, and the list is exactly ⌈T/3⌉ on every
table: there is no mean over blocks, and the old bound of at most 12T/8 drops to
T/3 + 1. The size is ⌈T/3⌉ + |N| + 218, where |N| is the numeral n:

| Part | Chars |
| --- | --- |
| leading `D` | 1 |
| numeral | \|N\| |
| `(STEP)` and the level's parentheses | 48 |
| `y` | 13 |
| `(ROT)` | 49 |
| `(R_0)(R_1)(R_2)` | 107 |
| atoms | ⌈T/3⌉ |

Each trailing ignored input adds 4 characters to `y`. A table with ignored
inputs is built as in the lookup. Measured at n = 4..16, the whole is at most
T/3 + 11n + 203. The route wins from n = 10, where it is shorter than the pairs.
Rewrites are about 23 a table row: 5,915, 23,332, 92,989 and 371,541 on a random
table at n = 8, 10, 12 and 14, so linear in T.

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
