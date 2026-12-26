# 1-866-025-4037 resource maxima

Let $T=2^n$. A decision node costs three characters plus its children. A bare
output bit costs one character and halts. Sharing equal halves as $?\,k\,k\,k\,X$
adds eight characters to one copy of $X$. This ties the ordinary node at
child height one (five characters) and saves space above it. Thus a full tree
costs $4T-3$. Parity attains this through two inputs, and other tables through
five.

A table may also be a flat list of $T/2$ leaves, each the one of $k$, $q$, $o$
and $r$ that makes the arguments $k\;?\;k\;k\;(1\,?)\;(0\,?)$ put after it read
the last input, then print $0$, the input, its inverse or $1$. A leaf costs its
letter and a backtick. The first $n-1$ inputs apply one step
$n-1$ times by $o$, two characters each, and the rest is constant, so the
program costs at most $T+2n+95$, less than $4T-3$ from six inputs. An
ignored input halves $T$ and adds 14 characters if last, 8 if first or next to
last, and 60 between them, which passes that bound only at six inputs, by 28;
the list of every input then ships.

The step is $?\,(q\,E)\,(q\,F)$ with $F\,P\,f=P(P\,f)$ and
$E\,P\,f=P(P(K\,f))$, so $P$, the identity at first, drops as many arguments as
the bits read so far spell. After a print a $?$ is at the head with the leaves
left as its arguments; its read at the end of input halts the run.

A constant table's program applies one skip $n$ times to its bit, $2n+15$
characters, which wins from four inputs.

For a nonconstant symmetric table, store the $n+1$ output bits in set-count
order. Write $I=k\,k$ and $K=r\,k\,r$, so $Ix=x$, $Kxy=x$ and $kxy=y$.
A cell $r\,b\,(r\,d)$ takes two rewrites on selector $s$ to reach $s\,b\,d$.
The last cell is just $K\,b$. Let $H_1=r\,\mathrm{data}\,I$ and
$H_{i+1}=o\,H_i$. The program is $H_n\,f\,K$, where
$f={} ?\,(r\,k\,I)\,I$. Applying $f$ to a cursor keeps it on zero and
leaves its tail selector $k$ on one. The final $K$ selects the head.
Consequently the first output follows all $n$ reads.

Each extra cell costs six characters and each extra reader costs two.
The full spelling is $8n+31$ characters. Through four inputs a tree
is shorter. From five inputs the list is shorter than a tree of bare leaves.
At height $h\ge1$ even the smallest tree costs $8h-3$
characters, by induction on its node or skip. A nonconstant symmetric
table has different halves (equal adjacent profile windows imply a constant).
From height two at least one half remains nonconstant, since the windows
overlap. Its tree therefore costs at least $5+4n(n-1)>8n+31$ from five
inputs: each new root adds three characters and a child of at least $8(n-1)-3$.

## Rewrites

A tree spends one step per plain node, two per skip ($?\,k\,k\,k\,X$ reaches
$k\,k\,X$, then $X$), and one on the bare output. The last read is plain.
Constants attain the bare tree's maximum of $2n$ rewrites; the repeated skip
that replaces it from four inputs takes $3n+4$.

On the flat list, dropping one leaf takes a constant and row $r$ drops
$\lfloor r/2\rfloor$. Doubling adds a constant for each node of a binary tree
with that many leaves, and the leaf itself a constant, so a row costs $O(T)$.

On a list, each of the $n-1$ outer O heads exposes $f(H_i f)$ in one step.
$H_1 f$ takes two to reach $f\,\mathrm{data}$. The $n$ branches read once
each. On zero, $Ix$ takes one step. On one, $r\,k\,I\,x$ takes two to reach
$x\,k$. Each of the $j$ pending tails then takes three steps to enter the
next cell. The final head selection and output cost six steps on an ordinary
cell and four on the last. Hence a row costs $3n+4j+7$ for $j<n$, or
$7n+5$ for all ones. The all-ones row of parity attains the maximum for every $n\ge5$.

## Workspace

Each atom of the live expression costs eight bits with multiplicity.
Both input counters attain $\operatorname{bl}(n)$ and no other field
is written. The full tree starts with $2T-1$ atoms. Every tree rewrite drops a branch or a discarded argument, so this
initial size bounds the entire run. The full-tree size witnesses attain it
through five inputs. A program of $s$ characters has $(s+1)/2$ atoms, so from
six inputs every route starts with at most $T/2+n+48$, or 95 at six. The flat list also
copies arguments and drops; its peak is measured.

A list starts with $4n+16$ atoms. Only O increases size. It copies the
seven-atom $f$ and consumes one atom, an increase of six. Before the
next O, the branch and its identity or tail have consumed the extra copy:
the original O is gone and at most one pending $k$ replaces it. After all
reads the list and selectors contain no O. Thus $4n+22$ atoms suffice,
less than $T/2+n+48$ from five inputs. Multiplying the tree peak by
eight and adding the counters gives the ledger's [workspace class](index.md#generator-ledger), linear in bits.
