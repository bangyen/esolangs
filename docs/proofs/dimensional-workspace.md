# Dimensional workspace

Let $T=2^n$. From eleven inputs, a painted lookup is eligible only
if its source contains at most $T/n$ plus commands. A plain or packed
setup uses a plus at every stored table slot, including the end marker.
The address read writes at most $n$ input slots. Unpacking, negation
and output can add at most six more. A lookup starts at axis two and
uses only dimensions 0 through 5, with at most three nonzero
coordinates in a written slot. All positions have magnitude at most
$T$; only the index can vary across table slots. The remaining
coordinates of written slots are at most one. The coordinates, axis
numbers and byte of each slot thus cost at most $n+20$ bits. Pointer
coordinates in the advance and doubling loops, instruction and input
cursors, and output bookkeeping fit within $8n+48$ bits. For $n\ge11$,
$(T/n+n+6)(n+20)+8n+48<8T$.

The guarded layout tests the first $k=\lceil\log_2 n\rceil$ inputs at
the origin. Each `d>` moves one step in dimension 0 or 1. Exactly one
coordinate guard enters, clears its dimension, and retests once
after its child returns at the origin. At the selected leaf, the
plain or paired painter builds a block of $M=T/2^k\le T/n$ rows and
returns to the origin. No other block executes. A common lookup then
reads the suffix. The guard prefix reuses one byte, and the selected
painter writes at most $M+1$ slots. The same $8T$ bound applies.

The unpaired guarded candidate uses at most $2T+60n+60$ characters:
two per table row, at most $2n$ leaf stencils and forks, and one suffix
reader. That is below $3T$ from eleven inputs. The paired route can
only lower the chosen size. The guarded prefix costs seven commands
per bit. Painting one block and addressing it costs at most
$20(M+n)+80$ more, inside the existing step ceiling. Smaller arities
keep their original finite bounds.
