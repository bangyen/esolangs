# Yayimhere-like esolang II resources

Let $n$ be the input count. The table ships as a balanced tree of pairs: a
node is $r\,L\,(r\,R)$, so applied to $f$ it reaches $f\,L\,R$, and a leaf is
i or r. The program is Church $n$ applied to the picker, then the leaf
selector, the tree and junk i. Church $n$ is spelled in binary from 2 by
doubling (26 characters) and successor (50).

Each picker reads one input digit, whose Church numeral (49 or 50) applies
$Cxyz=xzy$ to i that many times. $C$ undoes itself, so an odd count leaves one
swap and an even one none. The kept half becomes the data and the other joins the
junk. After all reads the leaf is one atom: given output arms $L,R$,
$i\,L\,R\,p$ reaches $L\,R\,p$, and $r\,L\,R\,p$ reaches $R\,p\,L$. Both arms
tuck the unused sibling into the junk after the output terminator, no selected
branch forces the junk, and no input tail is read beyond the last digit.

A table with ignored inputs may instead build the tree over its
essential inputs and read each run of ignored ones with a skip, which
puts the digit in the junk and keeps the tree; with two or more picker
runs the picker is bound once: $W(r\,g\,(B\,B\,f))\,p=f\,p\,(g\,p)$ puts a run
$f$ before the rest $g$. The skip costs more than it saves at four inputs. The
generator ships the shortest of these, so with one row a leaf the size is
$6T+26\operatorname{bl}(n)+50\operatorname{bit\_count}(n)+947$ or less.

## Execution

The [native fragment check](../../src/esolangs/languages/yayimhere_like_esolang_ii/tests/test_yayimhere_like_esolang_ii.py)
runs each fragment with opaque continuations and junk. Its step counts
include peeling the applications written in the fragment.

| Fragment at entry | Steps | Applications allocated | Other nodes allocated |
| --- | ---: | ---: | ---: |
| $\mathrm{pick}\,f\,(r\,a\,(r\,h))\,j$ up to $f$, on bit $b$ | $1136+13b$ | $591+7b$ | $51+b$ |
| $\mathrm{skip}\,f\,d\,j$ up to $f$ | 168 | 85 | 2 |
| $\mathrm{done}\,v\,j$ to halt on output $v$ | $15259-99v$ | $7406-35v$ | $306+v$ |

At every step the continuation receives exactly the kept half, opaque junk, next
input and original output receiver. Thus the rows compose for any input order.
No reduction inspects the tree except the final leaf, and the balanced
shape fixes every address, so a row's steps and allocations depend on
its ones and that leaf alone. The worst is the all-ones row with leaf 0:
$15097+1179n+24\operatorname{bl}(n)+80\operatorname{bit\_count}(n)$
steps, measured at $n=3..8$. So every route but
[leaves as arguments](#leaves-as-arguments) runs in $O(n)$ steps.

## Two rows a leaf

A leaf may instead answer for the last input's two rows. Its decoder turns that
input into a selector, $s\,x\,y=x\,y$ on 0 and $y\,x$ on 1, and applies the leaf
to $L\,s\,C\,D\,E\,F$ and a printer, where $L\,x\,y\,z=z\,x\,y$ and
$C\,x=x\,U\,D$. $D$ prints a 1, and $U$, $E$ and $F$ a 0; an arm first joins the
arguments left over, four for $U$ and $D$, three for $E$ and two for $F$, to
the junk. Then

$$\begin{aligned}
\mathrm{e}&\to F\,s\,(C\,D\,E), & \mathrm{i}&\to D\,s\,C\,E\,F, \\
\mathrm{m}&\to C\,L\,s\,D\,E\,F\to s\,U\,D\,s\,D\,E\,F, &
\mathrm{r}&\to s\,C\,L\,D\,E\,F\to
\begin{cases}D\,U\,D\,E\,F & s=0\\ E\,C\,D\,F & s=1\end{cases}
\end{aligned}$$

print 0, 1, the input and its inverse. The decoder takes 262 characters more than
the leaf selector, so this ships from nine inputs, where its leaves are
arguments.

## Leaves as arguments

From six inputs the leaves are arguments of a collector, one caret
each where a pair costs five characters. With $\mathrm{i}$ collecting one leaf,

$$\mathrm{COLLECT}\,T\,k=T\,(B\,T\,(\lambda x\,y.\;k\,(r\,x\,(r\,y))))$$

collects twice as many as $T$: $T$ hands its tree $x$ to $B\,T\,g$, and
$B\,T\,g\,x=T\,(g\,x)$ collects $y$. So Church $m$ applied to it collects $2^m$
leaves and hands $k$ the same tree as the pairs spell. With $m=n-1$ and two rows
a leaf the size is at most
$T+52\operatorname{bl}(m)+100\operatorname{bit\_count}(m)+1237$, which every
random table attains from nine inputs. The tree has $2^m-1$ nodes, built
in $O(1)$ steps each before the first input is read, so a run takes $O(T)$ steps:
472,819 on the worst of four rows of a random table at twelve inputs, and
1,802,941 at fourteen.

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
Two adjacent ones take 1,069 characters at twelve inputs, against 9,613 as pairs.

The states are spelled by $B\,X\,a\,b=X\,(a\,b)$, which merges two arguments
ahead of the one kept for 6 characters, and
$B\,B\,X\,a\,b\,c=X\,a\,(b\,c)$, past it for 12. The step reads one digit and
applies a fixed term to $k$ states, so a run takes $O(n)$ steps: at twelve
inputs 28,030 for two adjacent ones, where the pair tree took 31,241.

## Workspace

A step allocates a bounded number of nodes, so a run holds $O(T)$, the source
nodes included. A reference takes $O(n)$ bits, as the source has
$O(T)$ characters. The argument stack holds the listed leaves and a
constant more, or a walk's states, and the input's $n$ bytes add a constant each.
The total is $O(T\log T)$ bits.
