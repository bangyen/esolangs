# Piet worst-case area

At scale one the largest default raster has 18, 114 and 159 codels for
one, two and three inputs. Enumeration of the 4, 16 and 256 tables gives
these maxima, attained by 00, 1001 and 11100100 respectively.

## Triple-strip bound

For m≥4 essential inputs, put T=2^m and C=ceil(T/3). The triple strip
has three rows, and a block of v codels takes ceil(v/2) columns along
the lower two. Apart from the stored chunks and optional complement
instruction its width is F+4m+40, plus two columns per ignored input.
F counts the pushes of sizes C+2, C and C+1, four columns serve each
indexed input, and 40 the fixed instructions and strip ends. Through
m=10 the pushes are literal and F=T/2+3; later C+2 and C+1 are factored.

Let s(v)=v, except s(0)=2, be a chunk's codels and p(v) its columns:
2,1,1,2,2,3,3,4 for v=0..7. The generator compares the direct and
complemented tables by codels, charging the latter one more to negate
the answer, and breaks ties by command count. Let d be s(v) minus the
other polarity's codels, and D its sum over the stored table. Direct
storage needs D≤1 and complemented storage D≤−1.

Every complete chunk has p(v)≤3+d(v)/5, with equality only at zero and
seven. With last chunk value u the chunks therefore take at most
3(C−1)+floor((D−d(u))/5)+p(u) columns.

- For odd m the last pair is u and 3−u, with d=−1,−1,1,1 and p=2,1,1,2,
  and 3(C−1)+2=T. Direct storage takes at most T. Complemented storage
  takes at most T−1 before its extra column, except with u=0 and equal
  numbers of sevens and zeros. That is a codel tie which the complement
  loses, having one more zero and the negation. So the maximum is T.
- For even m the last pair is u and 1−u, with d=1,−1 and p=2,1, and
  3(C−1)+2=T+1. Direct storage takes at most T+1, and complemented
  storage at most T before its extra column. So the maximum is T+1.

Direct storage with equal numbers of seven and zero complete chunks and
last chunk three attains T for odd m. For even m, C/2 sevens, C/2−1
zeros and last chunk one attain T+1. A dynamic program over chunk
multisets under the generator's own rule gives the same maxima at
m=4..9 (notes/n5-cells/piet_dp.py).

## Attainment

These tables use every input. For odd m their first half has a unique
zero. For even m their second half has ones only at its two endpoints,
which differ in more than one bit. Thus every lower bit matters, and
the halves have different populations. Neither table is one-hot or
one-cold. Rows of equal Hamming weight differ in output (rows 1 and
T/2 for odd m, or 3 and T/2+1 for even m), excluding either majority.

Increasing m adds more than two columns to the maximum width, so
dropping an essential input cannot improve on full support. With at
most three essential inputs the unpacked lookup already fits in
2n+51 columns (at most eight entries, each costing at most two);
packing can only reduce its area. Constants, literal products and
majority fit in 4n+10 columns by counting their input operations and
final comparison. Both ceilings are smaller than the triple maximum
from n=4. Hence the full-support strip bounds the maximum at every larger
arity. The dispersed witnesses keep that strip through nineteen inputs.
They preserve the optimal numbers of complete zero and seven chunks.
Full support and the shared strip's width can be checked from their
truth tables and operation lists without rendering the losing raster.

## Group signatures

For $n \ge 20$ set $d=\lceil n/2\rceil+2$, $Q=2^d$, and $B=T/Q$.
Group the rows by the first $d$ inputs. Keep chunks crossing group
boundaries at zero. In groups 1 onward, make the first two complete
chunks zero and seven. The position of the first rising edge then
identifies the group's alignment modulo three. Use $d$ subsequent pairs
of complete chunks to encode the group index, with one seven in each
pair. Different alignments have different markers, and within an
alignment the signatures differ.

Reserve group zero with exactly one enclosed seven and no other
ones. Its three ones rule out any ignored low input. For each high bit
there are two normal groups that differ only in that bit, and their
subtables differ. The optimal one count is $T/2+1$ at odd arity and
$T/2+2$ at even arity, ruling out the linear families.

Fill unused enclosed chunks to reach the optimal sevens count and
keep the final partial chunk. A normal group has at least $B/3-2$
complete chunks. The markers and signatures use $d+1$ sevens per
group and leave all but $d+1$ of its enclosed slots available for
sevens after filling. Since $B\ge12(d+2)$, the mandatory and available
counts straddle the required count of roughly $T/6$, even with one
reserved group. The same inequality ensures enough complete chunks
for the signatures.

At depth $d$ the $Q-1$ distinct normal groups all have names in the
shared strip. Its incoming stage pushes every child index at least
once. The index values alone use at least $(Q-1)(Q-2)/2$ columns.
With $Q^2\ge16T$ this exceeds the default strip width, at most
$3T/2+4n+44$. The area ceiling is therefore attained at every arity.
