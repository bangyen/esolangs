# Hot: stored lookup

`lookup(table)` emits `D N STEP 0 K c E`, where:

- `E` holds the T entries, high index first, `D` for 1 and `C` for 0.
- `N` is the Church numeral n, spelled `(S B)^n 0`.
- `STEP k d s = k (W d) (AA0 s (d s))`, with `W d f = d (d f)`.
- `c = λx. x C`.

The leading `D` prints the frame bit. `N STEP 0` applies STEP n times to
the pair (dropper, selector), which starts at `(K, c)`. Level k's
dropper `D_k = W^k K` drops 2^k arguments. Each level reads one framed
input with `AA0`. On 1 it keeps the selector below. On 0 it first drops
the 2^k-entry high half. After n reads the chosen entry is `c`'s argument.
`D C` prints 1 and `C C` prints 0, and the next `C` halts before the
remaining entries run.

The size is T + 11n + 89 on every table using all inputs:

| Part | Chars |
| --- | --- |
| leading `D` | 1 |
| numeral | 11n − 1 |
| `(STEP)` | 76 |
| `0K` | 2 |
| `(c)` | 11 |
| entries | T |

Rewrites are 8T + 24n on every row, walked at n = 1..8.

An ignored input stores nothing, but at n = 5 and 6 its level can cost more
than the entries it saves. Its level is `IGN k d s = k d (A0A0 s)`,
which reads the bit and keeps the dropper. The chain becomes `λt.` over
numerals of t for runs of essential inputs, applied to STEP.
