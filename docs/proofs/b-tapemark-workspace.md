# B-tapemark workspace

At one input the two constants peak at 51 written bits. The identity and
negation each attain 746 bits on both rows in the counted layout. Their
9-by-14 grid also attains the 126-cell source maximum; each constant
uses four cells. For every `n≥2` the maximum is the in-place lookup on
all `n` inputs. Write `T = 2^n`.

## Counting the peak

A configuration costs eight bits per grid mark, both coordinate widths
per mark and per pointer, and the swap, heading and halt flags. A
coordinate costs its absolute bit length (at least one), plus a sign bit
when negative. The input cursor contributes `bl(n)` independently.
The start arrow occupies no program cell.

A lookup is a box: `R = 2^a` rows of `C` columns of cells, `RC = T`, or
`T/2` folded over the first input with a chain of `k ≤ R` compares, or, from
ten inputs, `T/4` folded over two with a chain for each of 13 letters, beside
a stack of stages cut into at most four columns. Every chain is at most
`R`, reached at every `a` by one table with an `N` at each fourth cell, so
the least area at the longest chains of one fold is the worst area (the same
table fills eleven letters' columns, so two folds cost more), and a box ships
only within it. [The formula](../../src/esolangs/languages/b_tapemark/tests/formulas.py)
enumerates those boxes below ten inputs and walks each with no blank cell.

The stages write the second grid's marks: a row input's 0 bit writes one
pipe for each row of its weight, a 1 none, and every other block writes the
same on each row. So the peak has every row input 0. A column input writes
three marks either way, further west, at wider coordinates, after a 1; the
formula takes the larger of both ends. The program grid never loses a mark,
so the last write or a step of the way out is the peak. The walk meets the
interpreter's count on every run measured through nine inputs.

## Excluding projections

A lookup of `m<n` essential inputs has the smaller box, wherever the
ignored ones stand
([checked](../../src/esolangs/languages/b_tapemark/tests/test_workspace.py)
for every contiguous placement through `n=16`). Through eight inputs a
parity table on each essential subset stays below the full lookup. At one
and two inputs the native interpreter checks every table and row.

For larger `n` a shipped box has `R` and `C` in `O(√T)`: its stack is at
least `3R/16` rows of nine cells or more and at least `C/4` rows, so its area
is at least `1 + 9/C` of its cells, against `1 + O(1/√T)` of them at
`R = 2C`. A lookup of `m` inputs then holds at most `t = T/4` cells and
`O(√T + n)` other marks, against `T/2` for the full lookup, and all but a
vanishing share of either are charged `8+n+O(log n)` bits.

## Excluding the counted staircase

The staircase copies `n+1` answers and uses only unit-weight stages. It
fits in `max(9, n+2)` columns by `9n+5` rows and holds at most `39n+12` program marks and
`5n+1` data marks, `O(n log n)` bits. From three through eight inputs its
program-cell ceiling is below the lookup's peak. At nine it is below
`(44n+14)(2n+19)` = 15,170 bits, under the 17,828 of the lookup, and grows
by at most `(10/9)^2` an input while the cells double.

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
program cells. Distinct cells have distinct coordinate pairs. A coordinate
of width at most `k` is one of `3·2^(k-1) - 1` values (`2^k` non-negative,
the rest negative with a sign bit), so fewer than `4^(k+1)` pairs have both
widths at most `k`, and `N` cells pay at least `N(log₄ N - 2)` coordinate
bits between them. Any program for such a
table thus peaks at `Ω(T log T)` bits under this charge, and no layout
lowers the class.
