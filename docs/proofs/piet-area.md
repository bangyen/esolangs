# Piet worst-case area

At scale one the largest default raster has 10, 26 and 46 codels for one,
two and three inputs. Enumeration of the 4, 16 and 256 tables gives these
maxima, attained by 00, 0110 and 00000111 respectively.

## Pair-strip bound

For n≥3 essential inputs put T=2^n and N=T/2. The lookup is a two-row strip
of N pushed pairs, then the push of N (P columns), four columns an input
beyond the second, ten fixed ones and the halt's. With the complement's
negation that is E+P+4n+2 columns, E the pairs' columns.

A pair is a block of c=1..4 codels, and the complement of a pair swaps 1
with 2 and 3 with 4. An odd block leaves one spare cell. A block of three or
four takes a spare left by its predecessor; a block of one or two abandons
it. So twice the columns is the codels, plus the abandoned cells, plus the
last spare.

Let D and F be the pairs' columns in the two polarities. Per pair, the codels
of both sum to 7 for c=3 or 4. For c=1 or 2 they sum to 3, and at most two
spares are abandoned. The last input is essential, so some pair is 1 or 2.
Hence 2(D+F) ≤ 7N−2+2, so D+F ≤ 7T/4. The generator takes the narrower
of D and F+1, at most floor((7T/4+1)/2) = 7T/8 columns. A spare under the
push of N can only narrow either. The area is at most

    2(7T/8+P+4n+2) = 7T/4+8n+2P+4.

## Attainment

Take the first pair 01, N/2−2 pairs 11 and the rest 00. Then D=7T/8 and
F+1≥D. `lookup_witness` scatters the 11 pairs so that the shared
route is wider; the measured area equals the bound at n=4..12. At n=3 the
witness measures 18 and `00000111` attains the bound, 46.

## Other layouts

The shared route, literal products and the majority count ship only where
their strip is narrower. An ignored input costs two columns where an
essential one costs four and doubles the pairs, so projections stay below.
Constants take 2n+3−b columns.
