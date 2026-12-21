# Minsky Swap resource bounds

Write T=2^n and let m count essential inputs. A nonsymmetric lookup
holds the final essential bit in scratch and stores the other m−1
bits as a unary index. Its command line has 2^m+6m+12 commands at
full support of the projection. Each ignored input adds four commands
before the held bit or two after the last cascade, where nothing runs.
Convexity in m bounds the length by T+6n+12.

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
The largest pair prices with m<n are 61,77,99,131,183,282,462,800.
The full-support prices are 67,89,121,173,272,450,788,1444; symmetric
prices are at most 49,65,81,97,113,129,145,161.

For n≥10 and m<n, the command line costs at most T/2+8n+12, and the
at most T/4 pair targets and 8n+10 others cost no more than at full
support. The symmetric route has at most 8n+7 commands and 3n+4
targets. Constants have one target and at most 3n+3 commands.
Thus the full-support pair price is the largest from n=2 onward.

## Written workspace

The register pair and pointer together need at
most n+2 bits from n=3. Full support uses two scratch bits and at most
n−1 index bits; a zero index still uses one bit. The symmetric
route uses at most 3+bl(n) and constants use less. Add one bit for the
dump latch and the bit length of the command count for the cursor.

At n=4, a pair program has at most 52 commands and a symmetric one
at most 39, so both fit in 13 bits. At n=1,2 the register and pointer
ceiling is n+3.

From n=5 the largest cursor width is bl(T+6n+12). On the all-ones input the
full-support pair witness holds index T/2−1 and scratch 2 at the
same time. It writes the pointer, reaches the full command cursor,
and sets the dump latch. The same witness attains 13 bits at n=4.

## Diagram

The generator also builds the quasi-reduced diagram and ships
it when shorter, which it is on every extremal table above, so these
maxima are now bounds, not attained. Past line 1 a diagram only jumps
forward, except for one leaf of at most four commands, so no command runs
twice outside it: K = commands + 5 bounds its run. Every run ends on the
command count and the first register stays 0, so with m the largest second
register over the reachable states its workspace is exactly
W = bl(commands) + bl(m) + 3.

## Diagram at n=5: the shipped maximum is 163

A nonconstant table ships at most its diagram's length.  Over all 2^32
tables that length is at most 163, reached by 772,152 tables, counted by
[`scripts/minsky_swap/five_diagram.c`](../../scripts/minsky_swap/five_diagram.c),
a port of `_diagram`'s rendered length (equal to the generator's on
3,506 tables: 3,000 random, 500 one-heavy, six fixed).  The table
`00100111100101101110010001011010` ships 163, so 163 is the exact
maximum at n=5.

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

## Diagram at n=7: the pair cascade and the diagram race to 436

Let p be the number of `10` pairs, m_d the number of distinct
nonconstant nodes at depth d, V(k) = 4·((k−1)//2) + (k−1)%2 (V(0) = 0,
the largest value in `_state_values(k)`), S = Σ_{d=1..6} V(m_d), and
j_d ∈ {0,1} the jump at level d. From `_diagram`, level d contributes
a run (2 chars), cascade_d = V(m_d)+2+j_d `~`s, and ladder_d = V(m_{d+1})
`+`s (ladder_6 = 0); the header is 6 chars and the targets are
3 + Σcascade_d numbers. With tok = 20 + Σcascade + Σladder
= 34 + 2S + Σj commands, the diagram is tok + (3 + Σcascade) + Σdigits,
where the level-d targets are entry values at most pos_{d+1}+1 (pos_{d+1}
is the command index after level d's ladder), the header targets are 6
and end = tok+1 twice, and the level-6 targets are all one digit (its
children are constants). So the diagram is at most

tok + (3 + Σcascade) + 1 + 2·digits(tok+1) + Σ_{d<6} cascade_d·digits(pos_{d+1}+1) + cascade_6,

call this bound7′. (The round-9 version used tok = 18 + Σcascade +
Σladder, the n=6 constant; at n=7 the command count is 6 + 2·7 = 20, so
it undercounted by 2 — parity bounds at 132 against an actual 133. The
corrected bound is validated on 2000 random tables: it never fails,
minimum slack 15.)

Caps. Structurally m_1 ≤ 2, m_2 ≤ 4, m_3 ≤ 8, m_6 ≤ 2, and
m_{d+1} ≤ 2·m_d (a constant parent has constant children only). The
depth-5 nodes are the distinct nonconstant aligned 4-blocks of the table
(32 blocks, 2 pairs each) and the depth-4 nodes the distinct nonconstant
aligned 8-blocks (16 blocks, 4 pairs each). Let x count the 1010 blocks
(the only 4-block with two `10` pairs), y the blocks with exactly one,
z the blocks with none; 2x + y = p, x + y + z = 32. With w = 32 − x
non-1010 blocks and u distinct non-1010 types (u ≤ min(y,6) + min(z,7)),
m_5 ≤ 1 + u. Writing the 16 aligned 8-blocks as a = #(1010,1010),
b = #mixed, c = #(u,v) (2a + b = x, b + 2c = w), the 8-block types are
(1010,1010), at most min(b, 2u) mixed types, and at most c pairs (u,v),
so m_4 ≤ 1 + min(b, 2u) + c. Maximising over (x, b, u) gives the
feasible (m_4, m_5) frontier: at p = 50 the maximum m_4 + m_5 is 22, at
(11,11), (12,10), (13,9), (14,8), and max V(m_4) + V(m_5) = 40 at
(11,11) and (13,9), so S ≤ 60 at p = 50; the frontier tightens as p
grows (21 at p = 51, 20 at p = 52, 2 at p = 64).

Forced jumps. The jump at level d is 0 exactly when the top sum's child
is nonconstant and new (not seen at any earlier slot). If
m_{d+1} = 2·m_d, the 2·m_d slots hold exactly the m_{d+1} distinct
nonconstant children (each distinct child occupies at least one slot; a
constant child would leave a nonconstant child unplaced), so the top
child is new and nonconstant and j_d = 0. At the full early tree
(m_1, m_2, m_3) = (2, 4, 8) this forces j_0 = j_1 = j_2 = 0. At the last
level the children are constants, so j_6 = 1 always.

Slack. At level 5 a constant child costs 1 digit (entry 2 or 3) against
digits(pos_6+1) charged, and an unused sum costs 1. The constant-child
targets at level 5 number C, the total constant children of the m_5
distinct nonconstant 2-input functions: of the 14 such functions, 4 have
none (x6, ¬x6, XOR, XNOR), 8 have one, 2 have two (x5, ¬x5), so
C ≥ m_5 − 4 when 5 ≤ m_5 ≤ 12. The unused sums at level d number
M_d = V(m_d) + 3 − 2·m_d (cascade_d targets, of which
2·m_d − (1 − j_d) sums are used; the jump cancels). Hence the slack at
level d is at least (digits_d − 1)·(C_d + M_d), with C_d = 0 for d < 5
and C_5 as above, digits_d = len(str(pos_{d+1}+1)).

Maximisation. Bound7′ is monotone in each m_d and j_d, and the slack
lower bound is a function of (m_5, pos_6) and the M_d. Enumerating all
profiles satisfying the caps, m_{d+1} ≤ 2·m_d, and the forced jumps, and
subtracting the slack lower bound, the maximum net bound at p ≥ 50 is
429 at p = 50, profile [1,2,4,8,13,9,2], jumps [0,0,0,1,1,1,1]
(bound7′ 444, slack 15) — the same profile as the annealed max-diagram
table, whose diagram is exactly 429. The net falls with p (415 at
p = 51, 409 at p = 52, down to 189 at p = 64).

Case split for the shipped length: p ≤ 49 is closed by the pair route —
pair = G(E) + p with G ≤ 387 at full support (computed for all 127
essential subsets), so pair ≤ 436; p ≥ 50 is closed by the diagram
route, diagram ≤ 429. The p=49 table
`10101011011010101010100010100101100010101010100100101010101010101010111010011010101001111110101010100110101010101010001010101010`
has a pair cascade of 436 and a diagram of 437, so 436 is their exact maximum
at n=7; the cascade holding two inputs caps the shipped program at 367.

## From n=8: the race between the pair cascade and the diagram

With p `10` pairs the cascade is at most a constant G(n) plus p. A block of P
pairs with k not `10` is one of C(P, k)·3^k, and a level's distinct blocks
share the table's 2^(n−1) − p such pairs, so p caps every m_d
(`level_widths`). Bound7′ less its slack grows with each m_d: a node adds
at least 2 + 2w characters, w its level's target digits, and gives back at
most 1 + 2w through the slack and a forced jump. So the two are at most
max_p min(G(n) + p, bound7′): 759, 2590, 5066 and 9904 at n = 8, 10, 11
and 12.

## From n=7: the cascades holding two or three inputs

With k inputs held, every `~` of the last cascade but one targets a rung, at
most as wide as place 0's, and the rest depends only on n and k
(`held_chars`). Place 2^(2^k)−1 must occur for a whole ladder, and its target
is 6. So the shipped program is at most the shorter of the two: 367, 543, 1531
and 2826 with two held at n = 7, 8, 10 and 11, and 4863 with three at 12, all
below the race above. Rows of wide targets and one top place attain each.

On all ones into the top place the run takes 6(n−2)+T/4−1 commands of stages,
10 for the held inputs, T/4+1 for the cascade, 46 of ladder, 22 of answers and
the two leaf jumps: T/2+6n+68. The line has T/2+6n+71. With three held they
are T/4+6n+1050 and T/4+6n+1053, less from n=12, where that cascade ships on
tables that fill the ladder. The index takes n−2 bits beside a scratch of at
most 6, or n−3 beside 14, so the registers still take n+1 bits.
