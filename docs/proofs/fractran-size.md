# FRACTRAN’s worst emitted length

The exact default maxima through four inputs are 14, 40, 74 and 138
characters, by exhaustive generation. From five inputs the maximum is the
full-support packed price $S(n)$. It is 212 at five inputs, 1,761 at ten
and 259,811 at eighteen. [Integer price](../../src/esolangs/languages/fractran/proof_formulas.py)

## Native layout and price

Let $T=2^n$. Start with $u=4$ at five and six inputs and $u=n$ thereafter.
Use $w=u-1$ if $2^u-1$ has more decimal digits than $2^{u-1}$, otherwise
$w=u$. Thus setting the high bit fills the maximum decimal width of a
$w$-bit word. In the shortened case both ends of the new range lie in the
preceding decimal decade, since a factor of four cannot span two powers of ten.

Project ignored inputs to unit factors. For $r$ retained inputs, clamp $w$
to $2^r$. High input primes are converted to powers of 5, and the low input
sets a power of 25 directly. At row $i$ the exponent of 5 is $2w+1+2i$.
The first applicable bank, in descending order of its starting row $a$,
consumes $2(w+a)$ factors of 5 and installs its little-endian word $v$ as
the exponent of 3. The remaining address $2(i-a)+1$ cannot select another
bank. At offset $j$, descending from $w-1$, three fractions test the bit
and address together, clear the address alone, then clear the bit alone.
Exactly one address is consumed. A set bit there leaves 2, otherwise 1.

Price the full header, input conversions and decoder at their emitted
lengths. Add one numerator per bank of length $l$, spelling $3^{2^l-1}$
with unit powers contracted. Bank number $h$ (one-based) adds four
separator and denominator characters plus the decimal width of $2wh$.
Summing the widths at powers of ten gives $S$. Projection truncates the
bank list, shortens its last word, uses smaller input primes and may shorten
the decoder. Each unit placeholder fits its previous slot. The constant
header and clears fit too: pair its first prime with 25 and each later
prime with a packed input prime. The conversions cover their clears and
the decoder covers the first clear. The default takes the shorter source.

## A table attaining the price

Set the high bit of every full word and all bits of the short final word.
To make the diagram expensive, divide the table into aligned blocks of
$s$ rows, with $s$ a power of two. Let $B=T/s$, $q=w/\gcd(w,s)$ and
$k=\lceil\log_2 q\rceil$. In block $j$, store $j\bmod q$ in the first $2k$
positions, doubling each bit. The AND of each pair recovers it even after
the forced high bits, which are at least three positions apart. The residue
determines all forced positions in that block. In the remaining free bits
store $\lfloor j/q\rfloor$. Choose the least $s$ leaving space for both
fields, $\lceil s/w\rceil$ forced positions and one spare. Use the spare
to give the first block odd weight, so every suffix input is essential.
[Witness](../../src/esolangs/languages/fractran/tests/resource_witnesses.py)

The short final word can spoil at most two blocks: the tag capacity gives
$s\ge n-\log_2 s>n/2$ whenever $s<n$, while $w\le n$. All other blocks
decode to distinct indices. At least $B-4$ blocks are globally unique,
including at most two constant blocks. An aligned ancestor containing a
unique block has unequal halves and is unique at its depth. This also
makes every prefix input essential. At each level at most four ancestors
have no unique block. A nonconstant block denotes a distinct diagram
state even if it skips a suffix input. Ancestors test their own, higher
level. There are therefore at least $N=2B-5-4(n+1)$ distinct states.

Each state prime occurs in two denominators and at least one incoming
numerator or the header. A combined small guard has at least its state’s
decimal width. The two spaces and two slashes per state give the lower
bound $4N+3\sum_{i=1}^N\operatorname{digits}(2i+1)$. At $5\le n\le15$,
emitting the tagged tables directly reaches $S$. For $16\le n<256$ this
integer lower bound exceeds $S$ at every arity.
[Finite checks](../../src/esolangs/languages/fractran/tests/test_boolean_fractran.py)

For $n\ge256$, the first power of two at least
$n+2\lceil\log_2 n\rceil+6$ suffices for the tag: it is at most $2.2n$,
hence meets at most three flags, with at most $n$ quotient bits. Thus
$s\le2.2n$ and $N\ge1.99B$. The largest nine tenths of the state ranks
have at least $(n-\log_2(12n))\log_{10}2>0.286n$ decimal digits.
Their three appearances alone cost more than $0.69T$. The packed banks
cost at most $(T/w+1)(0.302w+0.302(n+2)+8)$: the largest denominator
exponent is below $4T$. The header, conversions and decoder cost less than
$10n^2$ (successive primes at most double). Since $w\ge n-1$, the total
is below $0.65T$. The diagram therefore cannot undercut the tagged lookup.

## Commands and written bits

At packed row $i=a+j$, the high-input conversions cost
$\operatorname{popcount}(i\mathbin{\gg}1)$. Add one bank selection, one halt,
one clear per set bit of its word and one extra address clear if bit $j$ is
zero. Maximizing over rows gives the exact command peak for that source.
A diagram consumes at most one command per input plus the halt. Constants
attain this at the all-ones input.

Before bank selection, all-ones inputs maximize both the remaining input
factors and the address exponent after each conversion prefix. Within a
bank the largest address is its last one. Clearing a bit only shrinks its
exponent. Installing the answer factor costs three bits and removes an
address factor costing at least four. The workspace maximum therefore
comes from a conversion prefix or bank entry, plus the final print flag.
For a default diagram the root has the largest state prime and all input
primes coexist with it initially. A constant starts with its inputs and
the optional factor of 2. These maxima use the native prime-exponent map.

## Best-case bounds

Let $D_n$ sum the decimal digit counts of the first $n$ primes.
The shortest source has $6n-1+2D_n$ characters through nine inputs
and $4n+46$ thereafter. At every arity the fewest steps and least
workspace are one step and one written bit.

Constant zero uses the first $n$ primes in both its initial product and
its clears. Counting separators gives $C_n=6n-1+2D_n$. Constant one
adds a root and shifts to larger primes. A diagram also shifts the
input primes and adds a root. For each input it emits either a clear or
the one-edge fraction of a node at that depth. Its denominator includes
the input prime, so the fraction and separator occupy at least as many
characters as the corresponding constant clear. Distinct depths charge
distinct fractions.

From five inputs the negation of the last input admits a packed layout
of width two. Its header is a three-character root, $n$ four-character
slots and one extra digit for base 25. Its single bank fraction
`3/5^4` and six decoder fractions occupy another 42 characters with
separators. Any packed layout has width at least two, the same minimum
header cost and at least one bank fraction with a one-character numerator
and a denominator of length at least three. Its decoder includes the
same two lowest offsets. Thus the packed minimum is $4n+46$ before the
race with the diagram. Through nine inputs $C_n$ is smaller; at ten it
is 91 against 86 and subsequently grows by at least eight per input.
The generator's shorter-source choice therefore attains both ranges.

On the all-zero row the constant-zero product starts at one. No clear
applies, so its only step prints one. Only the printed flag changes,
costing one bit. Every complete run executes the print step and sets
that flag.
