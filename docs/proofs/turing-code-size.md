# Turing Code source size at 43 through 76 inputs

Write T=2ⁿ and C=T/64. First consider 43 through 75 inputs.
The generator tries depth five throughout this range. Completing its dictionaries gives the upper price
`_packed_cost(n, 5)` before the common header. Taking the maximum over
input projections gives this same price plus 36+2n at every stated arity.

**Witness.** Give byte blocks ranks 0 through 255 in lexicographic order.
At depth four list all ordered byte pairs, starting with all diagonals in
rank order. Put remaining pairs with both ranks at least 8 last. There
are 248·247 such pairs, so every rank from 8974 onward has two children
whose depth-three tape codes each cost at least two digits.

At depth five list every ordered pair of depth-four ranks. Start with
all diagonals to fix first-appearance order. Among the remaining pairs
put last those with both ranks at least 8974 and at least one at least
9998. There are G=55538 five-digit ranks and 1024 eligible four-digit
ranks. This last group has L=G(G−1)+M members, where M=2·1024·G counts
the mixed pairs. All L names have ten digits at depth five.

After this complete prefix, pair the last L ranks by cycling through
every starting position at offsets 2,3,…,L−1. Use at most
A=2⌊L(L−2)/2⌋ pairs. From 70 inputs also cap A at C/16. If more entries are needed, use
the upper half of these pairs, dropping any codes below the widest
decimal width, and apply the same offset rule to this suffix. Truncate to T/32 tape entries. The suffix
uses the widest depth-six codes. The construction realizes the
depth-five price because each name occurs once before the repeats
and all repeats have maximum width. Every high input matters within
the full dictionary; a singly occurring prefix word distinguishes
each remaining input.

**Shallower depths.** Through depth two the tape alone costs at least
T/2. At depth three the complete prefix exposes all byte ranks equally,
and every repeated byte uses at least two digits. The tape costs at least
3T/8. At depth four a five-digit entry plus comma costs six. The initial
prefix loses D=2·65536·11102 digits relative to that price: each old
rank occurs 2·65536 times and its alphabet's total digit deficit is
9998+998+98+8. Each mixed pair in the suffix loses one more digit.
Write P=C−2³¹ and Q=min(P,A). Each group of L first-pass pairs is a
permutation of the L names on each side, costing at most 2M missing
digits even for a partial group. Later pairs lose at most two each.
Hence depth four costs at least 6T/16−D−2M⌈Q/L⌉−2(P−Q).

**Deeper depths.** When P≤A, the C depth-six names are distinct.
The prefix paired consecutive ranks, and later offsets start at two.
The names average at least ten digits, so their two rules cost at
least 32C characters. This is beyond the last compulsory depth and
exceeds the preceding price, ending the race.

**Stopping after a second offset cycle.** For 70 through 75 inputs the
depth-six dictionary has exactly k=2³¹+A names. At 37 through 42 inputs
the depth-four construction in the ledger uses the same rule with
C=T/32, a prefix of 65536 cells, L=53325 and A additionally capped
at C/8. Its depth-five dictionary has k=32768+A names.

In either case write w for the digits of k+1, S for the sum of the
widths of codes 2 through k+1, and D=wk−S. Each child of a top rule
has code at least k+2 since lower dictionaries follow the top names.
The rules and tape cost at least (12+4w)k+(w+1)C−3D. The test checks
this exceeds the witness. The next packing has b=C/2 distinct names:
the prefix pairs successive codes, and the subsequent offsets start
at two and never exhaust the suffix. Its top rules alone cost at least
(12+2·digits(b+2))b plus twice the sum of the widths of codes 2
through b+1. This exceeds the preceding depth's **upper** price
`_partial_cost`, so the generator stops. This comparison also covers
changes in the child dictionaries when the decoder splits on another bit.

The integer comparisons with the depth-five price are checked at
every arity in the language tests. The witness is indexed by tape
position so either offset regime can be checked without building T rows.

**The transition at 76.** Let B=2³², t=10⁹−2, g=B−t and let k
count distinct depth-six entries. At most g² ordered pairs have only
ten-digit children. The first t/2 pairs have two shorter children,
so beyond g²+t/2 distinct pairs the depth-five price loses another
digit per pair. Reaching that threshold requires all t short names.
At k=13169696378208920301 the depth-five and depth-six prices are
25970702769120239275565 and 25970702769120239275587. At k−1 the
depth-six price is 25970702769120239275495. The shallow price
decreases and the deep price increases, so the first price is an
upper bound before the header.

Use 2048 eligible four-digit depth-four ranks in the depth-five
alphabet instead of 1024. Now all g ten-digit names have children
of at least four digits with at least one five-digit child, and
H=G(G−1) of them have two five-digit children. At depth six list
the t short names in consecutive pairs, then all g wide diagonals.
Add r=k−g²−t/2 mixed pairs, cycling the wide child before advancing
the nine-digit child. Finish with all other wide-wide pairs. This
uses exactly r additional nine-digit occurrences and attains the
depth-five price. The lower dictionaries are complete under the decoder's actual split.
Among the G five-digit depth-four words every possible first eight
bits occurs at least 163 times (enumerating 55538 words in the test).
Their off-diagonal pairs therefore interleave to give every possible
sixteen-bit first half of a ten-digit depth-five word. All wide-wide
pairs in turn give every possible 32-bit first half at depth six.
Together with twenty-digit child names this attains the depth-six price: after the prefix,
repeat only its final k−10¹⁹ entries, all wide-wide.

For W=T/32, depth four costs at least 11W+2gH−7(t+r). Each wide
depth-five word contributes at least eleven including commas, each
of the H dearer words occurs at least 2g times, and a short word
costs at least four. Depth three costs at least 12W−4(t+r), since
a wide word has four byte children of at least two digits.
At depth seven all W/4 entries are distinct. Align the odd prefix
by repeating the first suffix entry, then pair the suffix at
successive offsets starting at two. The initial wrap has offset one.
Each depth-seven definition spells its name twice; the average
width exceeds twenty digits. These rules alone exceed the actual depth-six price, ending the race.
