# Piet worst-case area

At scale one the largest default raster has 18, 114 and 159 codels for
one, two and three inputs. Enumeration of the 4, 16 and 256 tables gives
these maxima, attained by 00, 1001 and 11100100 respectively.

## Triple-strip bound

For m≥4 essential inputs, put T=2^m and C=ceil(T/3). The triple strip
has three rows. Apart from the stored chunks and optional complement
instruction its width is 3C+5m+50, plus two columns per ignored input.
This counts the three pushes of sizes C+2, C and C+1, the five columns
per indexed input, and the fixed instructions and strip ends.

A chunk of value v costs v columns, except that zero costs two. The
generator chooses the cheaper of the direct and complemented tables,
charging the latter one column to negate the answer. Each complete
chunk costs nine across both choices at values zero and seven, and
seven otherwise. The final chunk has two bits for odd m and one for
even m.

- For odd m the last pair of costs sums to at most five. The smaller
  total is at most (9(C−1)+5+1)/2 = 3T/2. Use equal numbers of seven
  and zero complete chunks, in that order, and finish with three.
  Both choices cost exactly 3T/2.
- For even m the last pair sums to three. If any full chunk is internal
  (one through six), averaging gives at most floor((9(C−1)−2+3+1)/2)
  = 3T/2−1. Otherwise let k count complete sevens. For k<C/2 the
  direct cost is at most 2(C−1)+5k+2. For k≥C/2 the complemented cost
  is at most 7(C−1)−5k+3. Both are at most 3T/2−1. Put C/2 sevens
  first, then zeros, and finish with one to attain the latter bound.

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
$5T/2+5n+52$. The area ceiling is therefore attained at every arity.
