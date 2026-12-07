# Minsky Swap resource bounds

Write T=2^n and let m count essential inputs. A nonsymmetric lookup
holds the final essential bit in scratch and stores the other m−1
bits as a unary index. Its command line has 2^m+6m+12 commands at
full support of the projection. Each ignored input adds four commands
before the held bit or sixteen after it. Convexity in m bounds the
length by max(T+6n+12,16n+4).

## Source

Pair targets 00, 11, 01, 10 cost one, one, one and two
decimal digits respectively. With m≥2 at least one pair differs from
10, or only the low bit would matter. Replacing the last 10 by 11
retains every essential input and gives a nonsymmetric table (rows
1 and 2 differ despite equal weight). All other jump targets depend
only on the positions of the essential inputs. With m=1 the negated
input uses the two-digit target on its sole pair.

At full support the end target is T+6n+13. Seven jumps use it. Each
of the n−1 stages before the held bit uses its skip target twice.
Counting the command line, separators and remaining target digits gives
5T/2+8n+23 plus the widths of those seven end targets and the 2(n−1)
stage targets.

For n=2..9, enumerate the nonempty subsets of essential positions.
For each, price the extremal pairs above and the symmetric cascade
with one jump per population count (both leaf targets have one digit).
The largest pair prices with m<n are 91,131,171,211,258,312,498,836.
The full-support prices are 67,89,121,173,272,450,788,1444; symmetric
prices are at most 49,65,81,97,113,129,145,161. The first-input negation
wins through five inputs, including the unary maximum of 51.

For n≥10 and m<n, the command line costs at most T/2+16n+12.
There are at most T/4 pair targets, each at most three characters
including a separator. At most 8n+10 other targets cost at most n+1
characters each: every address is bounded by max(T+6n+13,16n+5),
below 10^n. The resulting price is less than 5T/2 at n=10, and its
polynomial overhead grows by less than a factor of two per input.
The symmetric route fits the same bound: at most 8n+7 commands and
3n+4 targets. Constants have one target and at most 3n+3 commands.
Thus the full-support pair price is exact from n=6 onward.

## Written workspace

The register pair and pointer together need at
most n+2 bits from n=3. Full support uses two scratch bits and at most
n−1 index bits. A trailing ignored bit can increase scratch to three
bits but leaves m≤n−1; a zero index still uses one bit. The symmetric
route uses at most 3+bl(n) and constants use less. Add one bit for the
dump latch and the bit length of the command count for the cursor.

At n=4, a pair program with m≥2 has at most 60 commands
(maximize 2^m+6m+12+16(4−m) for m=2..4). A symmetric program has
at most 39. With m=1 the cursor can take seven bits, but the index
is always zero, so registers and pointer together need at most five.
Both cases therefore fit in 13 bits. At n=1,2 the corresponding
register and pointer ceiling is n+3; the first-input negation on all
ones attains 10 and 12 bits. At n=3 it reaches 12 bits.

From n=5 the largest cursor width is bl(T+6n+12): at five inputs
the ignored-tail endpoint has the same bit length, and thereafter
the full-support length dominates. On the all-ones input the
full-support pair witness holds index T/2−1 and scratch 2 at the
same time. It writes the pointer, reaches the full command cursor,
and sets the dump latch. The same witness attains 13 bits at n=4.

## Diagram

The generator also builds the quasi-reduced diagram and ships
it when shorter, which it is on every extremal table above, so these
maxima are now bounds, not attained. Past line 1 a diagram only jumps
forward, except for one leaf of at most four commands, so no command runs
twice outside it: K = commands + 5 bounds its run. The line stays within
commands + 1, the first register within 1, and each `+` and run runs at
most once, so the second register stays within the command count:
W = 2·bl(commands + 1) + 4 bounds its workspace.

## Diagram at n=6: the shipped maximum is 263

Let p be the number of `10` pairs, m_d the number of distinct
nonconstant nodes at depth d, V(k) = 4·((k−1)//2) + (k−1)%2 (V(0) = 0,
the largest value in `_state_values(k)`), S = Σ_{d=1..5} V(m_d), and
j_d ∈ {0,1} the jump at level d. From `_diagram`, level d contributes
a run (2 chars), cascade_d = V(m_d)+2+j_d `~`s, and ladder_d = V(m_{d+1})
`+`s; the header is 6 chars and the targets are 3 + Σcascade_d numbers.
With tok = 18 + Σcascade + Σladder = 30 + 2S + Σj commands, the diagram
is tok + (3 + Σcascade) + Σdigits. The level-d ladder entries sit at
positions at most pos_{d+1}+1 (pos_{d+1} is the command index after
level d's ladder), and pos_5 ≤ 31 + 2S, so when S ≤ 33 the level 0–4
entries are below 100 (at most two digits); the level-5 targets are
all one digit, since its children are constants and point at the
shared leaves or at 1. Hence Σdigits ≤ 1 + 2·digits(tok+1) + 2Σcascade
− cascade_5, and

diagram ≤ 70 + 5S + 4Σj + 2·digits(tok+1) − cascade_5,

with cascade_5 = V(m_5) + 2 + j_5. (Validated against the measured
diagram on 6000 random tables with S ≤ 33: the bound never fails,
minimum slack 6.)

The m_4 cap: the 16 depth-4 nodes are the aligned 4-bit blocks
(pair_{2j}, pair_{2j+1}). Let a_s count the even-position pairs of
type s and b_t the odd-position pairs of type t; a_10 + b_10 = p. The
distinct 4-bit blocks are the support of the 4×4 matrix with row sums
a and column sums b; row s contributes at most min(a_s, 4) distinct
blocks, so m_4 ≤ min(Σ_s min(a_s,4), Σ_t min(b_t,4)). Maximising over
the split of p gives m_4 ≤ 9 at p=22, 8 at p=23,24, then 7,7,6,6,5,5,4,4
at p=25..32. (The annealing maxima 9 at p=22 and 8 at p=23,24 meet it.)

Case split for the shipped length (the minimum of the routes):
- Constant tables ship the constant program (~18 chars).
- Symmetric tables have m_d ≤ d+1 (a symmetric function's depth-d
  subtrees are indexed by the popcount of the first d inputs), so
  S ≤ 1+4+5+8+1 = 19 and the diagram is at most 190.
- Input 5 ignored: then p = 0, the depth-4 blocks are (a,a,b,b) so
  m_4 ≤ 2 (`0011`, `1100`) and m_5 = 0, S ≤ 20, diagram at most 198.
- Input 5 essential, p ≤ 22: the pair route has length G + p, where G
  depends only on the essential set — the `~` targets are the pair
  leaves (13 for `10`, one digit otherwise), so each `10` pair adds
  exactly one character, and every other target depends only on the
  weights. G ≤ 241 with input 5 essential (the maximum, at full
  support; computed for every kept set containing input 5), so the
  pair route is at most 263.
- Input 5 essential, p ≥ 23: m_4 ≤ 8, so S ≤ 1+5+13+13+1 = 33 and the
  diagram is at most 262 (at Σj = 6, digits(tok+1) = 3, cascade_5 ≥ 3).

The p=22 table
`1011101010100010101000010110111010011010101010000111101010101010`
ships 263 (pair 263, diagram 264), so 263 is the exact maximum at n=6.
