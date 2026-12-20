# 1-866-025-4037 resource maxima

Let $T=2^n$. A decision node costs three characters plus its children. A bare
output bit costs one character and halts. Sharing equal halves as $?\,k\,k\,k\,X$
adds eight characters to one copy of $X$. This ties the ordinary node at
child height one (five characters) and saves space above it. Thus a full tree
costs $4T-3$. Parity attains this through two inputs.

From three inputs the leaves are codes: the tree is applied to shared
arguments, and each leaf is a combinator that makes them read the last one or
two inputs, then print. The letters $r, o, q, k$ before
$q\ ?\ k\ k\ (0\,r)\ 1$ answer $00, 01, 10, 11$, so that tree costs
$3(T/2-1)+T/2=2T-3$ characters and its arguments 14: $2T+11$. The sixteen
four-row codes have one to five characters, and 36 of arguments. A table whose
halves all differ and whose four-row codes all have five characters costs
$2T+33$ that way, and its distinct subtables make the list route longer still,
so $2T+11$ is attained.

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
is shorter. From five inputs the list is shorter than a tree of bare leaves,
and at five it is at most the $2T+11=75$ of coded ones: 71. At height $h\ge1$ even the smallest tree costs $8h-3$
characters, by induction on its node or skip. A nonconstant symmetric
table has different halves (equal adjacent profile windows imply a constant).
From height two at least one half remains nonconstant, since the windows
overlap. Its tree therefore costs at least $5+4n(n-1)>8n+31$ from five
inputs: each new root adds three characters and a child of at least $8(n-1)-3$.

## Rewrites

A tree spends one step per plain node, two per skip ($?\,k\,k\,k\,X$ reaches
$k\,k\,X$, then $X$), and one on the bare output. The last read is plain.
Constants attain the bare tree's maximum of $2n$ rewrites. A coded leaf
adds a constant, walked by `proof_formulas.py`.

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
through two inputs. A program of $s$ characters has $(s+1)/2$ atoms, so from
three inputs every route starts with at most $T+6$. Coded leaves can copy an
argument, so their peak is walked too.

A list starts with $4n+16$ atoms. Only O increases size. It copies the
seven-atom $f$ and consumes one atom, an increase of six. Before the
next O, the branch and its identity or tail have consumed the extra copy:
the original O is gone and at most one pending $k$ replaces it. After all
reads the list and selectors contain no O. Thus $4n+22$ atoms suffice,
which is walked against the $T+6$. Multiplying the tree peak by
eight and adding the counters gives the [workspace formula](index.md#generator-ledger).
