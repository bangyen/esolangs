# 3x worst-case source size

With $T=2^n$ rows the maximum is 24 characters at one input, 40 at two,
and $2T+11n+11$ at every $n\ge3$.

## Lookup size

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
one and three ones respectively, giving the two small maxima.

## Attainment

For $n\ge3$, form four quarters $ABBA$. Take $A$ from the repeated word
1110100 and complement it to get $B$, then set the first bit of $B$.
Exactly $T/2+2$ entries are ones. The witness tests run the generator
through $n=10$, including the small witnesses 10 and 1110. For $n\ge10$
the following argument also covers the competing plain and shared trees.

Let the quarter length be $L=T/4$. The period has seven distinct rotations,
with four mismatches per period between any two. Its rotations have
distinct four-bit prefixes. A rotation and a complemented rotation differ
at least once per period (their weights differ). A lower input whose
weight is at least eight changes a bit in $A$ because the halves of a
corresponding aligned span start at different phases. For weights one,
two and four, compare positions across successive aligned spans in $A$:
their start phases run through all seven rotations. The two high inputs
exchange distinct quarters. Thus all inputs are essential.

For an aligned proper subblock of size $r\ge16$ let $J=L/r\ge2$. A
quarter visits each phase at most $\lceil J/7\rceil$ times. Two periods
separate even the damaged complement from $A$. The damaged block also
differs from every ordinary complement block, by the rotation distances.
So a type occurs at most $2\lceil J/7\rceil\le J$ times in the four
quarters. For $r=4,8$, the distinct four-bit prefixes give at most
$4\lceil J/7\rceil+2\le J$ copies including both damaged blocks
($J\ge32$). If a type has $u\ge2$ uses, $(u-1)r<L$.
Its sharing score $7(u-1)r-10u-80$ is below the score for either
quarter with two uses. The two half-tables are distinct. The tree
therefore shares exactly the quarters, covering every smaller candidate.

Both tree variants emit at least one complete $A$ and $B$. Inside either,
every span above eight rows has unequal, nonconstant halves: a half of
length at least eight contains a full period, and the single changed
bit cannot erase four mismatches. Such a span cannot be an input column
(the high column has constant halves, the others have equal halves).
Each split above the octets costs at least four characters for the key
and guard. Even pricing every variable key at one character and allowing
every incoming stack top and result state, seven successive octets cost
at least 243 characters in $A$ and 294 in the unmodified complement.
The finite calculation in `test_witness_octet_price_floors` also bounds
the loss for the single damaged octet by 56.

Put $j=L/8=T/32$. The two bodies alone cost at least
$537\lfloor j/7\rfloor-56+8(j-1)$. Replacing the floor by $(j-6)/7$
still exceeds $2T+11n+11$ at $n=10$. Each doubling of $j$ increases the
margin by $(537/7+8-64)j-11>0$. The generator thus emits the attaining
lookup at every larger arity.
