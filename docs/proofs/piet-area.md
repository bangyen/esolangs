# Piet's worst-case area

At scale one the largest default raster has 18, 114 and 159 codels for
one, two and three inputs. Enumeration of the 4, 16 and 256 tables gives
these maxima, attained by 00, 1001 and 11100100 respectively.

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
from n=4. Hence the full-support strip attains the maximum at every
larger arity.
