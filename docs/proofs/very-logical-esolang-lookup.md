# Very logical esolang: stored lookup

`lookup(table)` emits, in CC syntax, `CHAIN STEP I E (?C)C10?C`, where:

- `E` holds an entry every two rows of the inputs that count, in row order,
  one char each.
- `CHAIN f = f (.. (f q_1))`, n - 1 of `f`, with `q_1 = I`.
- `STEP q k = q (λu. q (λv. k (? v u)))`.

The basis (C, G, I, L, O) has no K, so every term is λI: each bound
variable is used. Only `?` discards, and it discards the unread half. The
selector `q_m k x_1..x_m = k (s_m x_1..x_m)` hands its continuation `k`
the selection from its m entries, unevaluated. `STEP q_m` is `q_2m`: it
selects `u` from the first half, `v` from the second, and continues with
`? v u`, which reads a bit and keeps one of them. The last continuation is
`I`, so the selection runs and heads the reads.

`CHAIN` is `CI q_1` for one `f`, and `O m f = f (m f)` adds one.

The entry chosen heads `(?C) C 1 0 ? C`. It reads the last input as b, then
prints, and one read past the end drops the bit not printed:

- `I`: `?CC 1 0 ?C` is `C 1 0 ?C` for either b, then `1 ? 0 C`: 1.
- `O`: `C (?CC) 1 0 ?C = ?CC 0 1 ?C`, then `0 ? 1 C`: 0.
- `L`: `?C (CC) 1 0 ?C`. On 1 as `I`; on 0 `C C 1 0 ?C = C 0 1 ?C`: b.
- `?`: on 0 `C 1 0 ?C`, as `I`; on 1 `?C 1 0 ?C`, whose read is past the
  end, so `I 0 ?C`: not b.

The size is T/2 + 3n + 79 on every table using all inputs, against the
tree's 2T + 9 with the same entries for leaves. The lookup wins from n = 6.

`? I I` reads a bit and continues as `I`, so ignored inputs fold as
follows:

- An ignored input before the first that counts is a `?II` prefix.
- A later one is a level `IGN q k = q (λu. k (? I I u))`: `IGN q_1` while
  no level that counts is inside it, else `B IGN CHAIN` for the chain so
  far.
- If the last input is ignored, `E` holds `I`/`C` for every row, the chain
  has a level for every input that counts, and `(?CC)10?C` follows, `?CC`
  behind a `?II` for each further ignored last input. `I` heads
  `C 1 0 ?C` after the reads and prints 1; `C` leaves `C 0 1 ?C`, 0.
