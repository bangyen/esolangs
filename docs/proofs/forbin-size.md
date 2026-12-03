# Forbin's block-width race

Through three inputs exhaustive generation gives 88, 131 and 190
characters. For four through twenty-two inputs the block width D giving
the tight ceiling is respectively 3 (n=4), 4 (5..7), 5 (8..9),
6 (10..11) and 7 (12..22). With B=2^D and L=2^(n−D), the full
unshared tree of literal leaves costs 16n+2+G+L(24+2B) characters.
G counts the register, including longer names for its cells. The rest
counts the reads, L block calls and L−1 branch headers and braces.
All input and table names have one letter in this range.

For D≥4 replacing a literal by a constant call saves at least 2B−3
characters, enough to pay the printer definition (at most 25 with its
newline). Collapsing an internal constant span saves still more.
Sharing a repeated subtree also cannot increase this ceiling.
Charge sharing bottom-up, with nested definitions counted separately.
At most 2^17 tree nodes are visited at these widths, hence at most
three letters per name. A definition's wrapper costs at most seven
and each call at most fourteen including its newline. Two uses thus
break even with a body of 35 characters; further uses save at least
as much. Every nonconstant literal has at least 16 entries, and an
internal branch has a header and closing brace plus two children,
each at least a one-letter call: both bodies exceed 35 characters.

At n=4 the two eight-entry leaves cannot coincide at full support,
and at most one can be constant. The constant call and its printer
increase the literal-tree cost by ten; the one-hot table attains 256.
If a projection retains m<n inputs, each discarded input adds 16
read characters to the m-input build. Each successive full-support
ceiling through n=22 increases by more than 16. Constants use a
single read helper and are shorter throughout.

For n=5 use the four bytes 0,255,1,2 in order. For 6≤n≤19 concatenate
consecutive sixteen-bit words starting at one, and at n=20 use all
sixteen-bit words starting at zero. Measuring all candidate widths and
the selected default attains the stated ceilings. For 21 and 22 inputs pair each sixteen-bit word i with
i+j modulo 65536 in increasing i order, taking j=1 and then j=2
when a second pass is needed. The seven-input build again wins.

## Shared blocks at larger arities

Consider the four-, five- and six-input block builds separately. Put B=2^D,
L=2^(n−D), and choose the smallest w with 52^w≥2L+n+B+9. The tree has
fewer than 2L nodes, and the fixed identifiers and five reserved words
fit in the remaining allowance. Thus a call costs at most c=w+11 and a
definition wrapper costs at most a=w+4, including newlines. An input
name has at most two letters through n=134. A guard and closing brace
therefore cost at most 15. Write g=max(15,a).

Give a subtree with l leaf positions a budget of lc+(l−1)g. A constant
call fits even at a leaf. For an internal node reached once, splitting
the budget pays its guard and both child budgets. When reached k≥2
times, only one copy is expanded. The other k−1 budgets pay all k
calls and the wrapper because each internal budget is at least 2c+a.
At leaf level charge calls to the c allowance. Pay separately for the
body and wrapper of each distinct nonconstant block, at most
min(L,2^B−2) bodies of at most 2B+11+a characters each. This also pays
for unshared literal leaves. Projection only reduces the tree depth
and the number of blocks; with fewer than D essential inputs a single
shorter literal fits the same allowance.

Outside the tree, the reads cost at most 17n+8. The register has
at most 9B+12D+21 characters from the register count above. Both
printers, main and separators fit within the remaining allowance in
17n+12B+50D+200. Constants fit there as well. Taking the least of
these three ceilings and the seven-input ceiling gives the ledger bound.
It is strictly below the seven-input ceiling at every n=24..134.
