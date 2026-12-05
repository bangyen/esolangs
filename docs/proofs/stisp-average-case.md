# Stisp average-case formulas

Choose the input row uniformly and count the final render as one
step. All layouts pop one frame per rewrite and push none. Hence
the step count is one plus the initial frame count on every row.
The written frame component peaks at entry, and rendering adds
one bit. Expression and frame widths count atom characters at
eight bits apiece.

| Layout | Mean steps | Mean peak written bits |
| --- | ---: | ---: |
| Row equations or constant, $n>1$ | 2 | $8n+9$ |
| Row equations or constant, $n=1$ | 2 | $9+8\Pr[f(x)\ne x]$ |
| Decision diagram | $n+1$ | $16n+1+8\mathbb E[M]$ |
| Nested list | $\ell+3$ | $8(\max(p,2^{g\ell})+1+\ell(1+g)+2)+1$ |
| Packed lookup | $d+4$ | $8(\max(p,w(p),2^c w(2^d))+3+g+c+2d)+1$ |

A one-frame layout replaces the entire input head with one atom.
The head is written on every row with multiple inputs. On one
input it is written exactly when the answer differs from the input.

For a diagram, $M$ is the largest atom-character count of any head
on the selected path, including the initial and final heads.
The nonconstant initial head changes on every row. To compute
the distribution of $M$, give the last head a point mass at
its own count. At each earlier head, follow its two digit rules
(including the list or drain rule when applicable), replace every
child count by its maximum with the current count, and mix the
two distributions with equal weights. Reuse results at the same
head and remaining depth.

For the nested list let $g$ be the selector width (one at six
or seven inputs, two at eight or nine), $\ell$ the number of
list selections (three or two, respectively), and
$p=n-g\ell-1$. The head starts with $p$ atoms and expands to
$2^{g\ell}$ unary-map atoms. All later heads are shorter or
the same size. The frame stack holds one empty key frame,
$\ell$ frames of $g$ digits and the final unary frame.

For the packed lookup, $p,g,c$ are the prefix, group and column
widths, $d$ is the number of mask decoding frames, and $w(k)$
is the emitted atom width for $k$ bits. The first three heads
contain $p$ input atoms, a prefix key of width $w(p)$ and a
tile of $2^c$ mask atoms. Column selection and mask decoding
only shrink that tile. The initial frames contain three block
names, $g+c$ argument digits, and $d$ unary frames.
