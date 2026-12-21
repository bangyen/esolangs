# 3x worst-case source size

With $T=2^n$ rows the maximum is 24 characters at one input, 40 at two,
$2T+11n+11$ at three to six, and $5T/4+K$ from seven, $K$ as below.

## Stack lookup

The stack lookup pushes a projected table of $W=2^m$ entries in reverse.
After each read it discards as many entries as that input contributes
to the row index. Each set bit of weight $w\ge2$ costs $11+w/2$ source
characters for its selector, including the read. Weight one costs 10.
An ignored input costs three. The selectors for the essential inputs
therefore cost $11m-2+W/2$. Setup costs six. The table and decoder cost
$W+\min(z+9,o+5)$ for $z$ zeros and $o$ ones. The two encodings tie at
$o=W/2+2$. Each added essential input raises the maximum by more than
the three characters of an ignored read. Constants cost $n+3$. At one
and two essential inputs, the largest possible nonconstant counts are
one and three ones respectively, giving the two small maxima. The other
routes only shorten it.

For three to six inputs, form four quarters $ABBA$. Take $A$ from the
repeated word 1110100 and complement it to get $B$, then set the first bit
of $B$. Exactly $T/2+2$ entries are ones, and the witness tests run the
generator on it.

## Pair lookup

The $T/2$ entries cost one to four characters by the rank of their pair, at
most $5T/4$ together, reached at equal counts. A key costs its length and
five more for each of the four answers that are 1; key 0's late push is
the same nine.
Ties rank by pair, so a ranking out of that order needs unequal counts. Over
all 24 rankings, keys less the characters lost to unequal counts peak at 47:
the pairs 00, 10, 11, 01 with $T/8$ entries each, one more of the first and
one fewer of the last.

Setup is 28 characters and the decoder 10. With $h$ inputs over whole blocks
and $d=n-1-h$ over entries, the blocks' zeros cost $4(2^h-1)$, the block
discards $5(2^h-1)+4h$, and the rest $11d-2+2^{d-1}$, so

$$K=85+9(2^h-1)+4h+11d-2+2^{d-1}.$$

The generator takes the $h$ that minimizes it. Ignoring an input costs three
characters and halves the entries. From $n=7$ this is below the stack
lookup's maximum, so it bounds every table; the witness puts that ranking in
a random order, and tests check through $n=10$ that the other routes are
longer there.
