# Turing Code worst-case packed source size

For a table with `m` essential inputs, let `d` be the greatest depth with
`2^d + d ≤ m`, taking zero if no positive depth fits. The race visits depths
0 through `d`. At depth `j` there are `N = 2^(m−j)` tape cells and at most
`q = 2^(2^j)` distinct blocks. Write `P(m,j)` for the price of complete
dictionaries with each top block used equally often, excluding the header.
The worst body size is `U(m) = min(P(m,j) for j = 0..d)`.

## Upper bound

At positive depth the top names start at 2. Each occurs twice
in the rules. Assigning shorter decimal names to more frequent blocks minimizes
tape length. Append missing blocks with frequency zero. The frequencies
decrease and the widths increase, so their dot product is at most their
average over all permutations, `(N/q) × sum(widths)`. Uniform frequencies
give equality. Add one comma per cell. At depth zero both row names have one
digit and the body costs `265 + 2N`.

Complete each lower dictionary by appending missing blocks at that level.
Existing names can only widen. A complete level contains every ordered pair
of children, so every child name occurs equally often in its parents' rules.
The back sweep names each lower block twice. Thus the completed rule price
is independent of label order. The function `_packed_cost` sums these fields.
The generator retains the encounter-order stopping price, so shortening
labels preserves every previously visited packing depth.

## Attainment

For `m ≥ 3`, put `L = 2^d`. Treat a block at depth `d+1` as
four quarters of length `L/2`. Splitting it into the preceding tape cells
and splitting it into its two decoder children cut this square in the two
different directions. Both cuts must give a uniform depth-`d` alphabet.

For each even-parity word `(X,Y)` of length `L`, form the square
`[X,Y; Y,X⊕e]`, where `e` flips one fixed bit. Its first row runs through
every even word and its second through every odd word. Its columns do the
same. This gives an affine family of dimension `L−1`. Extend it with
independent translations of the bottom row by even words (another `L−1`
directions), then by flipping the same bit in both rows (one direction).
The bottom-row translations preserve the row parity split and change both
column parities together, since their two quarters have equal parity.
The last direction flips both row parities and leaves both column parities
unchanged. Thus each translated copy still balances both cuts.

Take the first `m−d−1` directions as in `_balanced`. This number lies between
`L−1` and `2L−1`, so the tape has exactly the required number of distinct
depth-`d+1` blocks. Every block-position bit matters by distinctness.
The initial square contains a single set bit, so every position bit within
a block matters too. Splitting the uniform depth-`d` tape repeatedly gives
uniform tapes at all shallower depths, attaining every compulsory price.

At depth `d+1` each new top block occurs once. Its two rules write two child
names. Together those operands contain the entire old tape multiset, shifted
to codes at least as wide in total. All old dictionary rules remain, with
the same or greater total width. The new rule punctuation alone pays more
than the lost commas. This depth is strictly longer in either numbering, so
the race stops. For one and two essential inputs, the tables `01` and `0110`
attain the unpacked price and stop at the first comparison.

## Projection

The header and skip overhead are `36 + 2n + 2(n−m) + 51[m<n]`.
At each previously compulsory depth, doubling the tape adds at least two
characters. When a depth first becomes compulsory, its alphabet occurs exactly
once per block. The same child-operand count shows its price exceeds the
preceding depth's price at that arity. Thus `U(m+1) ≥ U(m)+2`. Among proper
projections, `m=n−1` attains the largest total. Compare it with `m=n`, using
only the latter for one input. Repeating the witness table realizes the skip.
A constant needs only its input tape, erase rules and optional write, shorter
than the one-essential-input candidate.

From sixteen inputs the race starts at depth `bl(n // 2) − 1`, skipping the
shallower packings, so a projection pays the least price from that depth on
and can pass `U(m)`: 2,362 characters against 1,462 at `m=10`, `n=16`, and
21,730 against 21,292 at `m=15`. The comparison above then holds by
emission only: on the balanced witnesses at `n=16, 17, 18` every projection
stays below the full-support program (21,730, 36,420 and 65,798 against
36,365, 65,743 and 124,497).
