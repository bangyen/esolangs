# A Painter Ant workspace

The generator races the source scan against eligible painted corridors
from six inputs. Write $T=2^n$ for the full table and $M$ for the
table after dropping inessential inputs.

## Source scan

Coordinates below are relative to the input lane at $y=0$. The
initial position is $(-1,-2)$. The black answer rests at $(0,-2)$,
and the white answer at $(-2,-3)$. At the start of the next pass,
`SWEpw` brings either answer, or the initial ant, to $(-2,-2)$
and clears the scan cells used by that answer. The remaining setup
repaints the same fixture and enters $(0,0)$.

Each input starts at a black even column. The ant paints the east
and south neighbors. The zero setter `n` enters the blank row above,
walks twice the input's weight to the east, then returns south to
an even black cell. The one setter `N` is refused, as are the east
and south walks. Zero-weight inputs preserve the position in both
cases. After the inputs, $x=2(M-1-r)$ for projected row $r$.

Two north moves enter the scan row $y=-2$. The source lists answers
in reverse order, each preceded by two west moves. At column $-2$,
`N` captures zero in the upper track and `S` captures one in the lower
track. The next answer commands cannot release a captured ant.
West is blocked by the painted walls, while `N` and `S` only shuttle
within the lower track or stay put. The final `N` returns any ant in
the lower track to its upper cell. The remaining moves place the
zero ant on black at $(0,-2)$ and the one ant on white at $(-2,-3)$.
The reset restores the black scan row and reuses all paint addresses,
so the first completed pass is already a fixed point.

## Bounds

The scan emits $S=5M+10n+50$ commands and keeps its $2n+11$ paint cells
whatever the row; row $0$ puts each input's marks farthest east, and a
1 answer adds 4 bits. Its maximum is 191, 226, 265 bits at $n=6,7,8$.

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
reaches 159 and the scan's 191 is the maximum.
