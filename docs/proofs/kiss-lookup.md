# Kiss: stored lookup

`lookup(table)` emits `N STEP 0 B c E`, where:

- `E` holds the T entries in row order, `S` for 1 and `K` for 0.
- `N` is the Church numeral n, from `1 = I` by successors `S B m` and powers
  `b a` = a^b.
- `STEP k p s = k (DBL p) (p (S p (K s)) (p S s))`, which is
  `k (DBL p) (p (λu. p (S u) s) s)`.
- `B = S(KS)K` is the absorber `P_1`.
- `c = λx. x K`.

A Kiss read needs the whole expression to be `S` with exactly two
arguments, so the entries cannot trail a read the way Hot's do. The
absorber `P_m k f x_1..x_m = k (f x_1..x_m)` packs m arguments into a
closure, and `DBL P_m = P_2m`. Each level's selector absorbs the low half
into `u` and the high half into `v`, which leaves exactly `S u v`: the read
keeps one closure, and its selector repeats one level down. After n reads
the chosen entry meets `c`. `K K` prints 0 and `S K` prints 1, then the
remaining `K` halts.

The size is T + |N| + 152 on every table using all inputs. |N| is at most
11n - 8, and less where a power is shorter (n = 8 to 12: 41, 41, 52, 63, 74):

| Part | Chars |
| --- | --- |
| numeral | \|N\| |
| `(STEP)` | 124 |
| `(K(SKK))` | 8 |
| `(S(KS)K)(S(SKK)(KK))` | 20 |
| entries | T |

An ignored input stores nothing, but at n = 6 and 7 its level can cost more
than the entries it saves. Its level is `IGN k p s = k p (p (λu. S u u) s)`,
which reads the bit and keeps both branches equal. Each run of
essential inputs has a numeral and STEP of its own.
