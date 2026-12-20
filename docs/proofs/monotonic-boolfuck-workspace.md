# Monotonic Boolfuck workspace

Through four inputs exhaustive native execution gives workspace maxima
24, 46, 73 and 133 bits and command maxima 31, 57, 91 and 145; the flat
tape ships every table but those of the last input alone. At five inputs
the counted layout never ships and the bounds below are not attained;
from there the [word tree](#word-tree) replaces the flat tape on dense tables.
Among the tree and counted layouts, from seven inputs the maximum workspace
and execution both occur on the all-one input to the function that prints zero exactly when
one input is zero.

## Which layout wins

Write $w=2n+3$ for the counted block width and $u=(n+1)w-1$ for the
largest setup offset. The machine starts at its rightmost set cell, so
the coordinate at offset $x$ is $x-u$. Every block sets offsets
$2,4,\ldots,w-1$ and sets offset zero if its output is one.
Constant tables take their own layout. Thus there are at most $n$
output cells set. With exactly $n$, setup takes $a=3n^2+8n+6$ commands
and the whole program has $L=5n^2+27n+16$ characters. Each input one
executes the closing bracket and retests the opening bracket. The
longest counted path executes $L+n$ commands, exceeding the tree's
$21n+13$ ceiling.

Let $A_r$ be the tree body rejecting all ones and $B_r$ the body
rejecting exactly one zero, on $r$ inputs. The two final-bit forms cost
$A_1=35$, $B_1=25$. A nonconstant node adds 23 characters. The zero arm
of $A_r$ consumes $r-1$ bytes and emits a constant one in $8(r-1)+12$
characters after cancelling opposite moves. Its leading left also cancels
the parent's preceding right. Both arms of $B_r$ are nonconstant. Hence
$$
A_r=A_{r-1}+21+8(r-1)+12,\qquad B_r=23+B_{r-1}+A_{r-1}.
$$
The stored tree includes two setup characters. Substitution gives
$L-(2+A_n)=n^2-2n+12>0$, so a profile omitting only output $n$ takes
the tree. At $n=3$, $2+B_n$ exceeds $L$ by 42. Its next increment is
$23+A_n>10n+32=L(n+1)-L(n)$ for $n\ge3$ by the first recurrence.
The counted layout therefore wins on the profile omitting only $n-1$.

## Set cells

Let $b(x)=\max(1,\operatorname{bitlength}(|x|))+[x<0]$.
The tape only grows, so its peak is the sum of $b$ over final set cells.
The witness sets every output coordinate except $(n-1)w-u$.
Every competing counted profile omits at least one coordinate as costly:
omitting only the cheaper final output would select the tree.
The mandatory setup coordinates are the same for every profile.

Number the input ones from zero. If the $j$th one is read at input $i$,
its coordinate is $jw+3+2i-u$. Since $i\ge j$ and all these positions
are negative, that cell costs most when $i=j$. The all-one row attains
all $n$ such costs. A row with fewer ones loses at least the final cost
$b(-(w+1))\ge5$. The consumed-input cursor always peaks at $b(n)$.

## Control and buffers

Setup, moves with empty buffers and halt use four buffer bits. The first
bit of each input leaves 24 and seven remaining, costing ten bits across
the four buffer fields. Printing costs at most eleven: outgoing 48 or 49,
seven bits used and two empty input fields. All control peaks are
therefore at most $b(L)+b(-u)+11$. On the witness's first read the
control already costs $b(a+1)+b(3-u)+10$, within four bits of that
ceiling since $4a>L$ and $b(3-u)\ge b(-u)-1$. Losing any input one
cannot increase total workspace. With all inputs one, smaller profiles
have no later post-setup PCs and the same pointer sequence. Printing
zero instead of one never increases an output field's width. Thus the
witness also wins the joint comparison over programs and rows.

Before read $i$ on the witness the PC is $p=a+i(w+14)$ and the pointer
is $x=iw+3+2i-u$. Its first bit and following move cost
$b(p+1)+b(x)+10$ and $b(p+2)+b(x+1)+10$. Subsequent junk reads have at
most nine buffer bits and the PC can gain only one bit before they end.
Empty buffers cannot beat the first read. Printing peaks just before the
last output at $b(L-1)+b(2-w)+11$: the first bit has smaller buffers,
and all later pointer addresses cost at most $b(2-w)$.
[The workspace formula](../../src/esolangs/languages/monotonic_boolfuck/proof_formulas.py)
takes the largest of these control costs and adds the tape and input peaks.

A tree path writes at most $2n+1$ cells up through coordinate $2n+2$:
it sets its origin and at most two cells per tested input. Skipping inputs
writes on the set neighbor. The pointer stays within $4n+4$ even while
exiting both guards at each level. Constants fit the same limits.
The source-size bound gives a PC width of at most $n+5$. Together these
cost at most $(2n+1)b(2n+2)+n+5+b(4n+4)+11+b(n)$ bits. This is below
the witness at $n=3,\ldots,7$ by substitution. From eight inputs,
$b(2n+2)\le n-2$, $b(4n+4)\le n-1$ and $b(n)\le n$ put it below
$2(n+1)^2-1$ bits, already required by the mandatory counted cells.

## Shared tape bands

Each depth has one block per distinct subtable. Block $j$ sets its $j$th
dispatch cell. The pointer scans dispatch cells until it finds that one.
The selected guard reads the next input and moves to the child's left
padding. Both branch exits test a clear cell. The remaining dispatch
tests also see clear cells, advancing the pointer to the child's base.
Parents with the same child therefore enter the same block.

Let $L$ be the emitted character count and $S$ the number of setup
ones. All moves, reads and writes run at most once. Each input retests
two opening brackets, so execution costs at most $E=L+2n$ commands.
The tape holds at most $S+2n$ set cells. Each input can set its read
cell and sets the adjacent cell that absorbs the other seven bits. Every
address has magnitude at most $L$. With the pointer, PC, input cursor and
buffer fields this gives
$W=(S+2n+1)b(-L)+b(L)+b(n)+11$ bits.
Let $w_d$ be the number of subtable blocks at input depth $d<n$.
Setup sets one dispatch cell per block and at most three cells in the
two output blocks, so $S\le 3+\sum_{d<n}w_d$. Each of the $w_d$ blocks
at depth $d$ has $w_d$ dispatch cells. Setup emits a left move into
every dispatch cell, including the root cell where setup ends.
Thus $\sum_{d<n}w_d^2\le L$ and Cauchy–Schwarz gives
$S\le 3+\sqrt{nL}$.

The shortest-route race gives $L\le 27T$ for $T=2^n$, so address and
PC widths are $O(n)$. Substituting into $W$ gives
$O(n^{3/2}\sqrt{T}+n^2)=O(T)$ since $n^3\le 4\cdot 2^n$ for $n\ge1$
(check $n\le4$, then $(n+1)^3/n^3<2$).
The counted bound $V=O(n^2\log(n+1))$ is also $O(T)$.

For a table with at most $w$ distinct subtables per level, padding and
block widths are $O(w)$, both child jumps span at most two bands of
width $O(w^2)$, and there are at most $nw$ guards. The shared source
is $O(nw^3)$ characters.

## Word tree

From five essential inputs a tree over the first $n-K$,
$K=\lfloor(n+4)/2\rfloor$, writes one word of $2^K$ rows. Only one arm of a
node runs, and no word cell is written twice, so a path sets at most its own
`1` commands and one cell an input: the read bit. The neighbour that absorbs
the other seven is a `1` command. Take $P$ as the most `1` commands on any path.

Every address is nonnegative. A node enters its arm at most two cells right,
each level moves one more on leaving, and a word spans $2^{K+1}$, so none
exceeds $A=2^{K+1}+3(n-K)+3$. The pointer, PC, input cursor and buffers add as
above, for $W=(P+n+1)b(A)+b(L)+b(n)+11$ bits. With $2^K=O(\sqrt T)$ this is
$O(n\sqrt T)$.

A taken loop costs its body and three commands, a skipped one a single command.
The reader's bits are independent of the word the tree picks, so $E$, the
longest tree path and then every reader jump taken, is attained.
