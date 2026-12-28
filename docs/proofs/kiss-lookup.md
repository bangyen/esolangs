# Kiss: stored lookup

`lookup(table)` emits `N G Z I E`, where:

- `E` holds the T entries in row order, `S` for 1 and `K` for 0.
- `N` is the Church numeral n, from `1 = I` by successors `S B m` and powers
  `b a` = a^b.
- `G b k = b (λu. b (λv. k (S u v)))` turns the builder of m levels into the
  builder of m + 1.
- `Z = λk x. k (x K)` is the builder of no levels.
- `I = SKK`.

A Kiss read needs the whole expression to be `S` with exactly two
arguments, so the entries cannot trail a read the way Hot's do. A builder
takes a continuation and then its entries, in continuation-passing style:
`G b k` lets `b` take the low half of the entries into `u`, then the high
half into `v`, and hands `k` exactly `S u v`, so the read keeps one half's
term, and that term reads the next input the same way. The first-read input's
level is outermost. After n reads the chosen entry `x` has become `x K`:
`K K` prints 0 and `S K` prints 1, then the remaining `K` halts.

The size is T + |N| + 99 on every table using all inputs. |N| is at most
11n - 8, and less where a power is shorter (n = 8 to 12: 41, 41, 52, 63, 74):

| Part | Chars |
| --- | --- |
| numeral | \|N\| |
| `(G)` | 68 |
| `(Z)` | 26 |
| `(SKK)` | 5 |
| entries | T |

An ignored input stores nothing, but at n = 6 and 7 its level can cost more
than the entries it saves. Its level is `Gi b k = b (λu. k (S u u))`,
which reads the bit and keeps both branches equal. Each run of
essential inputs has a numeral and G of its own.
