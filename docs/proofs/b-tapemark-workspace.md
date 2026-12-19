# B-tapemark workspace

At one input the two constants peak at 51 written bits. The identity and
negation each attain 746 bits on both rows in the counted layout. Their
9-by-14 grid also attains the 126-cell source maximum; each constant
uses four cells. For every `n≥2` the maximum is the full positional
lookup: a 2D data grid with the stages beside it. Parity with row 1
flipped uses every input and breaks symmetry, so the counted layout
cannot enter its race. Write `T = 2^n`.

## Counting the peak

A configuration costs eight bits per grid mark, both coordinate widths
per mark and per pointer, and the swap, heading and halt flags. A
coordinate costs its absolute bit length (at least one), plus a sign bit
when negative. The input cursor contributes `bl(n)` independently.
The start arrow occupies no program cell.

Let the data grid have `R` rows and `C` columns, `RC = T`. The arrow
stands at `x0 = 3C+3`, and the copy writes the `T` marks at
`x0-C < x ≤ x0+C`, `0 ≤ y < R/2`. Stage `k` writes its digit at `(x,y)`
and two control marks (a backslash and a percent sign) at `(x,y+1)` and
`(x+1,y+1)`, where `x = x0+C+1+E` and `y = 2k-1+S`. Here `E` sums the east
weights of earlier zero bits (the first input's and the column inputs')
and `S` the south weights (the row inputs'). Both sides of a stage step
two rows south, and the `|` on its row 5 cancels their step east.

Only the first digit has a negative coordinate, `y = -1` in every row.
Each other coordinate is nonnegative and grows with each zero bit, so the
all-zero prefix widens every mark and every pointer position at once. The
last stage writes the last mark; [the formula](../../src/esolangs/languages/b_tapemark/tests/formulas.py)
walks it and the way out for both last bits, and no earlier configuration
wins, since it lacks those three marks. Running every row through seven
inputs and every seventh at eight and nine meets the formula exactly.

## Excluding projections

A lookup of `m<n` essential inputs copies half the marks or fewer and has
the smaller box, as the [closed-form shape](../../src/esolangs/languages/b_tapemark/generator.py)
is nondecreasing in `m` ([checked](../../src/esolangs/languages/b_tapemark/tests/test_workspace.py)
for every `n<40`). Through eight inputs a parity table on each essential
subset represents its whole geometry, and the program-cell ceiling puts
every proper subset below the full lookup. At one and two inputs the
native interpreter checks every table and row.

For larger `n` count marks. A stage costs at most 40 marks and its walk
one `|` a step and four mirrors a fold, so a lookup of `m` inputs, at
most `t = T/2` entries, holds `4t` marks in the two grids together plus
`O(R+C+n)` in the links, walks and stages. With `R` and `C` both
`O(√(nT))` that is `(4+o(1))t`, against at least `4T` for the full
lookup. Both charge a mark `8+n+O(log n)` bits at most, and all but a
vanishing share of the full lookup's marks are charged
`8+n-O(log n)`. The full lookup therefore costs more by a factor tending
to two.

## Excluding the counted staircase

The staircase copies `n+1` answers and uses only unit-weight stages. It
fits in `(n+2) × (9n+5)` and holds at most `39n+12` program marks and
`5n+1` data marks, `O(n log n)` bits. At three inputs its peak is
measured below the grid's 2,342 bits; from four through eight the
program-cell ceiling is. At nine it is below `(44n+14)(2n+19)` = 15,170
bits, under the 45,792 of the grid, and grows by at most `(10/9)^2` an
input while the copy doubles.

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
