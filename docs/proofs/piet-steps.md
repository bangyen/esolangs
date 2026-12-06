# Piet worst-case execution

Count machine steps through halt on the default scale-one raster. Running
every truth table on every row gives maxima of 5, 30 and 40 at one, two
and three inputs. Tables 00, 1001 and 11100100 attain them.

## Triple-strip bound

For m≥4 essential inputs, set C=ceil(2^m/3). In the triple strip each
nonzero chunk takes one push; zero takes a push and a negation. Both
polarities of a nonconstant table have at least one nonzero chunk, so
even with the final complement instruction at most 2C steps depend on
the chunk values. The strip's remaining transitions, including halt,
take 4m+40 steps, plus two per ignored input. Adding an essential bit
therefore increases the maximum more than ignoring it.

Use zeros on rows 0, 1 and 2 and ones elsewhere. Three zeros force full
support (an ignored input duplicates every zero). Rows 1 and 4 rule out
majority in either polarity, and neither output is exceptional. The
stored complement has one seven followed by C−1 zeros; its entry width
including negation is 7+2(C−1)+1. Direct storage costs at least
2+7(C−2)+1 columns, strictly more for C≥6. The chosen strip thus attains
2C+4m+40 on every input.

## Other layouts

For the other routes, each step visits a distinct coloured block in the
strip or folded walk, counting the final blocked step at the halt. The
four turn instructions and the landing occupy distinct blocks, and a
white crossing contributes no command. Steps therefore fit within the
area of the chosen layout, which fits within the straight strip's area.
Constant, product and majority strips fit within 3(3n+7) codels by
counting their input reads, literal tests or final comparison. This is
below the triple maximum from n=4. For m≤3 the ordinary lookup strip
fits within 3(2n+51) codels (see [the area proof](piet-area.md)), below
the triple maximum from n=8. In both comparisons the gap grows with n.

For the intervening projections, choose any three positions, embed each
of the 256 three-input tables on those positions, and run the default
raster. This includes every lookup with at most three essential inputs.
All rows follow the same blocks: only the fixed lane turns change
direction. The largest measured counts for n=4,5,6,7 are 42,44,46,48,
below the triple maxima 68,82,108,154 respectively.
