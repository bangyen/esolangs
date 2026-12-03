# Bleh decision-diagram workspace

Within the decision-diagram construction, the worst run takes a matching branch at every input and calls the
widest available function at every depth. Its written workspace is

```
128n + 1 + bit_sum(2n) + V + K + bl(2n) + bl(n)
```

Here `bit_sum(k)` sums the ordinary bit lengths below `k`. A stored zero
address costs one bit. The terms are the heap, control peak, continuation
peak, next heap address and input cursor. Lookahead stays empty.

## A fully matched path

At depth `d`, forcing the byte passed to the branch allocates heap slot
`2d` for the checked read and `2d+1` for its input primitive.
Both thunks finish as eight-character bitstrings (64 bits). Their unforced
calls cost only 8 and 56 bits. The heap therefore peaks after all reads.
The generator emits literal patterns with empty environments.

Let `L[d]` be the maximum alias length at depth `d` and
`b = max(1, bl(2d))`, also the width of `2d+1`. The evaluator holds the
call and its one-character read alias, or the function name, heap address
and branch index while matching. Forcing the input stacks both update
addresses and both pending matches. The validator is named `3`; each
branch index is zero or one. A final literal print costs 128 bits in
control and 105 in its argument frame. The exact component peaks are

```
V = max(128, max_d (8L[d] + max(8, b+1)))
K = max(105, max_d (8L[d] + 4b + 10))
```

The largest ID at a depth is bounded by one plus the sum, over that and
all deeper internal levels, of `min(2^d, 2^(2^(n-d))-2)`. The two
constant IDs are reserved. The generator assigns the rest bottom-up,
in first-occurrence order. Bijective base 52 converts the largest ID
to `L[d]`; escaping the name `main` preserves its length.

## Joint attainment

For `n≥3`, let `w` be the largest power of two with
`w + log2(w) ≤ n`. There are `S=2^w` words of width `w` and room for
`M=2^n/(2w)` two-word parents, where `S/2 ≤ M ≤ S²/2`. Write the words
1 through `S-2` in order, paired consecutively. Reserve the last pair
`(S-1,S-2)`. Between them place the first `M-S/2` ordered pairs
`(i, i+k mod S)`, with `i=0..S-1` for successive offsets starting at
`k=2`. These pairs are distinct and have unequal children. They avoid
the initial offset one and end before the reserved pair at offset
`S-1`, position `S-1` (even for `S=4`).

Every parent and hence every larger aligned block is distinct; the
rightmost is named last. All nonconstant width-`w` words occur in order
before any repeat. For each smaller aligned width, its nonconstant
words likewise first appear in increasing order, as low bits of the
initial sequence. The last nonconstant at each such level is a string
of ones ending in zero. Thus the rightmost row visits a branching node
with the largest ID at *every* depth. It also fills both heap slots per
input and reaches the print. The tables `01` and `1101`
attain the print-dominated cases directly.

[The witness tests](../../src/esolangs/languages/bleh/tests/test_workspace.py)
compare every workspace snapshot of the generated run with the same
path after replacing untaken bodies. The machine stores the current
function name and branch index; an untaken body never enters its
workspace. This lets the native interpreter exercise the long-name
regimes through 160 inputs without materializing a `2^160`-row table.

## Skipped decisions

An equal-child function reads as a statement. This removes the outer
thunk, losing at least `64 + bl(2n-1)` heap bits if any decision is
skipped. A block tail-calls its last expression, so statement frames
from successive stages never nest. Set `B=bl(2n)` and let
`Z=1+digits(n-1)` bound a constant-subtable name.

| Component | Upper bound with a skipped decision |
| --- | --- |
| Control | `max(136, V+8, 8Z+16)` |
| Continuation | `max(K+16, 146+2B, 8Z+26+2B)` |

The sequence holds the read name (8 bits) and its successor. The latter
is a call, a call with a read, or a literal print (128 bits). The
statement frame adds a one-bit index. Forcing the validator beneath it
adds its name, index and two copies of the address. For a nonconstant
successor the address width is at most the full successor's `b`, giving
at most `8L[d]+26+2b ≤ K+16`. For a print the same sum is at most
`8+128+1+8+1+2B`. Ordinary matched stages keep the fully matched
bounds since their heap addresses can only decrease.

The tests check the two component increases together against the lost
heap slot for `n=1..127`. For `n≥128` the root alias alone dominates
the constant-name and print terms. At depth
`d=n-ceil(log2 n)-1` there are `2^d` distinct nodes in the witness.
Fewer than `64^k` aliases have length at most `k`, so
`L[0] > d/6`. With `ceil(log2 n) ≤ n/16`, `B ≤ n/16+2` and
`Z ≤ B`, this gives `8L[0]+8 ≥ 8Z+16` and
`8L[0]+14 ≥ max(146+2B, 8Z+26+2B)`. The control and continuation
can gain at most 8 and 16 bits, less than the lost slot.

A constant root emits a flat block. It allocates only the `n` validator
thunks. The read names and print cost `8n+128` in its sequence; the
frame index costs at most `bl(n)` and the nested validator at most
`9+2B`. Even allowing `B+1` extra control bits, the increase over the
print floors is at most `16n+33+3B+bl(n) ≤ 64n`, paid by the missing
`n` byte thunks.
