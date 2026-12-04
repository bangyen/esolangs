# Algebraic Programming Language best-case bounds

Constant zero on the all-zero row attains the shortest source, $2n+1$
characters, and the fastest execution, $2n+3$ commands. Its one line
joins the $n$ input names and a final zero with AND. Evaluation starts
the line, descends through all $n$ left operands, resolves the first
variable, short-circuits each AND and finishes the frame.

Every diagram retains this entire reads prefix, including when repeated
groups become definitions. The descent to the first variable is mandatory
on every row, and each AND must resume at least once. Constant one also
retains the prefix.

A mask lookup with $m$ essential lookup inputs (or $m=n$ for the full
layout) has $n-m$ ignored-variable ANDs and $k$ low inputs in its Horner
index. Each of the $m-k$ high levels emits a variable and an AND, and
the index spells all $k$ low variables separated by arithmetic, inside
the extractor call. Counting these tokens, the ignored-variable pairs
and the call punctuation gives at least $2n+1$ characters. At runtime
each ignored AND and each high-level guard enters and resumes a binary
operator. At least one mask path reaches full depth since both branches
are positive masks. The index evaluates $k$ variables and at least $k-1$
additions. The exponentiation, line start and frame completion already
supply the remaining steps for the $2n+3$ floor.

Let $b$ denote bit length. Through 20 inputs the minimum workspace is
$$9n+b(2n-1)+7+\sum_{j=1}^n b(2j).$$
The same formula is an attained upper bound at every admitted arity.
Every run binds the $n$ one-letter globals to one-bit values, consuming
$9n$ bits and advancing the input cursor to $2n-1$. Constant zero
charges one bit for the line cursor and five fixed bits in the printing
frame. Postorder numbering places the first variable at zero and the
successive ANDs at $2,4,\ldots,2n$. The initial descent holds all these
locations simultaneously. Resolving the first variable replaces its
one-bit location by a one-bit result; unwinding then shortens the stack.
Every diagram makes the same descent: the prefix is the leftmost subtree
in the printing frame and its locations are numbered first. Through four
inputs there is no mask lookup.

Every lookup selects a positive mask $x\ge 2^{16}$ and calls the same
extractor with $y\ge1$. Just after resolving the first x in
`(x%(2*y)-x%y)&1`, the callee holds x in its locals, its value field
and the pending remainder instruction. Its two local names cost 16 bits
and y costs at least one. The pending node locations are 8, 6 and 4
in postorder, charging ten bits. The function site, statement index,
returned flag and printing flag cost at least four more. Including the
caller's five fixed bits gives at least $3b(x)+36\ge87$ frame bits.
Installing F and starting the final line costs at least two line-cursor
bits. The constant's frame and line charge increases with $n$ and
reaches 89 at $n=18$, proving the stated finite range.

The workspace minimum grows as $\Theta(n\log(n+1))$. For a lookup on
$m$ inputs let $k=\lfloor\log_2(4m)\rfloor$. Evaluating the ignored
prefix holds $n-m$ nested AND locations. On the descent to the selected
mask, one OR per high input is pending, giving $m-k$ nested locations.
Within either chain the locations are distinct because no finite syntax
tree equals a proper subtree. The longer chain has length at least
$(n-k)/2$, and $d$ distinct location indices cost $\Omega(d\log(d+1))$
bits together. The constant upper bound has the matching growth.

At 19 through 26 inputs every lookup needs at least 102 bits for
the frames and line cursor combined. For $m\ge8$ the mask offset
is at least $2^{32}$, so the preceding extractor floor suffices.
For $5\le m\le7$ the decimal offset is 131,072, hence $b(x)\ge18$.
On the descent into the literal 2 of the first remainder's divisor,
x is still the frame value, a local, and the saved left operand.
The pending locations are now 8, 6, 4, 3 and 1, costing 13 bits.
With the local names, y and four fixed bits the callee costs at least
$3\cdot18+16+1+13+4=88$ bits.

These small lookups require an ignored-input prefix. The printing
frame retains the outer OR and its evaluated zero while F runs. The
OR's postorder index is at least 32: its children contain the zero,
$n-m$ distinct ignored names and as many distinct AND nodes, the
$m$ retained names and the call. These are distinct even under
structural interning. The caller thus costs at least $5+6+1=12$
bits, in addition to the callee and two line-cursor bits.

The constant's frame and line costs at 19 and 20 inputs are 95 and
101 bits. From 21 through 24 they exceed 102. There the projected
table `01001111000110001000010001100010` repeated $2^{n-5}$ times
attains the lookup floor on row zero. The emitted programs use 100
frame bits and two line-cursor bits throughout. Including globals and
the input cursor, the exact minima at 19 through 24 inputs are 272,
287, 297, 306, 315 and 324 bits respectively.

At 25 inputs the minimum is 333 bits. Repeating the six-input table
`629fd82c629f629f` (hexadecimal, most significant bit first) attains
the same 102-bit lookup floor on row zero.

At 26 inputs the minimum is 343 bits. For $m\le6$ a projected lookup
descends at least 20 ignored ANDs, at locations $2,4,\ldots,40$. Those
locations alone cost 94 bits, in addition to the outer OR, the initial
zero, the frame fields and line cursor. For $m\ge8$ the larger mask
already suffices. When $m=7$, the outer OR's location needs seven bits.
Count its structurally distinct descendants before it in postorder:

* The 19 ignored names, their ANDs and zero contribute 39.
* The index and exponent contribute 12: four low names, three products,
  three additions, the literal two and the power.
* The selector contributes at least three high names, three ANDs,
  four ORs and two mask literals. Each level has its own guard name.
  The first high input is essential, so its two children have distinct
  OR expressions at the second level.
* The extractor call contributes one.

These total at least 64, adding one bit to the previous floor. The
seven-input table `06671c801c801c80a3b1a3b1bdd6a3b1` repeated across
the other inputs attains it on row zero. The globals, line, frames and
input cursor cost 234, 2, 101 and 6 bits.

For $27\le n\le33$ the same seven-input table on the final seven
variables attains
$$9n+b(2n-1)+15+\sum_{j=1}^{n-7}b(2j).$$
The exact minima are 358, 373, 388, 403, 418, 433 and 449 bits.

For $m=7$, the root OR still needs at least seven bits. Descending to
the zero at the bottom of the ignored prefix holds that OR, the
$n-7$ ANDs at locations $2j$, the one-bit zero location and the
five fixed frame bits. The line cursor adds two. For $m=5,6$ the
OR could save one bit, but at least one extra AND more than covers it.
A diagram's mandatory descent through all $n$ ANDs also exceeds this
floor. For $8\le m\le15$ the mask has at least 33 bits. The extractor
descent through locations 8, 6, 4, 3 and 1 costs at least
$3\cdot33+34=133$ bits in the callee alone. The projected caller costs
at least twelve (its root location exceeds 31), with two more for
the line. This exceeds even the 145-bit frame and line floor at 33.
For $m\ge16$ the mask alone has at least 65 bits and occurs three times.

To generate the witnesses without expanding repeated truth-table
blocks, discard the identical leading halves in the ordered diagram.
The reduced seven-input diagram candidate has 239 characters.
Renaming seven variables preserves its length and its repeated groups;
each extra ignored variable adds two characters to its read prefix.
The projected lookup has 132 characters before its ignored prefix
of length $2(n-7)+2$, so wins this comparison throughout. The full
lookup has at least $2^{n-\lfloor\log_2(4n)\rfloor}$ mask literals
and is longer still. Rendering that winning projected lookup and
executing row zero yields frame peaks from 107 through 143 in
increments of six.

For $34\le n\le38$ the exact minimum is $9n+b(2n-1)+151$ bits.
A diagram or a lookup with at most seven retained inputs already
uses at least 151 frame and line bits on the initial descent: at 34
inputs the preceding seven-input floor reaches 151, and every further
ignored AND increases it.

For $8\le m\le12$ the decimal mask offset is $3\cdot2^{32}$.
The extractor therefore costs at least $3\cdot34+34=136$ frame bits.
The projected caller's root location needs at least seven bits:
its descendants include the $2(n-m)+1$ ignored-prefix nodes, the $m$
retained names, four index additions, four products, the power, the
literal two and the call. The caller thus costs at least thirteen bits,
and the line cursor costs two. For $13\le m\le15$ the packed mask
can save three bits across the three copies of x. Its forty digit
definitions precede F, raising F's site alone from one bit to six.
The caller's root still needs seven bits by the same descendant count.
For $m\ge16$, the three copies of the mask already exceed 151 bits.

A ten-input table attains the floor on row zero at 34 through 37 inputs.
Take the 32-bit blocks `2265b1f5`, `91b7584a`, `d8f16adf` in hex
(most significant bit first), numbered from zero. Concatenate them
in the order `01011121001011202112020100022012` and ignore the
leading $n-10$ inputs. Before padding, the ordered diagram has 574
characters and the lookup has 562; the lookup still wins after
adding the ignored prefix as above. Each execution peaks at 149
frame bits. Including the line, globals and input cursor gives
464, 473, 482 and 491 bits.

At 38 inputs the minimum is 500 bits. Use the final eleven variables.
In the reduced table, take these twelve 32-bit blocks in order, most
significant bit first, then repeat the first block 52 times:

```
d82c07cd 629f6fbe c2094cac e3e70682 6baa9455 0a5d2f34
42485e3a f728b4fa 82e2e662 7c65c1e5 67a9c378 eb1167b3
```

All eleven variables are essential. The reduced ordered diagram has
1,101 characters and the lookup has 1,074. Padding with 27 ignored
inputs adds 54 characters to the diagram and 56 to the lookup, which
therefore wins. On row zero the generated lookup uses 342 global,
149 frame, two line-cursor and seven input-cursor bits. The minima at 39–54 inputs are proved below.

At 39 inputs the initial bounds are 509 and 510 bits inclusive.
The preceding lower-bound argument still applies: the ignored prefix
grows for fixed retained arity, and the extractor costs are unchanged.
For the upper bound use the final twelve variables, concatenate the
following 32-bit blocks, then append 98 copies of the first block and the first four blocks in order:

```
d82c07cd 629f6fbe c2094cac e3e70682 6baa9455 0a5d2f34
42485e3a f728b4fa 82e2e662 7c65c1e5 67a9c378 eb1167b3
c8a70639 d4713d60 4da5e709 f7c1bd87 7a024204 5ba91faf
9558867f e443df78 e87a1613 37ebdcd9 81332876 23a7711a
48268673 23c6612f
```

The padded diagram has 2,369 characters and the projected lookup has
2,154. On row zero the lookup returns one and uses 351 global, 150
frame, two line-cursor and seven input-cursor bits.

For $40\le n\le54$, write $S(d)=\sum_{j=1}^d b(2j)$. After subtracting
the fixed $9n+b(2n-1)$ bits, the minimum lies between
$$\min(15+S(n-12),\max(214,19+S(n-15)),236)\quad\text{and}\quad16+S(n-12).$$

For $13\le m\le15$ the initial descent holds five fixed frame bits,
the seven-bit-or-longer root location, the ignored ANDs and the literal
zero location. The packed definitions raise the line cursor to at least
six bits. Together these cost at least $19+S(n-15)$. For $m\le12$
the seven-bit root, five fixed bits, zero location and two line bits
give at least $15+S(n-12)$.
The diagram's descent through all $n$ ANDs also exceeds this floor.
For $m\ge16$ the callee costs at least $3\cdot65+34$, the caller at
least five bits and the line cursor at least two.

For the packed digits ($13\le m\le15$), consider the last operation
$x\cdot40+j$ that constructs the selected mask. The mask is at least
$2^{32}$ and $0\le j<40$, so $x$ has at least 27 bits and $40x$ at
least 32. Immediately after multiplication the suspended caller's value
and the callee's local both hold $x$. The callee's value and pending
addition both hold $40x$. These four copies cost at least 118 bits.
The callee also needs eight bits for the local name, four for its site,
statement and flags together, and three for the addition location
(the product, its operands and the digit literal precede it; even digit
zero is distinct from 40 and the variable). In the caller, four fixed
bits, the outer OR with its saved zero, and the pending F location cost
at least 19 bits: both locations follow at least 64 distinct nodes as
in the extractor argument above. Each of at least eight selector ORs
follows the ignored prefix and needs six location bits. Each also has
a saved zero or a pending AND with its saved guard. Including six line
bits yields $118+8+4+3+19+8\cdot7+6=214$.

The same twelve-variable table wins the size comparison at every
arity in this range: each extra ignored input adds two characters
to both candidates. Executing row zero at all fifteen arities gives
$14+S(n-12)$ frame bits and two line-cursor bits. The frame peak is
the descent through the ignored ANDs with five fixed bits, the
eight-bit outer OR location and the one-bit literal zero location.
Thus the lower and upper bounds differ by one bit at 40 through 48 inputs.

For $49\le n\le54$, replace the packed term in the lower bound by
$$\min_{13\le m\le15}\max(19+S(n-m),224+8(m-13)).$$
Sample the next instruction, the descent to the digit literal. Its
location 3 adds two bits while both copies of the product remain live.
Every selector OR now follows at least 69 ignored-prefix nodes, so
its location costs at least seven bits. There are $m-5$ levels, each
also holding a guard or a saved zero. This adds at least eight bits
to the preceding 214-bit floor, plus eight per level beyond eight.
Thus the one-bit interval extends through 50 inputs, where it is
681 to 682 bits.

At 51 through 54 inputs the minimum lies in the intervals
697–698, 713–714, 724–730 and 737–746 bits, respectively.
The forty packed digit definitions precede both F and the final
printing line. The printing frame stores its definition site throughout
evaluation, which raises its fixed cost by five bits. This adds five to
both terms inside the packed maximum. Digit evaluation raises the floor by two
more bits: if $40x\ge2^{32}$, both copies
of the product need 33 bits. Otherwise $40x=2^{32}-16$, so $j\ge16$
and the callee's definition site costs at least five bits.

For $16\le m\le31$ the extractor floor of 229 bits is accompanied by
the projected caller's five fixed bits, its pending outer OR and the
saved zero. The OR follows all $n$ names and at least twenty ignored ANDs, hence
needs at least seven bits. The line cursor costs at least two more,
giving 244 bits. For $m\ge32$ even one mask has at least 129 bits
and the extractor holds three copies.

At 53 and 54 inputs the intervals tighten to 725–730 and 741–744
bits. For $14\le m\le15$, the F location follows $2(n-m)+1$
ignored-prefix nodes, $m$ retained names, ten index and exponent nodes,
at least $2(m-5)$ selector ANDs and ORs, and seven nested digit calls.
These are structurally distinct, giving at least $2n+m+8\ge128$
predecessors. Both F and the outer OR need eight bits, raising the
packed prefix floor by one and the packed digit floor by two. For
$16\le m\le31$ the layout uses thirteen base-40 digits per mask.
Its six-bit line cursor alone raises the 244-bit floor to 248.

For the 54-input witness use the final fourteen variables. Start with
512 copies of the 32-bit block obtained by reversing the bits of
0x00000018. Replace blocks 256 through 363 (zero-based) by the first
108 words from Python's `random.Random(0).getrandbits(32)` stream,
most significant bit first. The padded diagram measures 7,466
characters and the projected lookup 7,218. On row zero it returns
zero and uses 486 global, six line-cursor, 245 frame and seven
input-cursor bits.

Among diagrams and lookups with at most twelve retained inputs, the
exact minima at 53 and 54 inputs are 730 and 746 bits. For $m<12$
the extra ignored AND already covers the one-bit gap. For $m=12$,
the seven high selector levels contribute at least seven distinct ANDs
and thirteen ORs. The top level has one OR. Each subsequent level has
at least two structurally distinct ORs: the preceding selector is
essential, so some occurrence has unequal children. Distinct levels
have distinct guard names. At least two mask literals occur as well.
Together with the $2(n-12)+1$ prefix nodes, twelve names and eleven
index, exponent and call nodes, the outer OR has at least 128
predecessors at $n=53$. Its eight-bit location gives the attained
$16+S(n-12)$ frame and line charge at both arities.

Consequently only a fourteen-input lookup can improve on 730 bits at
53 inputs. At 54 inputs only fourteen- and fifteen-input lookups can
reach 744 bits. For these comparisons the thirteen-input prefix alone
costs at least $24+S(n-13)$. At $m\ge16$ the packed printing-frame
site adds five more bits to the 248-bit floor for $m\le31$, and the
three-mask-copy floor applies above 31.

At 51 and 52 inputs only a twelve-variable lookup can save the last
bit. For fewer retained inputs an extra ignored AND covers that bit.
For thirteen retained inputs the prefix costs at least $24+S(n-13)$;
for fourteen or fifteen the digit floor is at least $224+8(m-13)+7$.
The larger-mask extractor floor also suffices. In the twelve-variable
lookup let $D$ count distinct mask literals. The outer OR index is at
least $2(n-12)+1+12+11+7+13+D$, by the distinct-node count above.
To stay below index 128 therefore requires $D\le5$ at 51 inputs and
$D\le3$ at 52. At 52 inputs with three masks, all seven selector
levels have exactly one distinct AND each. Thus setting any high
selector bit to one chooses the same child regardless of the preceding
selector bits at that level. The 26-mask witness instead has exact
workspace 698 and 714 bits in the two cases.

In the three-mask case at 52 inputs there are exactly 32 possible
high-selector patterns up to mask renaming. With one common one-child
per level, the mask depends only on the last high bit set, or on a
default mask when all seven bits are zero. Label the default $A$ and
the first bit's mask $B$; essentiality makes them distinct. Before each
later bit, every mask already seen gives a distinct residual selector:
zeroing the remaining bits recovers that mask. The thirteen-OR budget
allows only two residuals at each of these six levels. Thus the next
five bits each select $A$ or $B$, and only the seventh can introduce
$C$. Conversely every one of the $2^5$ choices has thirteen selector
ORs and seven ANDs, and every high bit is essential. The diagram must
still lose the size comparison for such a lookup to be emitted.

With two masks at 52 inputs the index budget permits one extra AND or
OR. Every nonroot level still has exactly two distinct selector ORs.
Indeed, an extra OR would require a common one-child at every level.
Then two residual selectors differ only if their all-zero suffixes
select different masks, since any later set bit erases the difference.
There are only two masks.

Count the patterns from the masks upward. Given two distinct children
$A,B$, the two selectors at the next level are an unordered pair from
$AA,AB,BA,BB$ (zero-child first). Exclude $\{AA,BB\}$ because the
bit would be inessential. Of the five remaining pairs, two share their
one-child; the other three cost the extra AND. Each uses both children.
Across six levels this gives $2^6+6\cdot3\cdot2^5=640$ patterns:
ordering the two children of the root doubles the count, and exchanging
mask labels halves it. Each table recovers its residual pairs by
splitting at each bit, so the count has no duplicates. Together with
the three-mask case, only 672 high-selector patterns can contend for
713 bits, up to renaming masks.

For either mask count, nonconstant masks with no complementary pair
cannot win this comparison.
No high residual is constant, and no pair of high residuals are
complements: fixing the high suffix would give constant or complementary
low masks. After equal-child reductions each surviving high node is
therefore an ordinary two-child mux. There are at most thirteen, each
with at most nine punctuation and guard characters. Both children are
emitted tight, so every nonroot high mux is a parenthesized group.

For each low mask in tight context, mark its first parenthesized group,
if any. Outside it there are at most 20 characters: an unwrapped
one-constant AND adds at most three per level and recurses tight; an
OR wraps, a literal terminates, and an arithmetic twin starts with a
group and ends in `%2`. A leading negation costs one character.
The whole low expression costs at most 212: a literal costs at most
two and each binary level adds at most twelve to its two children.
There are at most fifteen groups per mask. At depth two an arithmetic
twin has a literal child and adds only one group. At greater depth
an ordinary mux adds one group and two children, while a twin adds
at most two groups and one child. Thus the bounds at depths two
through five are 1, 3, 7 and 15. Hence
all shared names have width at most two and calls cost at most four.

To bound the actual shared spelling, temporarily give each high group
and each marked low group a name if the emitter left it inline.
Proceed from parents to children. With $c$ surviving copies of a
raw group of length $s$, writing those copies inline exceeds the cost
of one body plus $c$ calls of the emitter's width by at most six:
this is precisely its failed naming inequality, and earlier temporary
substitutions only decrease $c$. The rendered group is no longer than
$s$ because every original substitution replaces a longer group.
Thus for each of these groups allow one body, calls at its uses,
and six extra characters (also sufficient for a real definition).
The root needs only its body. Inline the remaining real definitions
for the purpose of bounding this normalized spelling. Each can cost
at most twelve more characters than inlining: a definition header and
one call suffice for the excess, since its parenthesized rendered body
is at least as long as a call. This holds even after inner substitutions,
each of which leaves a call. There are at most 45 such definitions.

Including at most 125 characters for the reads and NOT prefixes, the
total is bounded by
$125+13(9+6)+26(20+4)+3(212+6)+45\cdot12=2138$ characters.
The 26 edges allow a low shell and a call even on high-to-high edges.
The projected lookup costs 2180 characters. Thus every contender
at 52 inputs must contain a constant mask or a complementary pair.

A zero mask also loses if no two masks are complements. The all-one
mask is then absent. Fixing a high suffix again rules out complementary
residuals; the only constant high residual is zero. A surviving high
node therefore either branches on two nonconstant children or emits
one AND guard of at most three characters and continues tight.
Let $B$ and $U$ count the distinct branching and one-guard nodes.
Then $B+U\le13$. Normalize the branching groups as above. Each of
their $2B$ outgoing edges, and the entry to the root, crosses at most
$U$ guards before reaching another branch or a low mask. The guards
cost at most $3(2B+1)U\le273$ characters in total. They introduce
no groups, and at most two nonconstant low masks remain. The same
accounting now gives
$125+13(9+6)+27(20+4)+273+2(212+6)+30\cdot12=2037$ characters,
below 2180. Thus a remaining contender has an all-one mask or a
complementary pair.

A complementary pair with no constant mask also loses. The low masks
use at most two diagram nodes up to complementation: equal halves
collapse, and complementary child pairs intern as opposite signs of
one node. Every high residual is nonconstant. Its surviving node is
an ordinary mux or an arithmetic twin. Below the root an ordinary mux
is always grouped: an AND operand is tight, and the twin explicitly
groups its positive ordinary operand under addition. Negation already
groups the mux. A twin has one parenthesized sum and a trailing `%2`.
Mark these high groups. There are at most thirteen: a mux has the
same group in either sign, and the two sums of a twin represent its
two different residuals. Allow twelve characters per high body and
three per edge for a sign or remainder.

A five-input low expression now costs at most 143 characters. At two
inputs distinct nonconstant children are complementary literals, so
even the signed twin costs at most ten characters. At each further
level a two-child mux adds at most nine characters; a unary or twin
adds at most twelve to one child. This gives 29, 67 and 143.
For each low node, mark the first group in each spelling as before,
including grouping supplied by a high twin. At most two distinct
groups are marked per node: an AND can occur flat or grouped, an OR
or ordinary mux is grouped at the boundary, and a twin has two sum
spellings. A literal needs none. The low node's children are emitted
identically in either sign and boundary context; only its outer
group changes. Thus eighteen groups per node cover the previous
fifteen-group bound and all outer variants. Each marked body fits in
143 characters: external grouping of a flat AND costs two but the
unary root uses at most five characters plus its four-input child.

With at most four marked low bodies and 36 low definitions, the
shared spelling costs at most
$125+13(12+6)+26(20+4+3)+4(143+6)+36\cdot12=2089$ characters.
Together the exclusions require a constant mask in every 713-bit
contender. If the all-one mask is absent, the other two masks must
be nonconstant complements.

At 52 inputs the exact minimum is **714 bits**. First consider three
masks. Group the seventh selector with the five low inputs. The two
six-input functions then select $A,C$ and $B,C$, respectively. Both
are nonconstant because their two masks differ. They cannot be
complements because both select $C$ when the seventh bit is one.
Apply the ordinary-mux count above to the first six selectors: there
are at most eleven muxes and 22 edges. A six-input expression costs
at most $2\cdot143+9=295$ characters and has at most 31 groups by
the same recurrences. Its tight spelling still has at most twenty
characters outside its first group: at most five unwrapped unary
guards precede a literal, negation or grouped expression with a
possible `%2` suffix. The upper bound is therefore
$125+11(9+6)+22(20+4)+2(295+6)+62\cdot12=2164$, below 2180.

Only the two-mask case with an all-one mask remains. The other mask
$M$ is nonconstant because the five low inputs are essential. On a
low row where $M=1$, every high residual is one, ruling out both
complementary high residuals and constant-zero children. Thus every
surviving high node is an ordinary mux or a unary OR. Mark every
high group reached in tight context, and count the loose root as
one body. There are at most thirteen bodies: each nonroot node has
only one tight spelling. A tight OR wraps its expression, but its
child is loose. Its body can therefore contain a chain of up to
seven OR guards (21 characters), followed by one unwrapped mux or
the loose low mask. The mux adds at most nine characters and has
two tight edges costing at most 24 each for a low shell and call.
The same allowance covers a body starting directly with a mux.

For the loose low mask mark its outermost groups, at most two. An
unwrapped unary chain has at most five guards before a literal,
group or mux. Only an unwrapped ordinary mux can expose two children;
both are tight. Hence the loose low shell including calls costs at
most $15+9+2(20+4)=72$. Including the tight spelling gives at most
three marked low groups. The two contexts emit identical children,
with at most one additional outer group, so at most sixteen distinct
low groups occur. Each high body now costs at most
$21+\max(9+2\cdot24,72)=93$ before the naming allowance.
The diagram costs at most $125+13(93+6)+3(143+6)+16\cdot12=2051$
characters. This excludes the last 713-bit lookup; the 26-mask
witness attains 714 bits.

At 51 inputs a 697-bit contender requires three or four masks. The
budget for selector ORs and ANDs above their minima is $5-D$. Every
mask occurs as a seventh-level OR's zero-child or AND's one-child, so
$D\le2+1+(5-D)$, giving $D\le4$. For $D=2,3,4$ the respective
high OR limits are 16, 15 and 14.

At depth $k\ge1$ a tight shell has at most $3(k-1)+3$ characters
outside its first group: each flat guard consumes a level, and a
literal or group has at most three external characters. If a loose
five-input shell exposes an ordinary mux at remaining depth $t\ge2$,
its guards, mux and two tight children including calls cost at most
$3(5-t)+9+2(3(t-2)+3+4)=26+3t\le41$. Without an exposed mux its
single chain and call also fit. For two masks including all-one,
the preceding loose-root argument thus costs at most
$125+16(21+\max(9+2\cdot24,41)+6)+3(143+6)+16\cdot12=2108$
characters, below the 2178-character lookup.

For the other two- and three-mask comparisons, substitute the high OR
limit $H=18-D$ and the five-input tight shell of 15 in the bounds
above. With nonconstant masks and no complements the ceiling is
$125+15H+2H(15+4)+149D+180D$ (at most 1907). With a nonconstant
complementary pair there are $D-1$ low nodes up to sign, giving
$125+18H+2H(15+4+3)+(2\cdot149+18\cdot12)(D-1)$ (at most 2083).
For a zero mask without complements use
$125+15H+(2H+1)(15+4)+3(2B+1)U+(149+180)(D-1)$.
Since $B+U\le H$, the factor $(2B+1)U$ is at most 136 for $H=16$
and 120 for $H=15$. Both ceilings are below 2178. Two constant masks
would ignore all five low inputs. Thus two masks are excluded; three
require an all-one mask or zero and two nonconstant complements.

For four masks the single extra selector node must occur at the
seventh level. If it is an AND, two ORs select four distinct masks
in disjoint pairs. Group this level with the low inputs. The resulting
two six-input functions are nonconstant. If they are not complements,
the eleven-mux bound of 2164 applies unchanged. If they are complements,
the twin bound uses one six-input node up to sign, two marked bodies
of at most 295 characters and at most $31+3$ distinct low groups.
This gives $125+11(12+6)+22(20+4+3)+2(295+6)+34\cdot12=1927$.
Thus four masks can contend only with three seventh-level ORs sharing
one AND: their three distinct zero-side masks differ from the shared
one-side mask. Every level then has a common one-child. In the
last-set-bit description, the first five bits can use only the
default $A$ and the first bit's $B$: a third earlier label would
require three ORs before the seventh level. Bits six and seven
introduce $C$ and $D$. This leaves $2^4=16$ patterns up to renaming.

These sixteen patterns also lose. After grouping the seventh selector
with the low inputs, each of the three six-input functions is
nonconstant, and all return $D$ when the seventh bit is set. No pair
are complements. The first six levels thus have at most eleven
ordinary muxes. With $B$ surviving muxes, at least $B-1$ outgoing
edges reach other muxes, since each nonroot mux is reachable. At most
$B+1\le12$ edges need a six-input shell; its cost outside the first
group is at most $3(6-1)+3=18$. All 22 edges allow a four-character call.

There are at most $4\cdot18+3\cdot2=78$ low groups: the four
five-input nodes have at most eighteen each across signs and boundary
contexts, and each sixth selector adds at most two. Inlining a real
definition can save at most eight characters. Its header and newline
cost at most six, its call at most four, and the definition omits the
two parentheses of the inline group. Further references only reduce
the saving because the rendered group is at least as long as a call.
Consequently the diagram costs at most
$125+11(9+6)+22\cdot4+12\cdot18+3(295+6)+78\cdot8=2121$ characters,
below 2178. This rules out four masks.

For three masks with an all-one mask and no complementary pair, the
all-one argument at 52 inputs still gives at most one high body per
selector: there is no constant-zero child or complemented high pair.
There are at most fifteen high bodies. A tight low edge now costs at
most $15+4=19$, and a loose low shell including calls costs at most 41.
Each high body therefore costs at most $21+\max(9+2\cdot19,41)+6=74$
including naming. For each of the two nonconstant masks, the first
tight group costs at most 143, and the outermost loose groups together
cost at most 143 because they are disjoint substrings of one expression.
Allow three naming charges per mask and at most sixteen low groups per
mask across both contexts. The diagram costs at most
$125+15\cdot74+2(2\cdot143+3\cdot6)+32\cdot8=2099$ characters.

Thus 697 bits requires exactly three masks including both a constant
and a complementary pair. The pair is either zero and all-one, or
two nonconstant masks alongside a single constant.

At 51 inputs the exact minimum is **698 bits**. Both remaining
three-mask cases use just one nonconstant five-input node up to sign.
Normalize every parenthesized group using the naming inequality above.
With nested groups replaced by calls of at most four characters, a
group rooted at remaining depth $k$ costs at most $6k+20$ characters
before its six-character naming allowance. To see this, follow the
unwrapped unary guards, at most three characters per level. If they
reach an unwrapped ordinary mux at depth $t$, its two operands are
tight. Each operand can only follow flat AND guards before reaching
a literal or a call with a possible negation or remainder. The two
branches thus cost at most $2(3(t-1)+7)$, and the leading chain and
mux at most $3(k-t)+9$. Even including two delimiters the sum is
at most $6k+20$. Without a mux there is only one chain. A twin's sum
has one literal or grouped operand, since the emitter explicitly
groups an ordinary positive operand under addition. The same bound
holds for the unwrapped entry expression.

Charge at most one high body per distinct high residual, counting the
entry at the root. For a unary guard or ordinary mux the group has the
same interior whenever parentheses are needed, including grouping by
a twin parent. Opposite signs change only the external negation. A
twin's two sum interiors correspond to its two residual signs. Equal
children skip a level. Thus the selector OR count bounds the number
of bodies at each level. The only extra entry cost when the root
itself is grouped is a call and its sign or remainder, at most eight
characters. There are at most fifteen high bodies. Their depths sum
to at most $12+2(11+10+9+8+7+6)+2\cdot11=136$: one root, two
residuals at each subsequent level, and at most two extra nonroot ORs.

For one spelling of the low node the sum of the group depths is at
most 41. At two inputs there is at most one group of depth two.
An ordinary mux at depth $k$ contributes at most $k$ plus both
children's sums. A twin contributes at most $k+(k-1)$ plus one
child's sum, including any extra parentheses around that child.
These recurrences give 7, 18 and 41 at depths three, four and five.
Changing sign or boundary context only varies the outer grouping or
the sum's final digit, as above. Allow three further groups of depth
at most five, giving total depth 56 and at most eighteen low bodies.
Constant leaves contribute none.

The diagram therefore costs at most
$125+8+6(136+56)+(20+6)(15+18)=2143$ characters. The 2178-character
lookup loses in both cases. The 26-mask witness attains 698 bits.

At 39 through 50 inputs only a twelve-variable decimal lookup can
save the remaining bit. Fewer variables add an ignored AND to the
prefix. The packed digit floor of 214 suffices through 48 inputs
(the extractor comparison already suffices at 39); at 49 and 50
the 224-bit floor also gains the five printing-frame site bits as
above. Larger masks exceed the prefix target. Thus the printing
frame's outer OR must have index at most 127.

The number $D$ of distinct mask literals in such a lookup is bounded
more tightly by counting children across consecutive selector levels.
Let $w$ be the number of distinct ORs at one level and $t$ the number
of distinct children at the next (mask literals at the bottom).
There are at most $w$ distinct zero-children. Each distinct one-child
needs its own AND, so at least $\max(1,t-w)$ ANDs accompany these
$w$ ORs, and $t\le2w$. All seven selector bits are essential, so
every nonroot width is at least two. Start with $F_0(1)=0$, all other
entries infinite, and apply seven times
$$F_{j+1}(t)=\min_{w:\,2\le t\le2w}
   \bigl(F_j(w)+w+\max(1,t-w)\bigr).$$
Then $F_7(D)+D$ lower-bounds the selector nodes and literals. The
ignored prefix, retained names and extractor arguments already cost
$2(n-12)+1+12+11=2n$ predecessor nodes. Hence $F_7(D)+D\le127-2n$
is necessary. For $D=5,\ldots,14$ the respective lower bounds are
27, 29, 32, 34, 37, 39, 42, 44, 48 and 50; the recurrence is
nondecreasing in $t$ since increasing $t$ raises each term or
removes it. The resulting ceilings are:

| Inputs | 39 | 40–41 | 42 | 43–44 | 45 | 46 | 47 | 48–49 | 50 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Selector-count ceiling | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 |

At 50 inputs five masks cannot save the remaining bit. Backtracking
the seven-stage recurrence for $F_7(5)+5=27$ gives the unique OR
widths $1,2,2,2,2,2,3$. Each level uses one AND except the last,
which uses two. Its three zero-side masks and two one-side masks
are all distinct. Grouping this level with the low inputs gives
three nonconstant six-input functions. The sixth selector's common
one-child selects one of these three functions regardless of the
earlier inputs. Thus each of the two sixth-level selectors combines
that function with a different one (three children must occur).
Their outputs are nonconstant and cannot be complements, since
they agree when the sixth bit is set. Every preceding surviving
mux is consequently ordinary.

If the three six-input functions have no complementary pair, all
eleven high muxes are ordinary and unnegated, costing at most eight
guard and punctuation characters apiece. Sharpen the six-input body
bound to 279. At two inputs only parity and its complement can
exceed eight characters: a unary guard, signed literal child and
outer negation with parentheses cost at most eight. In an ordinary
three-input mux the two children therefore cost at most $10+8$;
equal children collapse and complementary children use a twin.
The three-input maximum is at most $9+10+8=27$, and subsequent
levels give 63, 135 and 279. A tight six-input shell has at most
seventeen characters outside its first group: each of at most five
flat guards costs three, and a literal, negation or remainder costs
at most two. At most twelve edges leave the high muxes for low
functions, as at 51 inputs. The diagram costs at most
$125+11(8+6)+22\cdot4+12\cdot17+3(279+6)+93\cdot8=2170$.

If two six-input functions are complementary, there are only two
low nodes up to sign. A sixth-level twin can use only the paired
node as its operand. Its two signs and the twin's explicit grouping
require at most two marked bodies as in the 52-input twin argument.
The unpaired node is always emitted tight and needs at most one.
There are at most $2(31+3)=68$ low groups. Each of at most eleven
high bodies costs at most twelve characters before naming; there are
at most 22 edges and at most twelve reach low nodes (a twin has just
one operand). The earlier six-input estimates give a ceiling of
$125+11(12+6)+22(4+3)+12\cdot20+3(295+6)+68\cdot8=2164$.
Both ceilings are below the 2176-character lookup. Thus 681 bits
at 50 inputs requires at most four masks.

Two masks cannot attain 681 bits either. The high OR limit is
$H=18$, since two literals and at least seven ANDs use nine of the
27 available nodes. Reusing the 51-input bounds with the
eight-character definition allowance gives these diagram ceilings:

| Two masks | Character ceiling at 50 inputs |
| --- | ---: |
| Nonconstant, no complements | $125+15H+2H(15+4)+2\cdot149+30\cdot8=1617$ |
| Nonconstant complements | $125+18H+2H(15+4+3)+2\cdot149+18\cdot8=1683$ |
| Zero and a nonconstant mask | $125+15H+(2H+1)(15+4)+3\cdot171+149+15\cdot8=1880$ |
| All-one and a nonconstant mask | $125+H(21+\max(9+2\cdot19,41)+6)+3\cdot149+16\cdot8=2032$ |

Here $(2B+1)U\le171$ for $B+U\le18$. Two constant masks again
drop all five low variables. Thus only three or four masks remain.

For $D=3,4$ let $H=20-D$ be the high OR limit. With no constant
mask there are at most $2H$ edges and at most $H+1$ reach the low
nodes: every other high body needs an incoming edge. The sharper
five-input body bound is 135. With no complementary pair the ceiling
is $125+15H+8H+15(H+1)+(141+15\cdot8)D$. With a pair there are at
most $D-1$ low nodes up to sign, giving a ceiling of
$125+18H+14H+15(H+1)+(2\cdot141+18\cdot8)(D-1)$. Both are below
2176 at either mask count (the latter reaches 2170 at four masks).

A zero mask without complements again gives only unary AND chains
between branching bodies. Contract those chains: among the $2B+1$
edges including the entry, $B$ are needed to reach the $B$ branch
bodies. Only $B+1$ can require a low shell. With $B+U\le H$ the
bound is $125+15H+4(2H+1)+15(H+1)+3(2B+1)U+(141+15\cdot8)(D-1)$.
The guard factor is at most 153 for $H=17$ and 136 for $H=16$,
giving at most 1771 and 1943 characters respectively.
Thus a remaining lookup must have an all-one mask, or zero and a
nonconstant complementary pair.

At 50 inputs the exact minimum is **682 bits**. Normalize all groups
as at 51 inputs. A tight operand of depth $d\ge1$ now costs at most
$3d$ characters. Each flat AND guard costs at most three and consumes
one level. A terminal literal costs at most two and needs one level;
a call with its sign or remainder costs at most six and needs at least
two levels, since a one-variable literal has no group. Thus a loose
chain at depth $k$ ending in an ordinary mux at depth $t$ costs at
most $3(k-t)+9+6(t-1)+2\le6k+6$, including outer delimiters. A chain
without an exposed mux costs less. A twin sum fits too: its single
operand is a literal, a call, or a call with a sign or remainder.
Allow six further characters per high body for naming as before.

Each distinct nonconstant low node up to sign costs at most 307
characters across all its normalized bodies. Choose its spelling
with the outer group present when the emitter can group it. The
children have fixed contexts independent of the root sign or context.
For an ordinary mux or unary guard, omitting the outer parentheses
creates no new group, and negation sits outside them. For a twin,
choose the sum with the extra `+1`; the other sign adds just one
distinct sum body, at most sixteen characters after substitution.
A literal contributes no groups. The chosen five-input spelling has
at most 135 characters and fifteen group occurrences. Summing the
normalized bodies charges each original character at most once,
plus at most four characters per occurrence for a replacement call:
the contents of a nested group are charged in its own body. Counting
each distinct body only once can only decrease that sum. Including
the possible second sum and sixteen naming allowances gives
$135+15\cdot4+16+16\cdot6=307$.

For $D=3,4$, at most $D-1$ low nodes are nonconstant because one
mask is constant. The $H=20-D$ high bodies have total depth at
most $114+11(H-13)$ by the seven selector levels: the root and two
per nonroot level sum to 114, and each extra OR has depth at most
eleven. Including the reads, NOT and root entry, the diagram costs
at most $125+8+6(114+11(H-13))+12H+307(D-1)$. This gives 1899
and 2128 characters respectively, both below the 2176-character
lookup. The 26-mask witness attains 682 bits.

At 49 inputs the exact minimum is **666 bits**. Use the 50-input
group count with a selector-and-mask budget of $127-98=29$. Write
$H$ for the sum of the seven selector widths and $L$ for their sum
weighted by the remaining depths $12,11,\ldots,6$. The width recurrence
above gives the following ceilings. To reproduce them, extend a width
$w$ by $t=2,\ldots,2w$, charge $w+\max(1,t-w)$, start at width one
and finish at $D$. Retain paths of total charge at most $29-D$.

| $D$ | 2 | 3 | 4 | 5 | 6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| $H$ | 20 | 19 | 18 | 17 | 14 |
| $L$ | 173 | 166 | 156 | 143 | 120 |

The high-group ceiling sharpens to $6k+2$ before naming. The exposed
ordinary mux itself spells just six characters besides its operands
(`!a&` and `|a&`). The leading unary chain, its two tight operands
and the outer delimiters therefore cost at most
$3(k-t)+6+6(t-1)+2\le6k+2$. A single chain also fits, as does a
twin sum: even at depth two its normalized operand costs at most six,
and its parentheses, guard, two additions and optional one fit in
the other eight. If $K$ counts distinct nonconstant low nodes up to
sign, the total is at most $133+6L+8H+307K$. At $D=2$ this is at most
1945. At $D=3,4,5$ it suffices for $K\le2,3,3$, respectively, giving
ceilings of 1895, 2134 and 2048 characters.

When $K=D$ all low functions are nonconstant and no pair are
complements. For $D=3,4,5$ the ordinary-mux argument costs at most
$125+15H+8H+15(H+1)+261D$, at most 2091 characters using the table.
This leaves $D=5,K=4$. Without constants there is a complementary
pair. Normalize all low groups, charging $4\cdot307$ for their bodies.
Each tight edge or grouped twin operand needs at most fifteen shell
characters outside its first group and a call. The high-body and edge
charges above give a total of
$125+18H+14H+15(H+1)+4\cdot307\le2167$.

With one constant and four nonconstant nodes there are no complementary
pairs. For a zero mask the earlier guard-chain bound is
$125+15B+4(2B+1)+14(B+1)+3(2B+1)U+4\cdot261$.
The tight low shell outside its first group is at most fourteen
(four guards and a two-character literal or remainder). Maximizing
over $0\le B\le17$, $U\le17-B$ gives 2008 characters, at $B=11$.

For an all-one mask, let $q$ be the number of high levels containing
a constant residual. Such residuals consume at least $q$ of the $H$
ORs and emit no high bodies. A chain of unary ORs has length at most
$q+1$: each guard's constant child occurs at the next level, except
for a child that is already the low mask. A high body following this
chain ends either in an ordinary mux or in a loose low expression.
The mux costs six characters and two tight edges of at most fifteen
each, counting calls. A loose five-input expression costs at most
32 after normalization by the $6k+2$ bound. Including two delimiters
and naming, each body therefore costs at most $3q+47$. Each low node
has one sign in high operands; those operands are tight or loose.
A single spelling with the outer group present covers all its groups,
giving $135+15(4+6)=285$ per node. Thus the total is at most
$133+\max_{0\le q\le7}(17-q)(3q+47)+4\cdot285=2073$.

For six masks the only width path is $1,2,2,2,2,2,3$. The last level
has three distinct zero-children and three distinct one-children,
all six different. Its three six-input functions are nonconstant.
The first six selector levels have one AND apiece. The 50-input
five-mask proof used only these facts about the grouped functions
and the shared sixth-level one-child, so its ceilings of 2170 and
2164 apply here too. Every ceiling is below the 2174-character
lookup. The 26-mask witness attains 666 bits.

At 48 inputs the exact minimum is **650 bits**. Pool all groups rooted
at the final two inputs across the five-input masks. A nontrivial
two-input node either joins two signed literals with AND or OR, or
uses the arithmetic twin of the final literal. There are at most eight
groups of the first kind (two signs per literal and two operators),
each at most seven characters with parentheses. The four possible
twin sums, from the operand's sign and the optional `+1`, have length
at most eight. Signed or externally grouped uses have the same group
interior. With naming, all bottom groups together cost at most
$8(7+6)+4(8+6)=160$.

Once these groups are calls, each two-input expression has length
at most six: a flat signed-literal guard costs at most five, a
negated call five and a call followed by `%2` six. The ordinary
mux and twin recurrences now give lengths 21, 51 and 111 at depths
three through five. There are at most seven group occurrences above
the bottom two levels in one spelling. At depth three a second pair
of parentheses around a twin operand belongs to the bottom levels;
at depths four and five a twin adds at most two groups and has only
one child, giving the successive group bounds 1, 3 and 7. As in
the 50-input proof, summing the normalized bodies charges their raw
spelling once and adds a call and naming allowance per group.
Thus each low node costs at most $111+7(4+6)=181$ beyond the pooled
groups. If both signs occur, allow a second twin sum at cost $16+6$,
raising 181 to 203.

For $D=2,3,4,5,6$ respectively, the width recurrence with budget 31
gives $H\le22,21,20,19,17$ and $L\le187,180,172,161,143$ in the
same order. The following ceilings include the pooled 160 characters.
Here $B$ counts ordinary branching bodies and $q$ counts high
levels with a constant residual, as in the 49-input argument.

| Mask case | Diagram ceiling | Maximum over $D$ |
| --- | --- | ---: |
| Nonconstant, no complementary pair | $140+38H+181D+160$ | 2032 |
| Nonconstant, with complementary pair | $140+47H+203(D-1)+160$ | 2114 |
| A constant, with $K\le D-2$ | $133+6L+8H+203(D-2)+160$ | 2099 |
| All-one, with $K=D-1$ | $133+\max_{0\le q\le7}(H-q)(3q+47)+181(D-1)+160$ | 1998 |
| Zero, with $K=D-1$ | $125+\max_{0\le B\le H}[15B+4(2B+1)+14(B+1)+3(2B+1)(H-B)]+181(D-1)+160$ | 2029 |

The first two rows count at most $2H$ high edges and $H+1$ low
shells. Their high charges are respectively $125+15H+8H+15(H+1)$
and $125+18H+14H+15(H+1)$. The remaining rows use the high bodies
and constant guard chains already bounded at 49 inputs. Each ceiling
is below the 2172-character projected lookup, and the 26-mask witness
attains 650 bits.

At 47 inputs, budget 33 gives $H\le24,23,22,21$ and
$L\le200,194,186,177$ for $D=2,3,4,5$. The same five rows have maxima
2003, 2099, 2132, 2025 and 2156 over these four mask counts.
All are below 2170 characters, so saving the bit requires six or
seven distinct masks.

At 47 inputs the exact minimum is **634 bits**. After pooling the
two-input groups, one nonconstant low node costs at most 177 across
both signs. In the chosen spelling at least one of its at most seven
remaining group occurrences is outermost, so at most six replacement
calls appear inside their bodies. This gives $111+6\cdot4+7\cdot6=177$
if there is a group, and zero otherwise. Only an arithmetic twin
requires an additional body for its opposite sign. Its unary root
costs at most twelve beyond one four-input child, reducing the 111
to $12+51=63$. The saving covers the extra body and naming charge
of 22. The shared bottom groups still cost at most 160 in total.

Write $P=2n+17$ for the reads, separator and NOT prefix. A normalized
tight five-input operand costs at most fifteen **including** its call.
Thus an ordinary edge already allowing four characters for a call
needs at most eleven more if it reaches a low node. For a twin's
operand the explicit group, literal, negation or remainder also fits
in fifteen. When seven characters are allowed per edge, at most eight
more suffice at a low node. For zero-mask guard chains, at most two
edges can come from a branching root. Those edges have at most six
selector levels left, and all other outgoing branch edges have at
most five. Including the entry chain, the total number of guards
after contraction is bounded by
$$G(B,U)=\min(7,U)+\min(2,2B)\min(6,U)+\max(0,2B-2)\min(5,U).$$

For $D=6,7$ the width recurrence gives $(H,L)=(20,164),(17,143)$
as upper bounds. Substitution in the five cases gives:

| Mask case | Diagram ceiling | Six masks | Seven masks |
| --- | --- | ---: | ---: |
| Nonconstant, no complements | $P+23H+11(H+1)+177D+160$ | 2024 | 2099 |
| Nonconstant, with complements | $P+32H+8(H+1)+177(D-1)+160$ | 1964 | 2021 |
| A constant, $K\le D-2$ | $P+8+6L+8H+177(D-2)+160$ | 2131 | 2158 |
| All-one, $K=D-1$ | $P+8+\max_{0\le q\le7}(H-q)(3q+47)+177(D-1)+160$ | 2118 | 2141 |
| Zero, $K=D-1$ | $P+\max_{0\le B\le H}[15B+4(2B+1)+11(B+1)+3G(B,H-B)]+177(D-1)+160$ | 2146 | 2131 |

All are below the 2170-character lookup. The 26-mask witness attains
634 bits. At 46 inputs, for $D=2,3,4,5$, budget 35 gives
$H\le26,25,24,23$ and $L\le214,207,200,192$, respectively.
The five rows then peak at 1947, 1905, 2144, 2106 and 2159
characters, below 2168. Saving the bit there requires six to eight masks.

At 46 inputs the exact minimum is **618 bits**. For $D=6,7,8$, the
width recurrence gives $(H,L)$ bounded by $(22,182),(20,164),(17,143)$.
Let $q$ count high levels containing a constant residual. These form
a suffix: splitting a constant gives constant children. Thus at most
$H-q$ high bodies survive, of total depth at most $L-q(q+11)/2$.
For eight masks $q=0$. In the width recurrence with budget 35 the
last width is four or five. Four pairs must have eight distinct
entries. For width five the only feasible path is $1,2,2,2,2,3,5$,
using the entire budget with three final ANDs. Five zero-children
and three one-children must then be disjoint. Neither layout has a
constant final residual, since every pair has different masks.

For the two nonconstant cases reuse the 47-input rows. A low shell
including its call costs at most six unless a positive AND root is
emitted flat. Such a root's entire low-body charge above the pooled
groups is at most 96: its child costs at most 51 after pooling and
adds at most three groups; the guard, sign and outer parentheses
add at most six characters and one group. Thus $57+3\cdot4+4\cdot6
\le96$ covers both contexts and signs. This saves at least 81 from
the allowance of 177. Without complements, if no low shell needs
more than six, replace the extra eleven per low edge by two. With
exactly one exceptional mask save 81 plus nine on at least one edge
to each other mask: all distinct masks occur in the ordinary mux
diagram. With at least two save 162. For a complementary pair, the
seven characters per edge already cover all short shells; otherwise
save at least 81 on an exceptional node.

For the cases containing constants, normalize all groups as before.
An unwrapped high unary guard has a constant child at the next level,
possibly a low mask, so at most $q+1$ such guards can occur on a
path. A high body exposes at most one unwrapped high mux. The chains
on the path to that mux and its two operands together have at most
$2(q+1)$ guards. Each endpoint of a tight chain needs at most fifteen
characters for a low operand, or seven for a high reference. With no
exposed mux, a loose low expression costs at most 32, and a high
reference or a twin operand costs less. Therefore a high body costs
at most $50+6q$ including six mux characters, two delimiters and six
for naming. Each outgoing reference to another high body saves at
least eight against this bound. This saving also fits a single-chain
or twin body, which has at most one such reference. All but the entry
body need an incoming reference. The high-body total is consequently
at most the smaller of
$$(H-q)(42+6q)+8,\qquad
6(L-q(q+11)/2)+8(H-q).$$
Add $P+8+177(D-2)+160$ when $K\le D-2$.

For all-one with $K=D-1$, the high-body estimate $(47+3q)$ per
body has only a leading OR chain. Each high-to-high reference is a
four-character call on a tight mux edge and saves eleven against its
fifteen-character allowance. A loose low ending has no high references.
Use $(H-q)(36+3q)+11$ for the high bodies. For zero with $K=D-1$,
take $B+U\le H-q$. The unnegated ordinary mux costs eight characters,
so the body charge before edges and guards is $14B$. The entry and
$2B$ outgoing chains cost at most
$3[\min(7,q+1,U)+2B\min(6,q+1,U)]$. All other charges are as at
47 inputs. Maximizing these bounds over $0\le q\le7$ (only zero at
eight masks) gives:

| Mask case | Six masks | Seven masks | Eight masks |
| --- | ---: | ---: | ---: |
| Nonconstant, no complements | 1964 | 2064 | 2130 |
| Nonconstant, with complements | 1961 | 2058 | 2115 |
| A constant, $K\le D-2$ | 2103 | 2156 | 2061 |
| All-one, $K=D-1$ | 2040 | 2118 | 2139 |
| Zero, $K=D-1$ | 2045 | 2120 | 2150 |

All ceilings are below 2168 characters. The 26-mask witness attains
618 bits.

At 45 inputs the exact minimum is **602 bits**. On the final two
variables there are only ten functions using both: four signed ANDs,
their complements, and the two parities. Complement interning chooses
one node for each pair. A signed-literal guard has the same group
interior in either sign; the single parity node can have two sum
interiors. Thus the bottom groups pooled across the whole diagram
cost at most $4(7+6)+2(8+6)=80$ characters.

A nonconstant low node above that pool costs at most 159 across both
signs. A group of raw length greater than fourteen is named whenever
it has at least two live copies, by the naming inequality. Its overhead
above one full body and calls is at most four: the header and newline
cost at most six and its outer parentheses disappear. With one copy
there is no overhead. For a short group keep the six-character
allowance. To bound all groups in one spelling, charge its length
after pooling, plus eight per long group and ten per short group
above the pool (including a four-character call for each). At least
one outermost group needs no call in another body, saving four.

At depth three there is at most one group above the pool. Of the
two-input operands only parity can cost six after pooling, and a mux
on two parities collapses or uses a twin. Hence a depth-three spelling
costs at most $9+6+5=20$ before group charges; a twin or unary form
also fits. With a long group its charge is at most 28. With a short
outer group its interior and delimiters cost at most fourteen even
after pooling (bottom calls replace groups of length at least five).
A possible sign or remainder still leaves the charge below 28. A
flat unary at this depth has no group above the pool.

At depths four and five the corresponding ceilings are
$9+2\cdot28+8=73$ and $9+2\cdot73+8=163$. These cover an ordinary
mux with a long group, or an unwrapped one. For a short wrapped mux,
at most fourteen characters plus an external sign and at most three
or seven ten-character group charges fit at the respective depths.
A unary or twin adds at most twelve characters and at most two group
charges to one child. The latter bounds also fit, and at the five-input
root they leave room for the 22-character second sum spelling.
Subtracting the unused outermost call gives 159. The exceptional flat
AND node still costs at most 96, saving at least 63.

For a specified constant suffix of $q$ high levels, sharpen the width
recurrence as follows. On those levels the set of zero-children
and the set of one-children overlap in the constant child. Thus a
transition $w\to t$ requires at least $\max(1,t-w+1)$ ANDs and
$t\le2w-1$. Use the previous transition on earlier levels. For each
$D$ and $0\le q\le6$ retain paths of cost at most $127-2n-D$;
the root is nonconstant. Bound $H,L$ by the respective maxima on
these paths for that $q$. Apply the five 46-input ceilings, replacing
160 by 80, 177 by 159, and the exceptional-node saving of 81 by 63.
At $n=45$ the largest ceilings across the five cases for
$D=2,\ldots,9$ are respectively 1623, 1732, 1829, 1952, 1973,
2017, 2059 and 2101, all below 2166. The 26-mask witness attains
602 bits.

The same calculation restricts a lookup saving one bit at smaller
arities:

| Inputs | 39 | 40 | 41 | 42 | 43 | 44 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fewest distinct masks still possible | 3 | 4 | 4 | 5 | 6 | 8 |
| Most distinct masks still possible | 13 | 12 | 12 | 11 | 10 | 10 |

At 44 inputs the exact minimum is **586 bits**. Only $D=8,9,10$
remain. Refine the five 46-input ceilings, using the 45-input low
charge of 159 per node and the shared pool of 80.

* **Nonconstant, no complements.** Every high mux is positive. Its
  punctuation costs eight, and a long group adds at most four for
  naming. A short group instead costs at most $14+6=20$, including
  its operands: replacing nested groups by calls cannot lengthen
  them. Thus $20H$ covers high bodies and two four-character edge
  allowances apiece. Add eleven per possible low edge as before.
  An exceptional flat AND now costs at most 83: its four-input child
  costs at most 73 in the call-inclusive count, its unary spelling
  adds at most six characters and a long group charge of eight,
  and the outermost call saves four. A short wrapped root fits as
  well (at most fourteen characters, a sign and four group charges).
  Thus each exceptional mask saves at least 76. From
  $P+20H+11(H+1)+159D+80$ subtract the least of $9(H+1)$,
  $76+9(D-1)$ and 152.
* **Nonconstant, with complements.** A high group needs at most nine
  characters beyond its operands, including its parentheses. A twin
  sum fits since its operand's grouping is charged to that operand.
  A high edge costs at most six: a call with a sign or a remainder.
  Allow two extra characters at the entry. From
  $P+2+27H+9(H+1)+159(D-1)+80$ subtract the lesser of $9(H+1)$
  and 76 according as every low shell fits in six or one is exceptional.
* **A constant, $K\le D-2$.** Reduce the high-body naming allowance
  by two in both terms of the 46-input minimum. Long groups already
  satisfy it. For a short group, even adding back the eight-character
  saving on each of two high references gives at most $14+6+16=36$,
  below the reduced $48+6q$ body allowance. Its actual charge of at
  most twenty also fits the reduced depth bound $6k+6$ for $k\ge6$.
* **All-one, $K=D-1$.** Similarly reduce $36+3q$ to $34+3q$ in
  the high-body total. A short group plus naming and the two outgoing
  reference savings costs at most $14+6+22=42$. When $q=0$ reduce
  the factor further to 31. A unary high OR must be at the last
  level, so it ends in a loose low expression: guard, loose shell,
  delimiters and long-group naming cost at most $3+32+2+4=41$.
  An ordinary mux needs at most $8+2\cdot15+4=42$. Subtracting
  eleven per high reference gives $31H+11$ for the high bodies.
* **Zero, $K=D-1$.** In the 46-input maximum over $B$, subtract
  the least of $9(B+1)$, $76+9(D-2)$ and 152. With no exceptional
  mask, six characters including the call suffice for every tight
  low shell. With one exceptional mask, its body saves 76 and
  every other nonconstant mask occurs at the end of a chain. Two
  exceptional bodies already save 152.

With $P=105$ and selector budget 39, the constant-suffix width
recurrence gives these ceilings over its feasible $q$:

| Mask case | Eight masks | Nine masks | Ten masks |
| --- | ---: | ---: | ---: |
| Nonconstant, no complements | 2042 | 2099 | 2161 |
| Nonconstant, with complements | 2061 | 2112 | 2163 |
| A constant, $K\le D-2$ | 2091 | 2142 | 2153 |
| All-one, $K=D-1$ | 2057 | 2142 | 2162 |
| Zero, $K=D-1$ | 2044 | 2077 | 2110 |

All are below the 2164-character projected lookup. The 26-mask
witness attains 586 bits.

At 43 inputs the exact minimum is **570 bits**. Keep the 80-character
bottom pool. Normalize all high groups and all low groups above depth
three. At depth three, normalize a group if a high body can use it
directly as the outermost group of a low operand. Assign its body to
one low operand exposing it; other occurrences need only a call.
Here depth counts the input positions left, so groups at depth three
cannot nest within each other.

Every group the emitter actually names has at least two incoming
references even with all groups normalized. Otherwise one parent
contains it once. A named parent or the program entry emits that
occurrence once. An unnamed repeated parent gives the child exactly
its own copy count, and its larger raw length would pass the naming
inequality whenever the child does. This rules out a named child
with only one incoming reference. Normalizing only the selected
groups preserves at least as many references as normalizing them all.

Leave the remaining depth-three definitions in place while normalizing.
If their rendered group including parentheses costs $s$ after
bottom pooling, a definition and $c\ge2$ calls cost at most
$s+4+4c$. Its charge per occurrence is at most $\max(s,12)$.
Thus every unassigned depth-three expression fits twenty characters
including its sign or remainder, by the depth-three spelling bound
above. An inline occurrence already fits. Inlining such groups
introduces no references to other depth-three bodies.

If the low node branches by ordinary muxes at depth five and in both
children at depth four, no depth-three body need be assigned to it:
the two depth-four children are tight even when the root is loose.
Each of the four terminal expressions therefore costs at most 20
(or just a call and its sign if assigned elsewhere). Repeating the
call-inclusive count gives $9+2\cdot20+8=57$ for a depth-four child
and $9+2\cdot57+8=131$ for the root. A short wrapped mux still fits:
at most fourteen raw characters and a sign, plus at most ten per
group occurrence above the bottom pool, cover its groups and any
short inlined group's surcharge. Saving the outermost call gives 127.

For every other shape keep the depth-three ceiling of 28, which also
covers a body assigned to that low operand. A nonbranching depth-four
child costs at most $28+12+10=50$: the child bound already includes
any parentheses explicitly supplied under addition (the same group
as a signed or tight spelling), and the unary guard or twin adds only
one group. A skipped level is cheaper still. With the other child
costing at most 73, the ordinary root costs at most $9+50+73+8=140$.
A short wrapped root again fits. A unary or twin root instead costs
at most $73+12+2\cdot10$, with room for the second sum spelling's
22 characters. Thus 136 per nonconstant low node covers every case.
An exceptional flat AND still costs at most 83 by the four-input
bound, saving at least 53.

In the 44-input ceilings substitute 136 for 159 and 53 for 76.
With selector budget 41, the maximum lengths for $D=2,\ldots,10$
are 1733, 1833, 1927, 2015, 2061, 2107, 2107, 2087 and 2087.
All are below the 2162-character lookup. The 26-mask witness attains
570 bits. At 42 inputs the same ceilings exclude up to five masks
(maximum 2103 versus 2160), at 41 up to four (2085 versus 2158),
and at 39 up to three (2149 versus 2154).

At 42 inputs the exact minimum is **555 bits**. In the 43-input
low-node count, each ordinary depth-four child of an ordinary
depth-five root costs at most 57 independently of its sibling.
It is emitted tight, so neither of its depth-three operands needs
to supply a group to a high body through this mask. If just one
child is an ordinary depth-four mux, the other costs at most 50
and the root costs at most $9+57+50+8=124$ before saving the
outermost call. Two ordinary children already fit 127 after that
saving. Two other children cost less. A unary or twin root,
including the other twin sign if needed, costs at most
$73+12+2\cdot10+22=127$. Thus 127 suffices per low node in every
case. An exceptional flat AND saves at least $127-83=44$.

For the mixed constant case ($K\le D-2$), bound each surviving high
body at its own level. Let $r$ be the remaining number of high bits,
including the current one. A path through an exposed high mux can
use at most $r-1$ unary guards since the mux consumes a level.
There are also at most $q+1$ guards per path. The body, including
its long-group naming allowance, therefore costs at most
$42+6\min(r-1,q+1)$ before the eight-character saving per high
reference: this allows six mux characters, two fifteen-character
operands, two delimiters and four for naming. Without a high mux,
a loose low ending gives at most $38+3\min(r,q+1)$, which also fits.
A single high reference or twin operand fits even after adding back
its reference saving. For a short group the charge with both savings
added back is at most 36.

At width $w_r$ there are at most $w_r-[r\le q]$ surviving bodies.
All but the entry need a high reference. Thus the first term in
the 44-input high-body minimum can be replaced by
$$8+\sum_{r=1}^7(w_r-[r\le q])\bigl(34+6\min(r-1,q+1)\bigr).$$
Maximize the sum on the same feasible width paths as $H$ and $L$,
adding the current level's summand at each transition. The other
four mask cases keep their 44-input formulas with the smaller low
charge and exceptional-node saving.

With selector budget 43 the largest ceilings for $D=2,\ldots,11$
are 1716, 1798, 1853, 1956, 2017, 2052, 2053, 2075, 2119 and
2138. All are below the 2160-character lookup, and the 26-mask
witness attains 555 bits. At 41 inputs the same calculation excludes
up to seven masks (maximum 2152 versus 2158), and at 40 it excludes
up to five (2123 versus 2156).

At 41 inputs the exact minimum is **540 bits**. Reduce the low-node
charge to 113 by accounting for a loose high operand where it occurs.
For an ordinary low root always used tight (or explicitly grouped by
a twin), only its outer group needs to be normalized for high uses.
Inside it leave the depth-four and depth-three bodies unnormalized
unless another mask needs their groups. Assign each needed body once;
an occurrence assigned elsewhere costs only a call. The two-reference
argument at 43 inputs applies at either depth. Account from children
to parents: a named group's body and calls, divided over its incoming
references, cost at most $\max(s,12)$ per occurrence when its charged
body including parentheses has length $s$. This division accounts
for a child inside a definition just once even when that definition
has several callers. The depth-three ceiling is still twenty; above
it the ordinary-mux ceilings are $9+2\cdot20=49$ and $9+2\cdot49=107$.
Neither a unary node nor a twin exceeds these bounds. Thus one outer
group and its naming allowance cost at most 113.

For roots with other shapes retain the earlier normalization of their
interior groups. A unary or twin adds at most twelve characters and
one ten-character group charge to its four-input child's 73, since
any explicitly grouped operand fits the child's grouped bound. Even
a twin with both sum spellings costs at most $73+12+10+22-4=113$,
saving the outermost call. A skipped root costs less.

It remains to consider an ordinary low root also used loose and
without external grouping. If a tight child shell exceeds six
characters, that child is a flat AND. At depth four it costs at
most 42: its child fits 28 and the unary guard and outer grouping
fit six characters and an eight-character long-group charge. A short
group fits as well by its raw length. The other child costs at most
57 if it is an ordinary depth-four mux, by the 42-input argument;
otherwise it fits 50. The ordinary root therefore costs at most
$9+42+57+8-4=112$. This includes its loose and tight uses.

In the remaining case the loose shell costs at most $6+2\cdot6=18$.
Use the 127-character low-node bound, assigning its excess of fourteen
over 113 to one high body that actually emits this loose spelling.
That body's low ending, including the excess, fits the existing
32-character allowance. One high body can have only one such ending:
an exposed high mux emits both children tight, and an arithmetic
twin explicitly groups a positive ordinary operand. Thus different
low nodes cannot charge their excess to the same loose ending.
The flat-AND saving is now $113-83=30$.

Use 113 and 30 in the five 42-input ceilings. At budget 45 the maxima
for $D=2,\ldots,12$ are 1828, 1875, 1922, 1990, 2037, 2096, 2107,
2094, 2102, 2125 and 2123. All are below the 2158-character lookup.
The 26-mask witness attains 540 bits. The same calculation at 40
inputs excludes up to six masks (maximum 2134 versus 2156); at 39
inputs it excludes up to four (2134 versus 2154).

At 40 inputs the exact minimum is **525 bits**. In a width transition
$w\to t$ enumerate the actual number $a$ of selector ANDs. Its range
is $\max(1,t-w+c)\le a\le\min(w,t)$, where $c=1$ on the constant
suffix and zero elsewhere. Charge $w+a$ nodes and retain only
$w\le at$: each of the $w$ selector ORs is a distinct ordered pair.
At most $a(t-1)$ pairs have unequal children, since the zero-child
of each unequal pair must differ from its one-child. Equal children
collapse in the reduced diagram, as do constant residuals. Thus at
most $w-\max(c,w-a(t-1))$ bodies contribute to the diagram at this
level. Use this count for $H$, for the depth sum $L$, and for the
level-weighted mixed-case bound. The constant suffix has already
been removed from these counts; use $q$ only to limit guard chains
and the feasible transitions. The lookup itself still pays for all
$w+a$ nodes.

There is also a saving on high bodies reached only once. With $R$
high bodies, their expressions have at most $2R$ outgoing operands.
At least $K$ of these reach low nodes: every nonconstant low function
up to sign must still be represented after equal-child and complement
folding. A loose low ending counts as one operand here, even if two
groups appear in its shell. Reaching each nonroot high body leaves
at most $R+1-K$ additional high references. Hence at least $K-2$
nonroot bodies have just one incoming reference. By the naming
inequality proved at 43 inputs, the emitter leaves these inline.
After normalizing their ancestors one can charge their contents at
the single use, saving both the four-character call and at least
four characters of naming allowance. This also holds for a short
body: its raw spelling costs at most fourteen and there is no naming
charge. In the mixed and all-one body estimates, adding back the
savings at its outgoing references costs at most sixteen and
twenty-two respectively, still leaving room for this reduction.
The loose-ending allowance is used only for a low spelling too
large to require the short-body estimate.

In the zero-mask case with $K=D-1$, the branch count includes a
four-character edge allowance even at the entry and six naming
characters per branch. The first branch is reached only from the
entry chain. Including it gives at least $K-1$ single-use branches,
each saving ten. If there are no branches then $K\le1$ and no
saving is required. Thus in the five 41-input rows subtract,
respectively, $8(D-2)$, $8(D-3)$, $8(D-4)$, $8(D-3)$ and
$10(D-2)$, taking zero for a negative saving. Where $K$ is only
upper-bounded, each fewer low node saves 113 characters, more
than the lost single-use discount.

At budget 47 the resulting maxima for $D=2,\ldots,12$ are
1676, 1863, 1957, 1994, 2058, 2146, 2147, 2148, 2127, 2088
and 2121. Each is below the 2156-character lookup. The 26-mask
witness attains 525 bits. At 39 inputs this calculation also
excludes two through six masks (maximum 2149) and thirteen masks
(maximum 2152), leaving seven through twelve for a 509-bit lookup.

At 39 inputs seven masks also lose. Order the $B$ zero-mask branch
bodies by increasing selector depth, starting with index $j=1$.
A binary selector tree has at most $2^{k+1}-1$ positions through
depth $k$, so body $j$ has depth at least $\lfloor\log_2 j\rfloor$,
even after sharing. Its two outgoing chains each have at most
$\min(6-\lfloor\log_2 j\rfloor,q+1,H-B)$ guards. Summing this
allowance over branches in the zero-mask ceiling gives 2114 at
seven masks. The other four ceilings are 1900, 1990, 2118 and 2130.
All five fall below 2154, leaving eight through twelve masks.

At 39 inputs the zero-mask case with $K=D-1$ also loses for every
remaining $D$. The $2B+1$ contracted edges reach all $B$ branch
bodies and all $D-1$ nonconstant low masks, so $B\ge D-2$. Fix a
guard level containing $u$ distinct unary bodies. Each such body
follows a unique chain to one destination. At least $B+D-1-u$
destinations therefore need an edge that skips this level. At most
$B+2-D+u$ edges can carry a guard there. All guards occur in the
last $q+1$ high levels, with at most $H-B$ distinct unary bodies
in total. Cap the preceding guard count by $(q+1)(B+2-D)+H-B$.
The zero-mask ceilings for eight through twelve masks become 2037,
2062, 2090, 2118 and 2074, all below 2154. At eight masks only
the mixed constant case remains, with $q=1$ or $2$ (ceilings 2183
and 2181).

At 39 inputs the exact minimum is **510 bits**. Count the incoming
references separately at each nonroot high body. The preceding
ceilings already reserve one incoming edge for each of the $R-1$
nonroot bodies. A body with exactly one reference saves eight
characters by inlining, as at 40 inputs. A body with two or more
references supplies an extra high edge beyond the reserved one.
In the mixed and all-one cases this saves at least eight and eleven
characters respectively. These extra edges are distinct across
destinations. Both cases therefore save at least $8(R-1)$ beyond
the reserved edges. For the mixed level sum use coefficient
$26+6\min(r-1,q+1)$ and entry correction sixteen in place of
$34+6\min(r-1,q+1)$ and eight. For all-one subtract $8(H-1)$
from the ceiling before its single-use discount. Both expressions
increase with the number of bodies, so the width upper bounds apply.

For nonconstant masks, each extra high edge removes one possible
low edge from the $H+1$ allowance, saving eleven characters without
complements or nine with them. In the exceptional-mask alternatives
the discount for a short low shell uses only one actual edge per
distinct short mask, so those savings still apply. Use $8(H-1)$ in
place of the single-use discount in those alternatives. Keep the
original discount when every low shell is short.

At eight through twelve masks the respective maxima over mask counts
are 2042 without constants or complements, 2079 with nonconstant
complements, 2070 in the mixed constant case, 2092 for all-one and
2118 for zero. All fall below the 2154-character lookup. The 26-mask
witness above attains 510 bits.

For the packed digits at 53–54 inputs, let $R$ be the printing
frame's postorder index of the outermost **mask selector** OR.
Its zero-side child OR has index $R-1$. Only the two children of the
root occur at that selector level; essentiality of the root variable
makes them distinct. Other levels test different variable names.
Postorder therefore interns the zero-side OR immediately before the
root OR. Both the F call and the printing frame's outer OR follow $R$.

With $d=m-5$ high levels, the last digit's literal descent costs at
least $147+2b(R)+8d$ frame bits. This charges nine fixed caller bits,
27 for its value, a saved zero at the outer OR, both enclosing locations
at $b(R)$ bits each, and seven location bits plus one guard or zero per
selector. The callee costs at least 110: eight for its name, 27 for
its local, four fixed bits, five for locations 4 and 3, and two copies
of a 33-bit product. A 32-bit product saves two bits but its digit site
then costs at least five bits as above. Add six line bits and the
usual globals and input cursor.

The top two selector locations increase this floor by at least
$b(R)-7$ and $\min(7,b(R-1)-7)$. On the zero side use the exact child
index. On the one side the extra pending AND costs at least seven
location bits in addition to its saved guard. Consequently a
fourteen-variable lookup improving 730 bits at 53 inputs must have
$R<256$. To improve 744 bits at 54 inputs requires $R<513$ with
fourteen variables or $R<129$ with fifteen. The fourteen-variable
witness above has $R=904$ and $906$ respectively: native row-zero
runs use 735 and 744 bits.

A winning packed lookup at $(n,m)=(53,14),(54,14)$ or $(54,15)$
has $R>129$. Otherwise at most 130 distinct nodes occur through
the root. The ignored prefix consumes at least 79, the high names
at least nine, and the selector ANDs at least nine. One mask has
seven nested digit calls. This leaves at most 26 selector ORs.
Conversely there are at least seventeen selector ORs (one at the
root and at least two at every subsequent level by essentiality).
The six inner digit calls of one mask are distinct from every
outermost mask call by nesting depth. Hence at most ten distinct
mask calls fit.

Normalize the competing diagram as at 51 inputs. Its at most 26
high bodies cost at most $6m+20+6\le116$ characters each including
naming. Each five-input mask costs at most 307 by the 50-input
argument. Calls still cost at most four characters since the 26
high bodies and at most eighteen groups per mask fit in two-letter
names. With reads, NOT and entry the total is at most
$125+8+26\cdot116+10\cdot307=6219$. The shortest of the three
packed lookups has 7216 characters. As a check, the fourteen-input
table supported only on row $2^{14}-32$, padded to 53 inputs, gives
$R=129$ and lengths 155 and 7216 for diagram and lookup.

Thus at 54 inputs only fourteen retained variables can improve on
744 bits. At 53 inputs both top selector locations cost at least
eight bits. The last-digit descent therefore costs at least
$477+7+6+147+16+72+2=727$ bits, narrowing the interval to
727–730. An improving row must set every high selector bit to
zero: a one leaves an additional AND location of at least seven
bits, even allowing one bit for the zero-side child correction.

For fourteen retained variables the F and outer OR locations are
exactly $R+16$ and $R+17$. After the selector the index introduces
five fresh low names, the literal two, four multiplications and four
additions. The exponentiation, F call and outer OR complete the
seventeen nodes. None duplicates a selector, digit call or prefix
node. At 54 inputs the descent to the initial zero therefore uses
$486+7+6+10+223+1+b(R+17)=733+b(R+17)$ bits: the printing frame
has ten fixed bits including its initial value, and the forty AND
locations cost 223. Attaining 741 requires $R\le238$; attaining
742 or less requires $R\le494$. The 744-bit witness spends 743
bits on this descent.

At 53 inputs the same two locations replace $2b(R)$ in the
last-digit bound by $b(R+16)+b(R+17)$. For $130\le R<256$ the top
two selectors each cost eight bits on the required all-zero high
path. Thus a 727-bit witness needs $R\le238$, and a 728-bit
witness needs $R\le239$. For 727 all seven deeper selector locations
must also be below 128, since each additional location bit adds one
to the same live frame.

For fourteen retained inputs let $B=R+1-[2(n-14)+1]-9-6$.
Removing the ignored prefix, nine selector names and six inner
digit calls leaves this budget for selector ORs, selector ANDs
and distinct outermost mask calls. A winning lookup requires
$B\ge152$.

To see this, take budget 151 and the nine high selector levels in
order. Let $q$ count the final levels containing a constant residual
and $c$ indicate membership in that suffix. Start at width one.
For each transition $w\to t$ consider $2\le t\le2w-c$ and charge
$w+\max(1,t-w+c,\lceil w/t\rceil)$ nodes: each distinct AND can
pair with at most $t$ zero-children. Charge the final width $D$
for the mask calls. The sums of the high widths and of the AND
counts are each at least $D-1$, by summing $t-w\le w$ and
$t-w\le a$ over transitions with $a$ ANDs. Thus $D\le51$.
The high groups and at most ten groups per mask above the six
pooled bottom groups fit in two-letter names (seven per spelling
plus the outer variants as at 48 inputs).

Use the mixed-case high-body bound at every level, allowing all
signs and shapes. Its proof uses the constant suffix only to bound
guard chains; the number of low masks enters separately. With $r$
high levels remaining, add $(w-c)(26+6\min(r-1,q+1))$ to the
diagram ceiling, using the incoming-reference saving at 39 inputs.
For each width and cumulative node charge keep the largest sum.
At the end add $113(D-[q>0])+229$: a nonempty constant suffix
reaches a constant low mask, and 229 covers reads and NOT (125),
entry (8), the root reference correction (16) and bottom groups
(80). At budget 151 the maxima for $q=0,\ldots,8$ are
7188, 7108, 7145, 7153, 7135, 7095, 7019, 6925 and 6777.
All are below the 7216-character lookup at 53 inputs and the
7218-character lookup at 54.

Consequently $R\ge245$ at 53 inputs and $R\ge247$ at 54.
The exact enclosing locations now give **729–730 bits at 53 inputs**
and **742–744 bits at 54 inputs**. A 729-bit lookup needs
$245\le R\le255$.

Let $p$ count distinct six-digit prefixes of the seven-digit packed
masks. Charge $p-1$ additional nodes against $B$, since only one
prefix of that depth was charged before. Each prefix has forty
possible last digits, so $D\le40p$. Its mask integers lie in an
interval of forty consecutive values. Removing the low byte leaves
at most two values, including when the interval crosses a byte
boundary. The fixed mask offset is a multiple of 256.

This also bounds the competing diagram. The low byte supplies the
first eight truth entries because the mask stores them least
significant bit first. At remaining depth four the first halves
give at most $D$ distinct residuals and the second halves at most
$2p$. At depth three the first quarters give at most $D$ and the
other three quarters together at most $6p$. Fully normalize the
low groups above the bottom pool. As in the high-body count, there
is at most one group per distinct signed residual at its level.
At depth $k=5,4$ the grouped spelling fits $6k+6$ before naming,
so it costs at most 40 or 34 with the long-group overhead of four.
A short group plus six fits either bound. At depth three the pooled
spelling fits twenty before naming, hence costs at most 24.
The low groups therefore cost at most $98D+212p$ in total, with
the bottom pool charged separately as before. Through budget 162,
$D\le54$ and at most $162-D+10D+6\le654$ groups need names,
so the two-letter naming bounds still apply.

Repeat the width calculation using the lesser of this charge and
$113(D-1)$ when a constant mask occurs. Without a constant mask
use $113D$ for the latter term and zero guard length at every high
level. At budget 154 the resulting ceiling without a constant is
6996; with a constant the ceilings for $q=0,\ldots,8$ are 7124,
7170, 7202, 7197, 7185, 7151, 7067, 6963 and 6821. Thus
$B\ge155$. At budget 162 the same calculation excludes $p\ge11$
(the remaining selector and mask budget is then at most 152).

A 729-bit lookup at 53 inputs now requires $248\le R\le255$
and at most ten distinct six-digit prefixes. At 54 inputs a
742-bit lookup requires $250\le R\le494$.

At 53 inputs a 729-bit row also restricts the selected 32-bit mask
$u$, in packed integer order. Write $2^{32}+u=40x+j$, $0\le j<40$,
and count zero as one bit. The last-digit descent has no spare bits:
the enclosing locations each need nine, the top two selector
locations each need eight and the remaining seven each need at
least seven. Relative to 729 the digit contributes
$$2(b(x)-27)+2(b(40x)-33)+b(j)-1.$$
The two copies of $x$ and the two copies of the product are live
together, and the digit definition has site $j$. If the product
fits 32 bits, it equals $2^{32}-16$ and $j\ge16$, so the excess
is at least two. Otherwise every summand is nonnegative.
Consequently $107374183\le x<2^{27}$ and $j\in\{0,1\}$.
Only 53,687,090 mask values qualify. The seven deeper selector
locations must all be below 128.

At 54 inputs every row improving on 744 bits must likewise take the
zero side at all nine selectors. Even omitting the second selector's
extra location bit, the last-digit floor is
$486+7+6+147+18+72+1=737$ bits since $R\ge250$.
Taking any one side adds a pending AND location of at least seven
bits. The 32-bit product exception only increases this floor.

At 53 inputs the exact minimum is **730 bits**. Sharpen the
fully normalized low-group bound. A depth-$k$ group exposing an
ordinary mux has six mux characters, two delimiters and two tight
operands of length at most $3(k-1)$ each. With $g$ leading unary
guards the mux depth falls by at least $g$, while those guards add
at most $3g$. Including four for long-group naming gives
$6k+6-3g$. A short group plus naming costs at most twenty. A chain
ending in a literal, call or twin sum also saves at least three
against $6k+6$ for $k=4,5$: the sum has one literal or explicitly
grouped operand, costs at most twelve before naming, and each
leading guard costs at most three.

Pair each mask with its first half. Their depth-five and depth-four
allowances are 36 and 30. At least three characters can be saved
from this pair. A missing or unary-rooted depth-five group, or a
twin there, already gives that saving. For a grouped ordinary mux
use the actual first half of the representative that supplies its
body. If that tight operand fits six, it saves six against twelve.
Otherwise it is a flat AND chain. Its depth-four group is absent
or unary-rooted, giving the saving there. Charging a first half per
mask permits this discount even when different masks share it:
duplicating the half's charge bounds its single actual body.
The first byte costs at most 24 as before. Together the mask,
first half and first byte therefore cost at most $87D$.

In one forty-value interval the upper half is fixed unless the
interval crosses a multiple of $2^{16}$. With a fixed half, the
second byte has at most two values and the last two bytes are fixed:
the upper half and three later byte groups cost at most
$30+4\cdot24=126$. Across a half boundary the second byte is zero
or 255, both constant. The consecutive upper halves have at most
three nonconstant bytes between them: if the third byte wraps,
it too is zero or 255. This gives $2\cdot30+3\cdot24=132$.

Let $t$ be the number of distinct five-digit prefixes. Charge $t-1$
additional packed nodes, with $t\le p\le40t$. A five-digit prefix
spans 1600 consecutive mask values, still shorter than $2^{16}$.
The upper halves and their bytes again cost at most 132 per such
prefix. The second byte costs at most $2\cdot24$ per six-digit
prefix. Thus the low groups cost at most
$$87D+\min(132p,132t+48p).$$
In the preceding width recurrence require that selector nodes,
$D$ mask calls and $p+t-2$ additional prefix nodes fit budget
162, with $D\le40p$. Use the lesser of this low-group charge and
the earlier 113-character charge per nonconstant mask. The ceiling
without a constant is 6875. With a constant the ceilings for
$q=0,\ldots,8$ are 7032, 7108, 7145, 7183, 7195, 7155, 7085,
6973 and 6797. All are below 7216, ruling out every $R\le255$.
The twelve-variable witness on row zero attains 730 bits; its
2182-character lookup beats the 2397-character diagram.

At 54 inputs it suffices to test **row zero** for each competing
fourteen-variable lookup. Budget 162 still excludes a win against
7218 characters, so $R\ge258$. An improving row has all nine high
bits zero and $R\le512$. Changing the ignored inputs and the five
low bits to zero preserves the cost through selection of the mask:
all input values have width one, the ignored prefix starts with
zero, and the selector reads only high bits.

After selection the zero-row index evaluates to zero and its power
to one. While evaluating the second F argument, at most twelve
locations are live: outer OR, F, power, eight Horner operations and
one leaf. Each costs at most ten bits since the outer OR is at most
529. The 33-bit mask occurs at most twice (saved argument and frame
value). All other numerical operands are at most two. There are at
most thirteen saved operands including the frame value apart from
the mask: only the innermost operation can have both arguments
ready, and F already reserves one slot for the mask. Thus even
allowing both mask copies the total is at most
$499+9+120+66+26=720$ bits.

Inside F the suspended caller costs at most 21 bits. The callee has
at most five locations of at most four bits each, two local names
and a one-bit divisor argument. Its mask can occupy its local, its
value and one pending remainder. Every other numerical operand is
at most two on row zero (including both remainders). Allowing six
such values and nine fixed bits gives at most
$499+21+20+17+99+12+9=677$ bits. Returning the output bit also
fits. Both ceilings are below the proved 742-bit floor, so row zero
attains the minimum whenever the lookup improves on 744.

On this row let $e$ sum the location bits beyond seven at the seven
deeper selectors and the last-digit excess derived at 53 inputs.
The last-digit descent costs $740+e$ for $258\le R\le494$,
$741+e$ for $R=495$, $742+e$ for $496\le R\le511$ and $743+e$
for $R=512$. These increments come from the F and outer OR locations
$R+16,R+17$ and the top two selectors $R,R-1$. Thus a 742-bit
witness needs $258\le R\le494$ and $e\le2$. At $R=512$ a
743-bit witness needs $e=0$.

At 54 inputs the exact minimum is **742 bits**. Retain the final
fourteen variables. Start with 512 masks of value 24, writing each
32-bit mask least significant bit first in the truth table. For
$i=0,\ldots,68$ set $j=2i+256$ if $i<64$, and $j=2i$ otherwise.
Replace masks $j,j+1$ by $65800+i$ and $65869+(i\bmod46)$.
All fourteen retained inputs are essential. The padded diagram
measures 7221 characters and the projected lookup 7218, so the
lookup wins. Its outer selector has index 491. On row zero it
returns zero and peaks at 742 bits, attaining the lower bound.
This covers all 54 input names of the generator.
