# Piet worst-case execution

Count machine steps through halt on the default scale-one raster. Running
every table gives maxima of 5, 13 and 19 at one, two and three inputs,
attained by 00, 0110 and 00000110.

A strip's direction never turns, so every row crosses the same blocks, one
step each, and one more step halts. For n≥4 essential inputs the
[pair strip](piet-area.md) has T/2 pairs, C commands that push their count,
1+4(n−2) that read the row number, seven that select a pair and its bit,
one that prints and one that negates a stored complement:

    T/2+4n+C+3 steps at most.

The complement ships where it is narrower by more than its negation.
`lookup_witness` with its 01 pair last is such a table at every measured
arity, n=4..10. An ignored input adds two steps where an essential one adds
four and doubles the pairs.

A block takes at least one column, so a product, majority count or constant
has at most 4n+10 steps. The shared route's worst row is measured as E.
