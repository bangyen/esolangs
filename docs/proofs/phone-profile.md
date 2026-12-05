# 1-866-025-4037 resource maxima

Let $T=2^n$. A decision node costs three characters plus its children. A bare
output bit costs one character and halts. Sharing equal halves as $?\,k\,k\,k\,X$
adds eight characters to one copy of $X$. This ties the ordinary node at
child height one (five characters) and saves space above it. Thus a full tree
costs $4T-3$. Parity attains this through four inputs. Above four, flipping
row 1 of parity breaks symmetry while leaving distinct halves at every
node tall enough to share.

For a nonconstant symmetric table, store the $n+1$ output bits in set-count
order. Write $I=k\,k$ and $K=r\,k\,r$, so $Ix=x$, $Kxy=x$ and $kxy=y$.
A cell $r\,b\,(r\,d)$ takes two rewrites on selector $s$ to reach $s\,b\,d$.
The last cell is just $K\,b$. Let $H_1=r\,\mathrm{data}\,I$ and
$H_{i+1}=o\,H_i$. The program is $H_n\,f\,K$, where
$f={} ?\,(r\,k\,I)\,I$. Applying $f$ to a cursor keeps it on zero and
leaves its tail selector $k$ on one. The final $K$ selects the head.
Consequently the first output follows all $n$ reads.

Each extra cell costs six characters and each extra reader costs two.
The full spelling is $8n+31$ characters. Through four inputs the full tree
is shorter. At height $h\ge1$ even the smallest tree costs $8h-3$
characters, by induction on its node or skip. A nonconstant symmetric
table has different halves (equal adjacent profile windows imply a constant).
From height two at least one half remains nonconstant, since the windows
overlap. Its tree therefore costs at least $5+4n(n-1)>8n+31$ from five
inputs: each new root adds three characters and a child of at least $8(n-1)-3$.

## Rewrites

A tree spends one step per plain node, two per skip ($?\,k\,k\,k\,X$ reaches
$k\,k\,X$, then $X$), and one on the bare output. The last read is plain.
Constants attain the tree maximum of $2n$ rewrites.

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
initial size bounds the entire run. The full-tree size witnesses attain it.

A list starts with $4n+16$ atoms. Only O increases size. It copies the
seven-atom $f$ and consumes one atom, an increase of six. Before the
next O, the branch and its identity or tail have consumed the extra copy:
the original O is gone and at most one pending $k$ replaces it. After all
reads the list and selectors contain no O. Thus $4n+22$ atoms suffice,
below the tree maximum for every $n\ge5$. Multiplying the tree peak by
eight and adding the counters gives the [workspace formula](index.md#generator-ledger).

## Best-case bounds

For every $n\ge1$, constant zero attains the smallest source, $8n-3$
characters, and the least peak workspace, $32n-8+2\operatorname{bl}(n)$
bits. It emits $n-1$ skips followed by a five-character node. The tree
size lower bound above is tight, and every list costs $8n+31$ characters.
Each source spells a binary application tree with one character per atom
and one per application, so $L$ characters give $(L+1)/2$ initial atoms.
These count toward written workspace on every run; both input counters
peak at $n$. The constant tree only discards atoms after entry.

The fastest complete run takes $n+1$ rewrites. Each tree level takes at
least one, followed by the output rewrite. Both list costs above exceed
this. Put the sole one at row index 1 and run that row. Every split on its
path has different halves, so all $n$ reads are plain. From two inputs,
other rows with one set bit output zero, keeping this table asymmetric
and on the tree route.
