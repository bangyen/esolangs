# Very logical esolang: stored lookup

`lookup(table)` emits, in CC syntax, `N STEP FINAL B I E`, where:

- `E` holds the entries over the essential inputs in row order, `1`/`0`,
  one char each.
- `N` is the Church numeral n.
- `STEP k p s = k (DBL p) (p (λu. p (λv. ? v u) s) s)`.
- `DBL p k f = p (λg. p k g) f`.
- `FINAL p s = p I s`.

The basis (C, G, I, L, O) has no K, so every term is λI: each bound
variable is used. Only `?` discards, and it discards the unread half. The
absorber `P_m k f x_1..x_m = k (f x_1..x_m)` starts as `P_1 = B`. Each
level packs each half of its entries into a closure and reads with
`? v u`. `FINAL` spends the last absorber, `P_T I s`, instead of dropping
it. The chosen bare entry prints its bit.

Church zero `λf x. x` would drop `f`, so numerals start from `I` (one) and
`2 = W B`. `N` is the shortest spelling by successor, product `B a b` and
power `a b = b^a`. No step shrinks a value, so intermediates stay at most
n. At n=8 that is `B 2 (2 2)`, 105 chars.

The size is T + |N| + 283 on every table using all inputs, against the
tree's 4T - 1. The lookup wins from n = 8.

`? I I` reads a bit and continues as `I`, so ignored inputs fold as
follows:

- An ignored input before the first essential one is a `?II` prefix.
- After ignored last inputs the entries are `I`/`C`, picking from `10` behind
  a `?II` each, so nothing prints before the last read.  One read past the
  input's end drops the bit not picked.  46 characters at one such input.
- A middle ignored input is a level `IGN k p s = k p (p (? I I) s)`. The
  chain is abstracted over STEP with C, B and `W (G N rest)`.
