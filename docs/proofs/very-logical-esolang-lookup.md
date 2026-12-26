# Very logical esolang: stored lookup

`lookup(table)` emits, in CC syntax, `CHAIN STEP B I E (?C)C10?C`, where:

- `E` holds an entry every two rows of the inputs that count, in row order,
  one char each.
- `CHAIN f = f (.. (f FINAL))`, n - 1 of `f`.
- `STEP k p s = k (DBL p) (p (λu. p (λv. ? v u) s) s)`.
- `DBL p k = p (p k)`.
- `FINAL p s = p I s`.

The basis (C, G, I, L, O) has no K, so every term is λI: each bound
variable is used. Only `?` discards, and it discards the unread half. The
absorber `P_m k f x_1..x_m = k (f x_1..x_m)` starts as `P_1 = B`. Each
level packs each half of its entries into a closure and reads with
`? v u`. `FINAL` spends the last absorber, `P_m I s`, instead of dropping
it.

`CHAIN` is `CI FINAL` for one `f`, and `O m f = f (m f)` adds one.

The entry chosen heads `(?C) C 1 0 ? C`. It reads the last input as b, then
prints, and one read past the end drops the bit not printed:

- `I`: `?CC 1 0 ?C` is `C 1 0 ?C` for either b, then `1 ? 0 C`: 1.
- `O`: `C (?CC) 1 0 ?C = ?CC 0 1 ?C`, then `0 ? 1 C`: 0.
- `L`: `?C (CC) 1 0 ?C`. On 1 as `I`; on 0 `C C 1 0 ?C = C 0 1 ?C`: b.
- `?`: on 0 `C 1 0 ?C`, as `I`; on 1 `?C 1 0 ?C`, whose read is past the
  end, so `I 0 ?C`: not b.

The size is T/2 + 3n + 265 on every table using all inputs, against the
tree's 2T + 9 with the same entries for leaves. The lookup wins from n = 8.

`? I I` reads a bit and continues as `I`, so ignored inputs fold as
follows:

- An ignored input before the first that counts is a `?II` prefix.
- A later one is a level `IGN k p s = k p (p (? I I) s)`: `B IGN CHAIN` for
  the chain so far.
- If the last input is ignored, `E` holds `I`/`C` for every row, the chain
  has a level for every input that counts, and `(?CC)10?C` follows, `?CC`
  behind a `?II` for each further ignored last input. `I` heads
  `C 1 0 ?C` after the reads and prints 1; `C` leaves `C 0 1 ?C`, 0.
