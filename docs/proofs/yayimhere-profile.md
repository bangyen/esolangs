# Yayimhere-like esolang II resources

Let $n$ be the input count. A nonconstant symmetric table has $n+1$
output bits in set-count order. Each list cell $r\,b\,(r\,d)$ supplies
its head $b$ and tail $d$ to its selector. The head is one atom: i or r.
Given output arms $L,R$, $i\,L\,R\,p$ reaches $L\,R\,p$, and
$r\,L\,R\,p$ reaches $R\,p\,L$. Both arms tuck the unused sibling
and remaining list into the existing junk after the output terminator.

Write $H_1=T\,\mathrm{done}$ and $H_{i+1}=O H_i$ with $Txy=yx$ and
$O=B W(C B)$, so $O h f=f(h f)$. Apply $H_n$ to the step, initial list
and junk i. The step reads one input digit, whose Church numeral (49 or
50) applies $Cxyz=xzy$ to i that many times. $C$ undoes itself, so an odd
count leaves one swap and an even one none. Zero keeps the
cursor; one supplies its tail and puts the unused head into the junk.
After all reads, done selects the output arm. No selected branch forces
the junk, and no input tail is read beyond the last digit.

The spelling costs $32n+843$ characters, independent of the bits: each
extra reader adds 26 characters and each extra cell six. At one input the generator uses the direct tree. The six nonconstant
two-input profiles all fit in 907 characters. The set-count route
continues to handle symmetric inputs from two, without constructing
their decision tree.

For other tables from three inputs, the tree plan compares two output
spellings. Its direct leaves carry full output terms. A shared tree
instead leaves one emitter argument below its selector arguments.
At the leaf, i takes the zero arm and r rotates the one arm to the
head. Both arms preserve the unused continuation in junk. The shared
leaves cost 21 characters and the emitter adds 646 once.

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
| $\mathrm{step}\,f\,d\,j$ up to $f$, on bit $b$ | $894+117b$ | $468+59b$ | $51+b$ |
| $\mathrm{done}\,d\,j$ to halt on output $v$ | $15293-99v$ | $7423-35v$ | $306+v$ |

At every step the continuation receives exactly the selected cursor,
opaque junk, next input and original output receiver. Thus the rows compose
for any input order. The program starts with three peels. The $n-1$
outer readers cost $55-1+3$ each, and the base reader costs $15-1$.
At step entry three arguments are already on the stack; at done entry two
are. Summing gives $15251+948n+117j-99v$ steps for $j$ ones.
A tree node takes 706 or 719 steps, a skip 50 and a crossed pair at most
2,002 for two bits; the shared emitter adds at most 90. So every route
runs in $O(n)$ steps.

## Pair tree

Any table may instead ship as a balanced tree of pairs: a node is
$r\,L\,(r\,R)$, so applied to $f$ it reaches $f\,L\,R$, and a leaf is
i or r. The program is Church $n$ applied to the picker, then the leaf
selector, the tree and junk i. Church $n$ is spelled in binary from 2 by
doubling (26 characters) and successor (50). Each picker reads one digit
and swaps continuations as above; the kept half becomes the data and
the other joins the junk. The leaf selects its output arm as a list
head does. A table with ignored inputs may instead build the tree over its
essential inputs and read each run of ignored ones with a skip, which
puts the digit in the junk and keeps the tree; with two or more picker
runs the picker is bound once: $W(r\,g\,(B\,B\,f))\,p=f\,p\,(g\,p)$ puts a run
$f$ before the rest $g$. On shipped programs at eight
inputs an ignored input adds 66 to 148 characters over the seven-input
table's program, against about 290 for a real one (three random tables,
every position). The skip costs more than it saves at four. The generator ships the shortest of these
and the selector,
so through five inputs the size is $6T+26\operatorname{bl}(n)+50\operatorname{bit\_count}(n)+947$
where the pair tree ships.

No reduction inspects the tree except the final leaf, and the balanced
shape fixes every address, so a row's steps and allocations depend on
$n$ and that leaf alone (checked on every row of a random table against
the constant ones through $n=9$). A zero digit costs one more step than a
one and leaf 0 more than leaf 1, so the worst is the all-zeros row with
leaf 0: $15097+1166n+24\operatorname{bl}(n)+80\operatorname{bit\_count}(n)$
steps, measured at $n=3..9$.

From six inputs a leaf codes the last $h=1$ or 2 inputs' rows. Its decoder
turns each of those inputs into a selector, $s\,x\,y=x\,y$ on 0 and $y\,x$
on 1, and applies the code to fixed arguments holding the selectors and the
output arms. Codes rearrange and copy their arguments and end on an arm with
the same number left over, which the arm puts in the junk. Two-row codes are
one character each, so the tree costs $3T$ and the decoder 100 more than
before. Four-row codes have one to three, so the tree costs at most $2T$ and
the decoder 296 more; a full table of three-character codes attains it from
nine inputs. Below, the cheaper form is the two-row one, of one size.

The $m=n-h$ picked inputs cost what they did, and the rest depends on the
code and last inputs alone. The dearest are 10 on input 1 and 0110 on
inputs 01 (every code and last row at $n=6, 7$), so the worst row costs
$1166m+24\operatorname{bl}(m)+80\operatorname{bit\_count}(m)$ steps plus 16,611
or 22,298.

## States

A table few states answer may ship as one reading term repeated. State $j$ of
$k$ is $S_j\,a_1\cdots a_k\,c=a_j\,c\,U$, where $U$ applies the other arguments
to each other, and $T_j=\lambda c.\,c\,h\,l$ holds the states a 1 and a 0 go to.
The step is

$$\mathrm{STEP}\,f\,s\,J\,t=t\,(\lambda c\,t'.\;s\,T_1\cdots T_k\,(c\,C\,G)\,f\,J\,t'),
\qquad G\,a\,b\,u\,f\,J\,t'=f\,a\,(b\,u\,J)\,t'.$$

The state picks $T_j$, which hands $h$ and $l$ to $G$, swapped by an odd digit.
So $f$ gets the state the input chose and the other joins the junk with $U$.
Church $m$ repeats STEP over a run of $m$ inputs, and a run of ignored ones
repeats the skip. The last $f$ applies the state to a row of leaves
$T\,\mathrm{i}$ and $T\,\mathrm{r}$, whose atom selects the shared output arms.
Two adjacent ones take 1,069 characters at twelve inputs, against 9,613.

The states are spelled by $B\,X\,a\,b=X\,(a\,b)$, which merges two arguments
ahead of the one kept for 6 characters, and
$B\,B\,X\,a\,b\,c=X\,a\,(b\,c)$, past it for 12. The step reads one digit and
applies a fixed term to $k$ states, so a run takes $O(n)$ steps: at twelve
inputs 28,030 for two adjacent ones, where the pair tree took 31,241.

## Workspace

A step allocates a bounded number of nodes, so a run holds $O(n)$ beside
the $O(T)$ source nodes. A reference takes $O(n)$ bits, as the source has
$O(T)$ characters. The argument stack holds at most 20
references, or a walk's states and a constant more, and the input's $n$ bytes add a constant each. The total is $O(n^2)$ bits.
