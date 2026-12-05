# Back average-case formulas

Let $n$ be the input count and
$b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
For a constant answer $a$, let $v$ indicate the vertical layout.
The exact means are
$$\tfrac52 n+a+2+v\quad\text{steps},\qquad
n+3+b(n)+b(3n+a+v)+2v\quad\text{written bits}.$$
Each of the $n$ slot pairs executes its second command only on
zero. The rest is $n$ head moves, a possible answer flip, halt
and dump, and a mirror in the vertical layout. The beam's varying
coordinate reaches $3n+a+v$, the tape has $n+1$ bits and the
head reaches $n$. In the vertical layout both direction
components are written and have one-bit peaks.

For one-column parity with bias $a$, the exact means are
$$4n+a+3-a/2-(n-1)/4\quad\text{steps},\qquad
n+5+b(n)+b(4n+a+1)\quad\text{written bits}.$$
Each input uses a primer, a slot and a spacer. The spacer is
skipped exactly when the old parity and the input bit are both
one. The old parity is $a$ for the first pair and is an independent
fair bit relative to each later input. Subtract the expected
skips from the full route including halt and dump. Workspace
uses the same components as the vertical constant.

For a comb, descending layout or folded tree, trace the emitted
grid with symbolic tape bits. At a retained-input pair the
primer flips a fresh zero to one, so both slot choices advance
one cell and leave the corresponding independent input bit on
the tape. Ignore pairs use a zero scratch cell. A one skips
the following flip, and a zero executes both flips. Both paths
leave zero and rejoin. The optional intermediate beam position
is between the pair's endpoints on the same loader segment,
so it cannot increase a coordinate peak. Charge $3/2$ steps
for this pair without fixing the ignored bit.

After loading, each tape cell is a constant, an input bit or
its complement. A flip toggles that expression. A plus skips
the next cell on zero. If the tested input is still free, split
into equally weighted paths that fix the bit and take the
corresponding successor. Mirrors, head moves with zero extension,
grid wrap and ordinary movement follow the drawn cells.
Charge one step per executed cell, plus the dump after halt.

Keep separate width maxima for beam row, column, both direction
components and the tape-head index, counting only components
that change from their initial values. The tape is written by
extension, and its largest length is its peak bit cost. Halt
and dump add two flag bits. The source slots use no input cursor.
Weight each terminal path's step and workspace totals by
$2^{-k}$ for its $k$ fixed inputs and sum.
