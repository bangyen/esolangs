# Hot: stored lookup

`lookup(table)` emits `D N STEP 0 K c E`, where:

- `E` holds T/2 entries, high index first, one combinator for two rows:
  `C`, `B`, `0` and `D` for 00, 01, 10 and 11 (last input 0, then 1).
- `N` is the Church numeral n − 1, the shortest of a successor `S B m`, a
  product `S (K a) b` and a square `2 a`, from `1 = 0K`.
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

The size is T/2 + |N| + 110 from n = 2, with |N| at most 32 log₂ n + 2:
a numeral doubles in 21 characters and adds 1 in 11.

| Part | Chars |
| --- | --- |
| leading `D` | 1 |
| numeral | \|N\| |
| `(STEP)` | 76 |
| `0K` | 2 |
| `(c)` | 31 |
| entries | T/2 |

Rewrites are at most 4T + 24n + 2, walked at n = 3..9.

An ignored input stores nothing, but its level can cost more than the
entries it saves, so the list over every input races this one. Its level is
`IGN k d s = k d (A0A0 s)`, which reads the bit and keeps the dropper. The
chain becomes `λt.` over numerals of t for runs of essential inputs, applied
to STEP. `c` reads the ignored inputs past the last essential one.

## Counts by class

Inputs the table cannot tell apart share a weight, and `_counted` stores one
entry a weighted count, highest first, as `C` or `D`. A read of weight w is
`S(AA0) d s = AA0 s (d s)` with `d = S(KK)(..K)` dropping w arguments: 1
keeps `s`, 0 first drops w entries. The entry left when every input is read
is the one at the sum of the set weights, and `P` prints it. An ignored input
is `A0A0`.

Parity takes at most 10n + 12 characters and 14n + 9 rewrites, every row run
at n = 4..10.

## States

A table few states answer walks them. State j of k is the selector of its
j-th argument, and `T_j = AA0 h l` reads an input and leaves the state a 1 or a
0 goes to. `STEP x = x T_1 .. T_k`, so `M STEP s A_1 .. A_k` reduces the
innermost step first, reads the m inputs in order and prints the answer of the
state left, for the numeral `M` of m. Its size is a constant for the machine
plus |M|. Two adjacent ones take 141 characters at n = 12.
