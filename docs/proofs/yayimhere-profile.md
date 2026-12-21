# Yayimhere-like esolang II resource maxima

Let $n$ be the input count. A nonconstant symmetric table has $n+1$
output bits in set-count order. Each list cell $r\,b\,(r\,d)$ supplies
its head $b$ and tail $d$ to its selector. The head is one atom: i or r.
Given output arms $L,R$, $i\,L\,R\,p$ reaches $L\,R\,p$, and
$r\,L\,R\,p$ reaches $R\,p\,L$. Both arms tuck the unused sibling
and remaining list into the existing junk after the output terminator.

Write $H_1=T\,\mathrm{done}$ and $H_{i+1}=O H_i$ with $Txy=yx$ and
$O=B W(C B)$, so $O h f=f(h f)$. Apply $H_n$ to the step, initial list
and junk i. The step reads one input digit, whose positive Church numeral
(1 or 2) chooses a branch by swapping continuations. Zero keeps the
cursor; one supplies its tail and puts the unused head into the junk.
After all reads, done selects the output arm. No selected branch forces
the junk, and no input tail is read beyond the last digit.

The spelling costs $32n+881$ characters, independent of the bits: each
extra reader adds 26 characters and each extra cell six. At one input the generator uses the direct tree. The six nonconstant
two-input profiles all fit in 945 characters. The set-count route
continues to handle symmetric inputs from two, without constructing
their decision tree.

For other tables from three inputs, the tree plan compares two output
spellings. Its direct leaves carry full output terms. A shared tree
instead leaves one emitter argument below its selector arguments.
At the leaf, i takes the zero arm and r rotates the one arm to the
head. Both arms preserve the unused continuation in junk. The shared
leaves cost 27 characters and the emitter adds 668 once.

The unwrapped shared tree peaks at 743 characters at height three.
Only parity and its complement attain 743, and both use the set-count
route at the root. The asymmetric maximum is 681. At height four a
pair of height-three maxima reverses its children and takes a cross
of cost at most 1127. Pairing a maximum with a second-best child
attains 1493. Three such distinct maxima pair cyclically, giving
the recurrence `M[n] = 69 + 2M[n-1]` from height five. A skip or
cross has smaller cost. The shared wrapper adds 670 including the
original two characters. Its bound exceeds the list price, and the
cyclic witnesses are large enough to select the shared emitter.


## Execution

The [native fragment check](../../src/esolangs/languages/yayimhere_like_esolang_ii/tests/test_yayimhere_like_esolang_ii.py)
runs each fragment with opaque continuations and junk. Its step counts
include peeling the applications written in the fragment. An application
already on the argument stack saves one peel.

| Fragment at entry | Steps | Applications allocated | Other nodes allocated |
| --- | ---: | ---: | ---: |
| $O\,h\,f$ up to $f$ | 55 | 29 | 0 |
| Its pending $(i\,h)\,f$ up to $h$ | 3 | 0 | 0 |
| $T\,\mathrm{done}\,f$ up to $f$ | 15 | 6 | 0 |
| $\mathrm{step}\,f\,d\,j$ up to $f$, on bit $b$ | $272+141b$ | $132+70b$ | $3+b$ |
| $\mathrm{done}\,d\,j$ to halt on output $v$ | $15317-99v$ | $7435-35v$ | $306+v$ |

At every step the continuation receives exactly the selected cursor,
opaque junk, next input and original output receiver. Thus the rows compose
for any input order. The program starts with three peels. The $n-1$
outer readers cost $55-1+3$ each, and the base reader costs $15-1$.
At step entry three arguments are already on the stack; at done entry two
are. Summing gives $15275+326n+141j-99v$ steps for $j$ ones. The all-ones
row of the parity profile ending in zero attains $15275+467n$.
The tree costs at most $15243+139n+496\lfloor(n-1)/2\rfloor$:
a crossed selector takes at most 774 steps for two bits and must leave
one remaining bit. The shared tree adds at most 118 steps: the
selectors leave the extra emitter argument alone until the selected
leaf. The tree attains 15,382 at one input. From two the list still
attains the execution bound.

## Pair tree

Any table may instead ship as a balanced tree of pairs: a node is
$r\,L\,(r\,R)$, so applied to $f$ it reaches $f\,L\,R$, and a leaf is
i or r. The program is Church $n$ applied to the picker, then the leaf
selector, the tree and junk i. Church $n$ is spelled in binary from i by
doubling (26 characters) and successor (50). Each picker reads one digit
and swaps continuations as above; the kept half becomes the data and
the other joins the junk. The leaf selects its output arm as a list
head does. A table with ignored inputs may instead build the tree over its
essential inputs and read each run of ignored ones with a skip, which
puts the digit in the junk and keeps the tree; with two or more picker
runs the picker is bound once by abstraction. On shipped programs at eight
inputs an ignored input adds 70 to 192 characters over the seven-input
table's program, against about 400 for a real one (three random tables,
every position). The skip costs more than it saves at four. The generator ships the shortest of these
and the selector,
so through five inputs the size is $6T+26\operatorname{bl}(n)+50\operatorname{bit\_count}(n)+1003$
from three inputs, where it undercuts every tree maximum, and it is
never chosen at one or two inputs.

No reduction inspects the tree except the final leaf, and the balanced
shape fixes every address, so a row's steps and allocations depend on
$n$ and that leaf alone (checked on every row of a random table against
the constant ones through $n=9$). A one digit costs one more step than a
zero and leaf 0 more than leaf 1, so the worst is the all-ones row with
leaf 0: $15149+553n+24\operatorname{bl}(n)+80\operatorname{bit\_count}(n)$
steps, exact through $n=16$. It exceeds the tree's $15275+467n$ from
three inputs.

From six inputs a leaf codes the last $h=1$ or 2 inputs' rows. Its decoder
turns each of those inputs into a selector, $s\,x\,y=x\,y$ on 0 and $y\,x$
on 1, and applies the code to fixed arguments holding the selectors and the
output arms. Codes rearrange and copy their arguments and end on an arm with
the same number left over, which the arm puts in the junk. Two-row codes are
one character each, so the tree costs $3T$ and the decoder 162 more than
before. Four-row codes have one to three, so the tree costs at most $2T$ and
the decoder 472 more; a full table of three-character codes attains it from
nine inputs. Below, the cheaper form is the two-row one, of one size.

The $m=n-h$ picked inputs cost what they did, and the rest depends on the
code and last inputs alone (every code and row, $n\le9$). The dearest are
10 on input 1 and 0110 on inputs 01, so the worst row costs
$553m+24\operatorname{bl}(m)+80\operatorname{bit\_count}(m)$ steps plus 15,633
or 17,180. A run allocates 235 or 986 more applications and 3 or 19 more
other nodes than one-row leaves, and holds at most 20 stack references, so the
bound below covers it with those constants.

The run allocates at most $A=7348+275n+13\operatorname{bl}(n)+41\operatorname{bit\_count}(n)$
applications and $M=310+4n$ other nodes. With
$w=\operatorname{bl}(L+A+M)$ for source length $L$, and at most 13
stack references, 257 force references, the head and the tail live, any
folded pair tree stays within $A(9+2w)+M(57+2w)+272w+n$ bits. For a full
pair tree ($L=6T+26\operatorname{bl}(n)+50\operatorname{bit\_count}(n)+1003$),
every address is fixed by $n$ and the input row. At $n=3..12$ the exact peak
is attained on leaf 0 at row `111` ($n=3$: 270,927), `0011` ($n=4$: 279,814),
`00000` ($n=5$: 291,700), `01...1` ($n=6..7$: 307,213 and 326,450) and
`001...1` ($n=8..12$: 339,260, 361,836, 384,967, 414,878, 441,959). From
$n=13$, $6T+A+M<8T$ fixes $w=n+3$ for all runtime and upper-tree addresses.
Since the `00` subtree spans $[4.5T, 6T]\subset[4T, 8T)$, row `001...1` keeps
every tree reference at width $w$ while maximizing bit-1 allocations, attaining
$(554n+26\operatorname{bl}(n)+82\operatorname{bit\_count}(n)+2)w+17362n+117\operatorname{bl}(n)+369\operatorname{bit\_count}(n)+125183+I+\mathrm{args}$,
where $I=(n+1)\operatorname{bl}(n)-2^{\operatorname{bl}(n)}+2$ and
$\mathrm{args}=12w, 12w+1, 13w$ for $\operatorname{bit\_count}(n)=1, 2, \ge 3$
(verified exactly through $n=21$).

## Workspace

The [tree proof](yayimhere-workspace.md) covers the original tree.
The list on 0110 and input 11 attains 259,568 bits at two inputs.
For the shared tree, the emitter and wrapper add at most 59
application nodes, with no extra input, numeral or output nodes.
The selectors carry one extra pending reference. Charging 125
additional references and 649 fixed bits covers the new allocations
and the emitter's argument stack. The maximum address width uses the
actual emitted source length, the original allocation allowance
`7709+70n+253k`, and the 59 added nodes, where `k=floor((n-1)/2)`.
This is an upper bound for the shared route.
To compare the finite list cases, generate one list filled with i and one
filled with r at each arity. Run every input row to halt in the native
interpreter, sampling WrittenState initially and after each step.
Changing an unselected literal preserves every address, written node and
opcode reached. Hence these two lists cover every possible profile for
each row, and parity or its complement realizes either selected literal.

| Inputs | Largest list peak in bits | Original tree's $P$ in bits |
| ---: | ---: | ---: |
| 2 | 259,568 | 259,568 |
| 3 | 266,758 | 272,669 |
| 4 | 274,012 | 289,391 |
| 5 | 282,683 | 312,548 |
| 6 | 290,123 | 330,321 |
| 7 | 297,470 | 359,438 |
| 8 | 304,896 | 379,291 |

Every list peak is below the original tree's $P$. The ledger's maximum is
lower at three inputs, 270,927 exact, and the pair tree's $P$ is higher from
six: 378,655, 390,688 and 427,798 at six through eight on the ledger's
witnesses.

Including the four initial runtime nodes, the fragments allocate at most
$A=7412+231n$ applications and $M=311+4n$ other nodes. Every reference
therefore fits $w=\operatorname{bl}(32n+881+A+M)$ bits. The argument stack
holds at most twelve references (including the carried list, junk, input
and receiver); the head and output tail add two. Force frames are empty,
and the $n$ input bytes occupy one bit apiece. An application costs at
most $9+2w$ bits. Each other node costs at most $57+2w$, including its
opcode, references and payload (an input index fits $w$, a count fits
nine bits, and the single successor's fixed size is below this bound).
The total is at most $Q=A(9+2w)+M(57+2w)+14w+n$.

At eight through fifteen inputs direct substitution puts $Q$ below the
tree maximum. From sixteen, $w\le10+\lfloor n/4\rfloor$: the first four
lengths fit fourteen bits, then each block adds 1,068 nodes while the
address capacity doubles. The tree's two-zero witness costs at least
$(13765+389n)(n+9)+81438+796n$, using at least $(n-4)/2$ crossings in
the tree formula. Substituting $10+n/4$ into $Q$ gives a smaller quadratic
at sixteen with smaller derivative and leading coefficient thereafter.
