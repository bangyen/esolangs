# Turing Code packed source size

For a table with `m` essential inputs, let `d` be the greatest depth with
`2^d + d ≤ m`, taking zero if no positive depth fits. The race visits depths
0 through `d`. At depth `j` there are `N = 2^(m−j)` tape cells and at most
`q = 2^(2^j)` distinct blocks. Write `P(m,j)` for the price of complete
dictionaries with each top block used equally often, excluding the header.
The worst body size is `U(m) = min(P(m,j) for j = 0..d)`.

**Upper bound.** At positive depth the top names start at 2. Each occurs twice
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

**Attainment.** For `m ≥ 3`, put `L = 2^d`. Treat a block at depth `d+1` as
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

**Projection.** The header and skip overhead are `36 + 2n + 2(n−m) + 51[m<n]`.
At each previously compulsory depth, doubling the tape adds at least two
characters. When a depth first becomes compulsory, its alphabet occurs exactly
once per block. The same child-operand count shows its price exceeds the
preceding depth's price at that arity. Thus `U(m+1) ≥ U(m)+2`. Among proper
projections, `m=n−1` attains the largest total. Compare it with `m=n`, using
only the latter for one input. Repeating the witness table realizes the skip.
A constant needs only its input tape, erase rules and optional write, shorter
than the one-essential-input candidate.

## Best-case bounds

The constant-zero table on the all-zero row attains all three minima.
With $b(i)=\max(1,\operatorname{bitlength}(i))$, they are $2n+48$
characters, $n+1$ steps and $n+b(n)+\sum_{i=0}^{n-1}b(i)$ written bits.

The header and two erase rules occupy 49 characters outside the tape
contents. The $n$ one-digit cells and their commas add $2n-1$.
Constant one adds a rule. Every nonconstant layout keeps the same
header length and physical inputs, adds marker and lookup cells, and
its reader and sweep rules alone exceed the two erase rules.

On constant zero, state C erases one cell and moves right per step.
At position $n$ the absent blank rule prints the empty tape. Constant
one reaches the same position before writing its answer. Every packed
or unpacked lookup reaches the end marker beyond all physical inputs
and finally prints. Starting at zero and moving at most one position
per rule therefore costs at least $n$ steps before the print.

On every run the tape changes, charging its initial cells. The $i$th
input (zero-based) starts at position at least $i$ and has value 1 or 2,
so costs at least $b(i)+1$ bits. The head reaches at least $n$, costing
another $b(n)$ bits. With all input cells set to 1 the zero witness
attains both floors: erasure only shrinks the tape, the head stops at
$n$, and the unchanged state contributes no written bits.
