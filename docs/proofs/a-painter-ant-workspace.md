# A Painter Ant workspace

The generator races the source scan against the corridors from five
inputs, and the folded scan as well from six. Write $T=2^n$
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
paint cells whatever the row: 170, 202, 239 bits at $n=6,7,8$. The
folded scan keeps about $2\sqrt T+2n$ cells: at most 203, 289, 315 bits, set by the row alone.

From $n=7$ the east corridor, with $L$ lane cells and $a$ painted
answers, has $4L+3a+3n+M-2$ characters. The folded scans have
$B+M+z$ and $B+1+M+o$ for $z$ zeros and $o$ ones, where $B$ is
`folded_overhead` (inessential inputs only lower it). Let $a_1$ count
the lane's answers that differ from the trailing run's and
$a_2=L-a_1\ge1$ the others. Every row of the first kind is in the lane,
so $\min(o,z)\le a_1$. A shipped corridor paints $a=\min(a_1,a_2)$
answers and is no longer than either fold, so

$$4L+3a+3n-2\le B+1+a_1.$$

If $a=a_2$ then $3L+4a\le B+3-3n$ and $L+a\le(B+2)/3-n$, the worst case
being $a=1$. If $a=a_1\le L/2$ then $4L+2a\le B+3-3n$ and
$L+a\le\tfrac3{10}(B+3-3n)$, which is smaller. The flipped mirror spends
five characters a cell. The paint filter adds $L+a\le 2T/n$, so

$$F=\min\left(\lfloor 2T/n\rfloor,\ \lfloor (B+2)/3\rfloor-n\right).$$

A cell at $x$ costs $\operatorname{ib}(x)+2$ bits, where
$\operatorname{ib}$ adds a sign bit to the bit length (1 for zero); an
answer costs no more than the lane cell that could replace it. With
$b=\operatorname{bl}(F-1)$, $F$ lane cells cost $Fb-2^b+3F+1$. The ant's
$x$, the extent and the instruction cursor add $b+1$, $b+5$ and
$\operatorname{bl}(4F+3n+T-3)$; $y$ adds 2. Mirrors sit at $x\ge0$ and
save a sign bit a cell. Hence the workspace is at most

$$(F+2)b-2^b+3F+9+\operatorname{bl}(4F+3n+T-3)$$

bits, $O(\sqrt T\log T)$.
