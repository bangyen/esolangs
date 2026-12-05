# Bleh's worst source length

At one through four inputs exhaustive generation of 4, 16, 256 and
65,536 truth tables gives maxima of 91, 147, 233 and 321 characters.
The four-input lookup costs 325. From five inputs the exact maximum is the packed lookup's length $P$.

## Packing and pricing

Write $T=2^n$, $k=\min(\lfloor(n+2)/2\rfloor,\lceil\log_2(32n)\rceil)$
and $B=2^{n-k}$. A binary tree dispatches the first $n-k$ inputs to
one of $B$ leaves. Each leaf stores four successive answers in the low
nibble of a character from `@` to `O`. On a one, decoder stage $j<k-2$
skips $2^{k-j}$ native bits, half the remaining block. A zero keeps the
suffix. The final two inputs select one of the four low bits of its first
byte. Each input passes through a validator matching the bytes zero and one.

Number the $2B-1$ tree functions in heap order. Each name occurs twice,
in its definition and its incoming call. Charge the call punctuation to
the callee. Apart from names, the header and its terminator cost 48
characters, each branch costs 11, each leaf costs 15, and the literals
contain $T/4$ characters in total. Add the length of the shared decoder.
These counts depend only on $n$. Constants cost $4n+65<P$.
For every other table the generator emits the shorter of this lookup
and its diagram. When an input is ignored, the lookup can also pair it
with its neighbor and index a projected table. A one-bit split pattern
forces the ignored read in physical order. This candidate wins only when
shorter, so $P$ still bounds the result.

## Attainment

Use the [ordered-pair witness](bleh-workspace.md#joint-attainment).
At five, six and seven inputs its diagrams have 491, 791 and 1,153
characters, exceeding lookup lengths 397, 472 and 636. For larger $n$,
let $L$ be the largest power of two with $L+\log_2 L\le n$. The witness
has a branching node at every depth on its rightmost path. Every input
is essential, so pairing cannot shorten this witness. The witness
has $T/(2L)$ distinct branching pairs. Their ancestors are distinct
branching nodes too. These $M=T/L-1$ nodes each have a distinct alias,
a definition and at least one incoming call. They contribute at least
$15M$ fixed characters plus twice the sum of their name lengths.
Direct integer pricing gives $15M\ge P$ for $8\le n\le23$.

The $i$th shortest letter name has length at least $\log_{52}i-1$.
Summing and integrating $\ln x$ gives a total of at least
$M(\log_{52}M-1-1/\ln52)$. Since $\log_2 M\ge L-1$ and $\log_2 52<6$,
the diagram exceeds $M(11+L/3)>T/3$. Direct pricing gives $3P<T$
for $24\le n<64$. From 64 inputs, $B\le T/(32n)$, and each g-name has
at most $2+(n+1)/3$ characters. The wrappers take under $30B$.
The decoder's wildcard pairs take under $4\cdot2^k\le256n$ characters.
Its other text and the header fit in $200(n+1)^2$ (at most $n$ stages,
each with three decimal indices of at most $n$ digits, plus the final
two fixed functions). Hence
$P\le T/4+B(4n/3+40)+256n+200(n+1)^2<T/3$.
The last two terms sum to less than $T/1000$ at 64 and grow by less
than a factor of two thereafter. Thus the witness selects the lookup
at every arity from five.

## Execution and written workspace

The packed program takes $15n+7+2s$ steps on an input with $s$ one
bits. From one selector call to the next, forcing the checked input,
updating both thunks and matching both functions takes 15 transitions
on zero. A one retries both matches. Entry takes one step, the nullary
leaf two and the final debug call four. All ones attains $17n+7$.

For the [diagram](bleh-workspace.md), parity attains the workspace
maximum through five inputs. For the packed path write $F=16\cdot2^k$
for the full literal's workspace in bits. Each of its $2^k/4$ characters
becomes eight native bits, each represented by an eight-bit character.
Let $b(a)=\max(1,\operatorname{bitlength}(a))$. Stage $j$ in the decoder
has outer address $a_j=2(n-k+j)$ and name cost $N_j$ in bits
(`b0`, …, `b{k-2}`, then `l` or `h`). Put

$$
V=\max(N_{k-2}+24,\max_j(N_j+b(a_j)+1)),\qquad
K=\max_j(N_j+2b(a_j)+2b(a_j+1)+10).
$$

The control peak is $F+V$. Evaluating a stage call retains its callee
name, `r`, the argument `t` and the environment binding `t`.
Matching holds its own name, outer address and one-bit branch index.
The continuation peak is $F+K$ while forcing the input primitive. Two
updates and two pending matches hold both addresses twice, the validator
name and two indices. Above the decoder the payload is absent and a name
has at most $2+(n+1)/3$ characters. Those frames, the final one-bit debug
call and the byte validator all fit below the decoder peaks.

Completed read pairs occupy 8 bits for the selected bit and 64 for the
raw byte. Immediately before the final checked read returns, its outer
thunk still holds the read name, bound name and suffix ($16+F$ bits).
The inner byte has returned. No earlier read has more occupied slots
or a longer suffix. Including stored addresses the heap peak is
$72n+8+F+\sum_{a<2n} b(a)$. The next address and cursor contribute
$b(2n)+b(n)$. A zero suffix preserves the whole literal at every stage
and reaches every component peak in the same run.

At five inputs packed workspace peaks at 863 bits, below parity's 906.
Direct comparison gives a larger packed peak for $6\le n<24$. From 24
inputs $F\ge512n$. The diagram's two control terms sum to at most
$233+16(n+1)+5b(2n)+11$, since even its largest alias has at most $n+1$
letters. Its heap costs $128n$ plus the same address sum. The packed
peak therefore dominates for every $n\ge6$.

A paired lookup has $m$ selectors and $n-m$ extra reads. Forcing each
extra read costs 13 transitions on zero and 14 on one. Its one-bit
pattern forces the validator and matches either result on the same
branch. The remaining selectors cost the usual 15 or 17, so the total
is at most $17n+7$.

The projected payload $F'$ is at most $F/2$. Only one selector's reads
are pending at a time, and each finished pair costs 72 bits. A single
pending pair uses at most $F'+16+64$. If both reads are pending, only
one has started its raw input, so together they use at most $2F'+32+64$,
within the ordinary heap ceiling. The addresses and cursors still fit
in the same totals. For control and continuation let $b=b(2n)$ and let
$M=8(2+(n+1)/3)$ bound each function name. The extra argument adds
one address to a pending match and one read name to a call. Thus
control is at most $\max(128,F'+M+\max(32,2b+1))$ and continuation
at most $\max(128,F'+M+5b+10)$. Pairing starts at six inputs, where
$F/2\ge16n\ge M+\max(32,5b+10)$. Neither component exceeds $F$.

## Best-case bounds

Either constant has minimum length $4n+65$ and runs in the minimum
$11n+6$ transitions on the all-zero row. Each input contributes one
`2();` statement to the flat block. The header, block delimiters and
literal print occupy 65 characters.

In a decision diagram follow one path to a print. Each level has a
distinct read call, either the statement `2();` or the argument
` 2()`. The diagram retains the same header, main declaration and
literal print; even a single branch definition exceeds the flat block's
delimiters. In either packed form follow a prefix path, one leaf and
successive decoder stages. Each physical input has a distinct `r()`
with a preceding separator, including both arguments in a paired read.
The header and final two debug handlers alone exceed 65 other characters.

A checked zero read takes ten transitions before its result is returned
to its caller. Two enter the nullary reader, one calls its validator,
one forces the pending input, and two enter and execute the input
primitive. Two update the thunk and resume the validator; the last
two match the zero and evaluate its literal. A one adds a match retry.
The constant uses one more transition per read to advance the sequence,
one to enter main, one to open the sequence and four to print.

A diagram's statement read likewise advances a sequence. A matched
argument must update its own thunk and resume the pending outer match.
Either costs at least eleven transitions per byte. Besides main and the
four print transitions, the diagram must enter its root function. Packed
programs use the same validator with single-bit result literals. Every
argument, including an ignored one in a paired pattern, is forced and
updated separately. Main, selector dispatch and the final debug call
supply the remaining transitions.

Exhaustive native execution through three inputs gives workspace minima
of 351, 433 and 500 written bits. On row zero the unary constant attains
351; returning the final input attains 433 and 500. At four inputs the minimum is 568 bits, again attained by returning
the final input. Packed programs start at five. On any nonconstant
diagram path at least one checked read is a matched argument: skipping
every decision would send every row to the same print. The four raw
bytes and the extra checked byte therefore leave five 64-bit heap
values at addresses zero through four, costing at least 329 bits.
Literal print requires 128 control and 105 continuation bits; the
fresh address and input cursor cost three each. The last-input run
attains all these floors. Either constant costs 603 bits: its control
and continuation peak at 160 and 175, heap at 262 and cursors at
three each. Changing the input digits changes neither their width
nor the width of the validator's branch index.

For all arities let $A(n)=\sum_{i=0}^{n-1}\max(1,\operatorname{bl}(i))$.
Minimum workspace is $A(n)+64n+O(\log(n+1))$ bits. Every checked
read passes the input primitive as a fresh thunk to the validator.
It finishes as eight bit characters stored at 8 bits each. All $n$
raw-byte cells persist, distinct even in the paired packed layout;
their addresses alone cost at least $A(n)$.

For the upper bound return the last input. Its diagram has one
nonconstant node per level. Each of the first $n-1$ calls reads as a
statement and tail-calls the next node. Only the last call matches a
read argument. Thus the heap has $n+1$ cells with empty environments;
each payload costs at most 64 bits even before forcing (the primitive
call costs 56). The additional address costs $O(\log(n+1))$ bits.
No two statement frames nest. Each holds two short expressions, with
at most one successor name of $O(\log(n+1))$ characters. The validator
and final match add boundedly many frames and addresses of the same
width. Control, continuation and both cursors therefore add only
$O(\log(n+1))$ bits.

The diagram has $O(n\log(n+1))$ characters. The packed forms keep at
least $\lceil n/2\rceil$ selectors even after pairing; across all leaves
their literal payloads contain at least $2^{\lceil n/2\rceil}/4$
characters. The diagram wins for all sufficiently large $n$. The following ranges simplify the exact minimum.

For $5\le n\le2^{21}$ the last-input projection attains exactly
$$
64(n+1)+A(n+1)+233+b(n+1)+b(n).
$$
Here $b$ is bit length. The nonconstant diagram floor at four inputs
applies verbatim: at least one matched read, all raw bytes, and the
literal print. The projection assigns one node per level, with ids from 2 through
$n+1$. Four bijective base-52 letters cover these ids, and the largest
stored address before the final match is $n-2$. A skipped stage holds a
two-expression sequence: its read alias and successor cost at most
$8+32+8$ bits. Its frame adds a one-bit index, and the validator adds
at most $9+2\cdot21$ bits. The final matched stage uses the one-letter
alias `b`; its continuation costs at most $18+2b(n-1)+2b(n)\le104$: the two
pending matches and two updates each retain their respective address once. All fit
within the print's 128 control and 105 continuation bits. The heap
and cursor floors are attained as above. A constant retains the flat
sequence ($8n+128$ bits) in both control and continuation; this more
than covers the one fewer heap cell and smaller fresh cursor.

For 5–31 inputs compare the projection's source length with
`packed_size(n)` and, from six inputs, the folded layout with
$\lfloor n/2\rfloor$ paired reads and one final single read for odd
$n$. Both prices exceed or equal the diagram length. From 32 through
4,194,303 the diagram's header, final branch and single skipped definition
per level cost at most $100+32n$ characters. The packed literal lower
bound above already exceeds this.

Any packed run ends with at least $72n+A(2n)$ heap bits and cursors
of widths $b(2n)$ and $b(n)$. When $k\ge3$, its first decoder match
holds the entire literal in control and again in the continuation
while forcing the first argument. Each peak costs at least 128 bits,
so the packed lower bound exceeds the formula for every $n\ge5$.
The only smaller suffix here occurs at six inputs with three paired
selectors. For each of the eight before/after pattern combinations,
run the 64 input rows on the three-selector lookup with an all-zero
word table. The smallest workspace is 758 bits, above the projection's
minimum. Substituting another word changes only payload bit values:
the selector inputs fix every slice length and the final debug result
is always one bit. For $2^{21}<n<2^{22}$ add one bit to the displayed minimum.
The projection still uses four-letter names or shorter. Its skipped
continuations cost at most $48+1+9+2\cdot22=102$ bits. In the final
match both addresses have width 22, and the two pending matches and
updates occupy exactly $18+4\cdot22=106$ bits. Every diagram matching
the final read pays at least this much: its addresses are at least
$n-1,n$ and its function name takes at least one letter. Skipping that
read retains the sequence containing the literal print, already over
106 bits. The constant and packed floors above also cover the extra bit.

For $n\ge2^{22}$ only three witnesses are needed: return the first,
penultimate or last input. Price each projection on row zero. The
minimum is the least of their three prices; ties may use either witness.
Here is the formula without materializing a truth table. Number stages
from zero and let $j$ be the projected position. Each price is
$$
64(n+1)+A(n+1)+b(n+1)+b(n)+V+K.
$$
Start $V=128,K=105$ for print and take componentwise maxima over the
following stage terms. At stage $i$ let $N_i$ be the name cost in bits:
eight times the bijective base-52 width of $j-i+2$ for $i\le j$, and
eight times $1+\operatorname{digits}_{10}(i)$ thereafter. The fresh
address is $a=i+[i>j]$.

| Stage | Control terms | Continuation term |
| --- | --- | --- |
| $i=j$ | $N_i+8,\ N_i+b(a)+1,\ 9+b(a+1)$ | $N_i+10+2b(a)+2b(a+1)$ |
| $i\ne j$ | $N_i+1,\ S,\ 9+b(a)$ | $S+10+2b(a)$ |

The skipped sequence costs $S=8+N_{i+1}+8[i+1=j]$, or $136$ before
print. Its pending frame adds one index; the validator adds a one-letter
name, a second index and two copies of its address. In the matched case
the outer match and update replace the sequence frame. Both branch
indices have width one on either input. All other primitive controls
and frames fit within the print terms.

To see why three suffice, follow any nonconstant diagram run and let
$j$ be its last matched read. Everything after it is constant: skipping
equal children down to a literal gives a constant subtable. At every
level through $j$ there is a nonconstant node on the path. Bottom-up
allocation therefore gives that node id at least $j-i+2$. Projecting
input $j$ can only shorten these names and decrease the addresses.
After $j$ the constant names have the same widths. At stages that keep
their read type every term can only decrease, including the successor
call in a skipped sequence.

If an earlier match becomes a skip, its projected successor name costs
at most the original matched name $N$ (ids decrease toward $j$).
The new sequence costs at most $N+16$, versus control at least $N+8$
in the original. Its continuation costs at most $N+26+2b(a)$, versus
at least $N+10+2b(a)+2b(a+1)$ for the original match at an equal or
larger address. The new nullary dispatch and validator controls fit
under the old matched controls or print. Thus changing any number of
matches raises the two component maxima by at most 8 and 16 bits.
Removing even one checked heap cell saves at least 64 bits. With no
changed match the projection attains or improves every component.

If $j<n-2$, the last two stages are constant skips. They already
realize the largest constant name, successor name, sequence and
validator address among the first-input projection's skips (take the
maximum of the two stages for each term). The first-input match has
one-letter name and addresses zero and one, within the print floors.
Thus the first projection costs no more than any projection in this
range. The other two positions give the remaining witnesses.

All three diagrams win their source races here. With at most two
definitions per level and names of at most $b(n+1)+1$ characters,
each is shorter than $200n(b(n+1)+1)$ characters, below the packed
literal floor $2^{\lceil n/2\rceil}/4$ throughout this range (the latter
doubles every two inputs). Constants and packed runs also lose the
workspace comparison. The last projection has $V+K\le
300+24b(n+1)$ by the stage terms. A constant's flat control alone
costs $8n+128$, covering that overhead and the missing heap cell,
address and cursor bit. The packed heap alone has $8n-64$ more
payload bits and at least as many address bits; its cursors are
at least as wide.
