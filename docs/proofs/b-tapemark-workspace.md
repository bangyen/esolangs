# B-tapemark workspace

At one input the two constants peak at 51 written bits. The identity and
negation each attain 746 bits on both rows in the counted layout. Their
9-by-14 grid also attains the 126-cell source maximum; each constant
uses four cells. For every `n≥2` the maximum is the full positional lookup. Parity with row
1 flipped uses every input and breaks symmetry, so the counted layout
cannot enter its race. Write `T = 2^n`.

## Counting the peak

A configuration costs eight bits per grid mark, both coordinate widths
per mark and per pointer, and the swap, heading and halt flags. A
coordinate costs its absolute bit length (at least one), plus a sign bit
when negative. The input cursor contributes `bl(n)` independently.
The start arrow occupies no program cell.

[The formula](../../src/esolangs/languages/b_tapemark/tests/formulas.py)
charges the winning layout's cells once. Copy strips and folded runs
repeat at stride two in y. Summing coordinate widths over their intervals
prices a whole run at once. The data copy adds `T` marks on row `2n+1`,
from the start column `x0` westward.

At entry to stage `s` (zero-based), the data pointer is at
`x = x0-T+s+a`, `y = 1+2s`. Here `a` is the sum of the weights of
earlier zero bits. The stage writes its digit at `(x,y)` and two control
marks (a backslash and a percent sign) at `(x,y+1)` and
`(x+1,y+1)`. Its weight is `w = T/2^(s+1)`, so `0 ≤ a ≤ T-2w`.
The zero arm walks east by `w`; both arms advance one column and two rows.
The final westward walk selects the answer byte. Its value affects only
the character printed.

For a fixed final bit, all last-stage paths are horizontal translates on
the data grid. Their furthest east excursion from the entry is two
columns (weight one and the common advance). Earlier marks have offset
zero or one. At either sort of point the sum of the two extreme x
coordinates is at most `2(x0+n+2)-T`. When this is nonpositive the
leftmost coordinate has greatest charged width, including its sign.
Thus an all-one prefix simultaneously maximizes the widths of the
earlier marks and every last-stage position in a folded layout.

At nine inputs the winning fold starts at `x0=40`. For `n≥10` every
candidate fold has strip width `c ≤ 6n+2√T` by the generator's three
width formulas. Thus `2(x0+n+2) ≤ 40n+12√T+12 < T`, using
`x0=n+4+3c`. The last inequality holds at ten and its right side
doubles faster than either term thereafter. In a wide layout the start
is at `3T+n+3` and every data x stays positive, including the final
westward walk; the all-zero prefix maximizes the widths instead.

No earlier stage can win at `n≥9`. Before the last stage at least its
three marks are missing, while all existing marks fit the extreme prefix.
Each missing mark costs at least `8+n+bl(n)` on that prefix: its absolute
x is at least `T/2` and its y is at least `2n-1`. The two pointers and
flags together cost at most `2n+2bl(n)+17`. Indeed the program area is
at most the wide rectangle `(3T+n+14)(9n+3)`, and the data coordinates
have magnitudes at most `3T+3n+12` and `2n+5` by the copy and stage
walks. This overhead is smaller than the three missing marks alone.
The formula walks the final stage for both last bits on the extreme
prefix. Through eight inputs it checks all prefixes; running every row
of the full positional layout verifies the peak against the native machine.

## The 2D data grid

From four inputs the full lookup takes the 2D data grid instead. Put
`a=⌊n/2⌋`. Stage `k` writes at `x = x0+k+E`, `y = y0+2k+S`, where `E`
sums the east weights of earlier zero bits (bit 0 and bits `a` onward)
and `S` the south weights of earlier zero bits `1..a-1`. The two sums
use disjoint bits. Every stage x is positive, so an all-zero east prefix
widens every mark and pointer. Every stage y is negative, but the exit
column walks `2^(a-1)` cells south and may cross zero, so the formula
walks all `2^(a-1)` south prefixes and both last bits through the last
stage. The all-one row is not the worst: at nine and ten inputs it falls
12 and 15 bits short of row `0 1^(a-1) 0^(n-a)`. All 512 rows at nine
inputs peak at most at the formula's 44,933 bits, attained by rows 224–227.

## Excluding projections

Put `t=T/2`. Every proper projection copies at most `t` entries and its
weights sum to at most `t-1`. At `n≥9` every fold width is at least
eight and every run length at least twelve. The copy uses three marks
per entry, the stage runs one per unit of weight. There are at most
four connectors per copy strip and at most six extra marks per complete
fold of a weight. The fixed stencil, climb, turns and exit together
cost at most `50n+10` marks. Hence the program has at most
`5t+50n+14` marks and the data grid at most `t+3n`. These bounds also
cover constants.

Let `A = bl((3t+n+14)(9n+3))+1` and
`D = bl(3t+3n+12)+bl(2n+5)+2`. The generator can always take the
wide rectangle, giving the program coordinate-width sum at most `A`.
A single-strip fold wider than the projected table has a wider bounding
box than the wide layout and at least as many rows. Every winning copy
therefore starts at most `3t+n+4` columns from the origin. Copying moves
west; the stages add at most the sum of the weights and one per input.
The climb and stages stay within `2n+5` rows on the data grid. Thus
the data coordinate-width sum is at most `D`. A projection costs at most

```
(5t+50n+14)(8+A) + (t+3n)(8+D) + A+D+4+bl(n).
```

[The arithmetic check](../../src/esolangs/languages/b_tapemark/tests/test_workspace.py)
compares this with the attained full-layout value for every `n=9..127`.
At nine the comparison is 52,462 versus 65,522 bits. Through eight, a
parity table on each essential subset represents its entire geometry.
The program-cell bound excludes every proper subset from three through
eight. The same check excludes the counted
layout at three through eight: every nonconstant symmetric table paints
the same staircase of `n+1` digits and uses only unit-weight stages. At
one and two inputs the native interpreter checks every table and row.

For `n≥128` the displayed upper bound is below `4nT`. Both `8+A` and
`8+D` are at most `n+bl(n)+15 ≤ 5n/4`, and the number of marks plus
three allowances for pointers, flags and cursor is at most
`3T+53n+17 < 3.01T`.

The full program already contains at least `4T-1` distinct cells from
the copy and runs. Fewer than `T/16` nonnegative coordinate pairs
have combined width below `L=n-ceil(log2 n)-4`: at combined width
`s` there are at most `(s-1)2^s` pairs, and summing below `L` gives
less than `L·2^L ≤ T/16`. Thus at least `3.9T` program marks cost
`8+L ≥ 15n/16` bits each. Of the `T` distinct data columns at least
three quarters have absolute x at least `T/8`, costing at least
`n-2` bits each. These two contributions exceed `4nT`.

## Excluding the counted staircase at larger arities

For `n≥9` the staircase fits in `(n+2) × (9n+5)`. Each copy row has five
marks and each of the `n` connectors has two. Excluding the start arrow
gives `7n+4` marks. The climb and turns add `2n+4`, the unit stages
`29n`, and the exit `n+4`, giving at most `39n+12` program marks. The `n+1` copy instructions
and at most four writes in each stage give at most `5n+1` data marks.

Even the general step ceiling gives a coordinate magnitude below
`9n+5 + 15T+33n+11 < 16T`. Each signed coordinate therefore costs at
most `n+5` bits. Including both pointers, flags and cursor, the staircase
costs at most `(44n+13)(2n+18)+4(n+5)+5+bl(n) < (44n+14)(2n+19)` bits.
At nine inputs the latter is 15,170 bits, below the 15,360 bits charged
by the positional copy's `3T` program marks alone. The quadratic grows
by at most `(10/9)^2` per additional input while the copy doubles.


## Lower bound with linear-size source

The log factor is forced in the worst case for any generator whose
source uses at most $N=CT$ characters, for a fixed constant $C$.
A linear grid-area bound also implies a linear character bound.
The interpreter charges the initial program grid as part of the
configuration when the configuration first changes. Keeping the
answers in the source grid therefore still incurs address costs.

Count the nonblank source marks together with the start arrow, and
write $k$ for their number. In row order, encode the $k$ vertical
gaps (zero within a row) and the $k$ horizontal gaps (resetting
at each new row and counting from column $-1$). Each list sums to
at most $N$: the vertical gaps telescope, and the horizontal gaps
sum to the lengths of the marked row prefixes. Count the arrow
in the same fixed alphabet as the other marks. A loaded grid and
start state are determined by these gaps and symbols. Comments,
trailing blanks and line endings do not add any states.

For a fixed $k$ there are at most $a^k\binom{N+k}{k}^2$ such
encodings, with $a$ the fixed alphabet size. Using
$\binom{N+k}{k}\le(e(N+k)/k)^k$, the base-two logarithm of the count
for $k\le\delta T$ is at most
$\log_2(N+1)+\delta T[\log_2a+2\log_2(e(C+\delta)/\delta)]$.
Here the bound on the summand increases with $k$. Choose a fixed
$\delta>0$ small enough that the bracket times $\delta$ is less than
one. Even allowing both swap dialects only adds one bit to the
logarithm. A loaded state and dialect compute at most one of the
$2^T$ truth tables on the fixed Boolean inputs. Thus for all
sufficiently large $n$, some tables require $\Omega(T)$ source marks.

Among those marks, at most $2^{n/2}$ have both coordinates less than
$2^{n/4}$. Every other mark charges at least $n/4$ bits for one
coordinate. Removing the single arrow leaves
$\Omega(nT)=\Omega(T\log T)$ charged bits in the initial grid.
The existing linear-size generator attains the matching worst-case
upper bound.

## The class is the model's floor

A random table over `n` inputs carries `T` bits, and a mark carries at
most eight, so all but a vanishing share of tables need at least `T/8`
program cells. Distinct cells have distinct coordinate pairs, and at most
`4^k` pairs have both widths at most `k`, so `N` cells pay at least
`N(log₄ N - 1)` coordinate bits between them. Any program for such a
table thus peaks at `Ω(T log T)` bits under this charge, and no layout
lowers the class.
