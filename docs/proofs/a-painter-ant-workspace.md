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

The scan emits $S=5M+10n+50$ commands. The $2(M-1)$ weighted
steps and $3M$ scan commands account for its table-dependent length.
For $n\ge6$, $5T+10n+50\le 13T/2+3n-2$, the old corridor ceiling.
The shortest eligible route therefore preserves the source ceiling.
Both layouts reach their fixed point after one pass, so the interpreter
detects the repeat after two passes of $S$ commands.

Let $P$ count both paint letters in the selected source and let
$b=\operatorname{bitlength}(2S)$. In two passes the horizontal
coordinate has magnitude at most $2S$. Vertical coordinates lie within
$[-1,3]$ in interpreter coordinates. Since even black paint leaves a
stored cell, the fixed-point grid contains all cells ever painted and
has at most $P$ cells from the first pass. The workspace bound is
$W=P(b+5)+4b+20$ bits. A cell pays for the signed horizontal coordinate,
vertical coordinate and color. The other terms cover position, extent,
instruction cursor and final output bookkeeping.

The scan uses two paint commands per input and a constant-size
fixture, so its workspace is $O(n^2)$. An eligible corridor uses
at most $2T/n$ paint commands. Since $b=O(n)$, either route uses
$O(T)$ workspace. Constants paint only the origin. The finitely many
smaller arities retain the original corridor bounds.
