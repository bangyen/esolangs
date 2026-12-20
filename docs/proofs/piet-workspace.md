# Piet worst-case written workspace

The meter sums each written component's peak bit count. Exhausting every
row of every one-, two- and three-input table gives 9, 16 and 28 bits,
attained by 00, 0110 and 00000111.

## Pairs

Use the notation of [the area proof](piet-area.md). A pair c=1..4 holds
b=1,2,2,3 bits and its complement c' swaps 1 with 2 and 3 with 4. Then
b ≤ 5/2+(c−c')/2, with equality at 3 and 4 and slack one at 1 and 2.

Store the polarity with D ≤ F+1. Twice the columns is codels plus abandoned
spares plus the last spare, so the codels differ by at most 2, plus the
other polarity's abandoned spares, plus one. Only a pair 1 or 2 abandons a
spare, and it has slack one against the half bit that adds. At least one
such pair exists. The stored pairs therefore hold at most

    5N/2+1+1/2−1/2 = 5T/4+1 bits.

## Stack and coordinates

Above the pairs the stack holds their count, n bits, and the row number.
Before the last doubling the number has n−2 bits beside the literal 2,
n in all; after it, n−1 bits beside an input bit. Building the count by
doubling and squaring stays below, as does decoding the selected pair. The
peak is 2n.

The direction and chooser never change. The exits lie on the first row, so
the position takes bl(width−1)+1 bits; the halted flag, input cursor and read
counter take 1+bl(2n−1)+bl(n). With the widest strip this gives

    5T/4+2n+3+bl(7T/8+P+4n+1)+bl(2n−1)+bl(n).

The area witness attains it at n=4..10.

## Other layouts

Products, majority counts and constants hold O(log n) stack bits. A
projection lowers the pair and operand ceilings, and an ignored read adds
one bit. The shared route's peak is measured as W.
