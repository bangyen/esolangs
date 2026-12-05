# /// average-case formulas

Choose a valid input row uniformly and use the emitted layout.
The workspace measure sums the peak widths of unread source,
pattern and replacement. There is no runtime input cursor.
All characters in these layouts are ASCII. Let $P$ and $Q$
be the longest parsed pattern and replacement lengths in bytes.
Each is charged in full since a rule installs and retires it.

An unwrapped constant takes three steps and uses $16n+32$ bits. For a
minority-row layout with $k$ minority rows and filled source
length $L$, the exact means are
$$
2(k+2)+1+2^{-n}\bigl(k+n(2^n-k)igr),
\qquad 8(L+P+Q).
$$
All $k+2$ rules parse and retire and the answer prints once.
A minority row rewrites once and leaves no input to delete.
A majority row deletes $n$ input letters. All replacements
shrink the unread source, so its initial length is the peak.
For a folded constant or row layout, add two steps and one
per newline removed by the initial newline rule. A folded
constant uses $8(L+n)$ bits, with $L$ the filled folded length.

For a positional or counted lookup, let $S_0$ be the step
cost on the all-zero input. It can be computed by pricing one
parse and retirement per rule, one step per matching edit and
one final print. All expansions of table symbols and sweep
macros are independent of the row. The cleanup removes every
table entry exactly once, including the one turned into a
marker, and converts that marker to the answer. Each ignored
input is deleted once. Wrapping's initial newline rule, if
present, also has a fixed edit count.

For a positional lookup with $m$ essential inputs the mean
steps are $S_0+(2^m-1)/2$. If the projected index is $r$,
the binary-to-unary conversion replaces each `b` by `a*`.
Crossing a star past the next `a` doubles it, with one edit
per star in the previous prefix. The counts of `b` edits and
star crossings add to $r$: after each digit the star count
grows by their sum at that digit. The final `a` deletion
count stays at $m$. For a counted lookup the steps are
$S_0$ on every row, since each input letter is edited once.

For the source-width peak, price the following stage lengths
on the all-zero row. During any rule the length is monotone
in its edit count, so use the larger endpoint, after parsing
and before retirement. Include initial source and parsed-rule
boundaries. For a positional lookup, let $A$ be the peak
before conversion, $B$ the endpoint after replacing `b` and
$C$ the largest endpoint after doubling, during the subsequent
`a` deletion or during sweep-macro expansion. The exact mean
workspace is
$$
8\left(P+Q+2^{-m}\sum_{r=0}^{2^m-1}
\max\{A,B+\operatorname{popcount}(r),C+r\}\right).
$$
The replacement stage gains one character per retained one.
After doubling the extra length is $r$ and stays so until
the sweeps begin. The sweep and decoder rules only shrink
the source. Ignored-letter deletion before conversion may
finish earlier on some rows but only shrinks the source.

For a counted lookup instead take $A$ as the peak through
the input-letter conversion, and $C$ as the all-zero peak
during sweep-macro expansion if it exists. Its exact workspace
mean is
$$
8\left(P+Q+2^{-n}\sum_{j=0}^n\binom nj\max\{A,C+j\}\right).
$$
Omit $C+j$ when sweeps are written literally. The `b`
replacement has the same width and the `a` deletion shrinks.
The remaining $j$ stars persist through macro expansion.
