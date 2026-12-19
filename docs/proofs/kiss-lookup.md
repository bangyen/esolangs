# Kiss: stored lookup

`lookup(table)` emits `N STEP 0 B c E`, where:

- `E` holds the T entries in row order, `S` for 1 and `K` for 0.
- `N` is the Church numeral n, spelled `(S B)^n (K I)`.
- `STEP k p s = k (DBL p) (p (λu. p (λv. S u v) s) s)`.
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

The size is T + 11n + 175 on every table using all inputs:

| Part | Chars |
| --- | --- |
| numeral | 11n + 6 |
| `(STEP)` | 141 |
| `(K(SKK))` | 8 |
| `(S(KS)K)(S(SKK)(KK))` | 20 |
| entries | T |

An ignored input stores nothing, but at n = 6 and 7 its level can cost more
than the entries it saves. Its level is `IGN k p s = k p (p (λu. S u u) s)`,
which reads the bit and keeps both branches equal. The chain becomes `λt.`
over numerals of t for runs of essential inputs, applied to STEP.
