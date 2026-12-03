# Forbin's block-width race

Through three inputs exhaustive generation gives 88, 131 and 190
characters. For four through twenty inputs the block width D giving
the tight ceiling is respectively 3 (n=4), 4 (5..7), 5 (8..9),
6 (10..11) and 7 (12..20). With B=2^D and L=2^(n−D), the full
unshared tree of literal leaves costs 16n+2+G+L(24+2B) characters.
G counts the register, including longer names for its cells. The rest
counts the reads, L block calls and L−1 branch headers and braces.
All input and table names have one letter in this range.

For D≥4 replacing a literal by a constant call saves at least 2B−3
characters, enough to pay the printer definition (at most 25 with its
newline). Collapsing an internal constant span saves still more.
Sharing a repeated subtree also cannot increase this ceiling.
Charge sharing bottom-up, with nested definitions counted separately.
At most 2^20/8 fresh names are needed at these widths, hence at most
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
ceiling through n=20 increases by more than 16. Constants use a
single read helper and are shorter throughout.

For n=5 use the four bytes 0,255,1,2 in order. For 6≤n≤19 concatenate
consecutive sixteen-bit words starting at one, and at n=20 use all
sixteen-bit words starting at zero. Measuring all candidate widths and
the selected default attains the stated ceilings. These are finite
witnesses; the seven-input block ceiling beyond n=20 is still open.
