# A Painter Ant workspace

The generator races the source scan against the corridors from five
inputs, and against eligible painted corridors from six. Write $T=2^n$
for the full table and $M$ for the table after dropping inessential
inputs.

## Source scan

The initial ant is at $(0,0)$. The black answer rests at $(-1,0)$ and
the white answer at $(-1,1)$. At the start of each pass `wsn` brings
any of the three to $(-1,0)$ without painting. Paired moves (`nN`,
`wW`, ...) step once whatever the colour, so the setup paints the same
seven parking cells every pass, $(-2,0)$, $(-1,-1)$, $(-2,-1)$,
$(-2,1)$, $(-2,2)$, $(-1,2)$ and $(-1,1)$, and enters the lane at
$(1,3)$.

Each input at column $x$ paints $(x,2)$ and $(x+1,2)$ above the lane.
The zero setter `n` is refused, walks the lane east by the input's
weight, and returns through row 4. The one setter `N` climbs onto the
mark, where the east walk and the final `n` are refused. Zero-weight
inputs repaint the same marks. After the inputs, $x=M-r$ for projected
row $r$.

The ant climbs to row 0 and steps west once. The source lists answers
in reverse order, each preceded by one west move. No cell beside row 0
east of column $-1$ is white, so no answer letter moves the ant before
it parks at $(-1,0)$ against the wall $(-2,0)$; the letter read on
arrival is row $r$'s. `N` captures zero at $(-1,-1)$ and `S` captures
one at $(-1,1)$. The walls hold both; the one ant only shuttles to
$(-1,2)$ and back. The final `N` lifts it to $(-1,1)$, on white, and
`s` drops the zero ant to $(-1,0)$, on black. Every pass repaints the
same cells, so the first completed pass is already a fixed point.

## Bounds

The scan emits $S=3M+11n+37$ commands and keeps its at most $2n+7$
paint cells whatever the row: 170, 202, 239 bits at $n=6,7,8$.

An eligible corridor has $F=\lfloor 2T/n\rfloor$ paints at most:
$L$ lane cells and $a$ answers, $L+a\le F$. A cell at $x$ costs
$\operatorname{ib}(x)+2$ bits, where $\operatorname{ib}$ adds a sign bit
to the bit length (1 for zero). The ant's $x$, the extent and the
instruction cursor add $\operatorname{bl}(L-1)+1$, $\operatorname{bl}(L-1)+5$
and $\operatorname{bl}(\ell-1)$ for source length $\ell=4L+3a+3n+T-2$;
$y$ adds 2. One answer is forced to $x\in\{0,-1\}$; any other costs at
most $\operatorname{bl}(L-1)+3$, and a lane cell in its place never costs
less, so $a=2$, $L=F-2$ is largest. With $a=1$ the answer is the
threshold's $x=0$, one bit cheaper since $F-2$ is never a power of two
from $n=6$. Mirrors sit at $x\ge0$ and save a sign bit a cell; a
reindexed corridor has the east geometry. Hence, from $n=7$, the maximum is

$$(F+1)\operatorname{bl}(F-3)-2^{\operatorname{bl}(F-3)}+3F+10+\operatorname{bl}(4F+3n+T-5)$$

bits, attained by ones at $0$ (or $1$ when $F-4$ is a power of two) and
$F-4$: 285, 538, 1029, 2017, 3983 at $n=7..11$. At $n=6$ the corridor
reaches 159 and the scan's 170 is the maximum.
