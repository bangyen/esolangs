# Circlefuck average-case formulas

Write $b(x)=\max(1,\mathrm{bitlength}(x))$. Let $L$ be the
emitted tape length, $p$ the zero-based position of its halt,
and $I$ the sum of the initial cell widths. The exact peak written
workspace on every row is
$$I+b(p)+b(L-1)+b(n)+1.$$
The head reaches the last cell on its first left move. Deletion
only removes entries beyond the halt, which remains the largest
instruction position. The input cursor reaches $n$ and the stop
flag contributes one bit. The tape is written even for constants:
the first ASCII digit replaces a comma.

The tape peaks at its initial width. During clearing and reading,
writes stay within the overwritten cells' initial widths:
the reader clears counters, uses at most six for its subtraction
counter, and normalizes ASCII digits by subtracting 48. After
reading, the $n+1$ bank and scratch cells hold only zeros and
ones. Later writes are confined to these cells and index digits.
At most two bank cells can hold wider values at once during a
Horner combine. The remaining bank cells each save at least
five bits. An index digit or active bank cell gains at most
two bits over its original width, since it never exceeds 128.
Any such gain needs at least seven essential inputs. With
$d=\lceil m/7\rceil$ index digits for $m$ essential inputs,
$5(n-1)$ saved bits cover the at most $2(d+2)$ gained bits.
The counted layout has one index digit and no wide bank cells.
Deletion can only reduce the tape width further.

A constant takes $n+3$ steps. For other layouts let $S_0$ be
the all-zero path cost in the emitted program. This fixed term
can be counted with all normalization branches skipped, all
index assembly and deletion loops entered only at their opener,
and the input-independent clearing and subtraction loops counted
at their fixed initial counters. Every input one adds twelve
reader steps for $n<3$ and seven otherwise. Let
$R=6n$ for $n<3$ and $R=7n/2$ otherwise.

For the counted layout, an essential input at zero-based position
$i$ adds $2(i+1)+3$ transfer steps on a one, then four more
deletion steps. The exact mean is
$$S_0+R+\tfrac12\sum_{i\text{ essential}}(2(i+1)+7).$$

For the positional layout, consider each digit's group of $h$
essential positions $i_1<\cdots<i_h$, counting digits from
zero at the least significant end. For the gap $g_j=i_{j+1}-i_j$,
each unit of the preceding $j$-bit prefix costs $2g_j+4$ steps
to double and move into the next bank cell. The prefix has mean
$(2^j-1)/2$. Transferring the completed digit to its index cell
takes $2r+3$ per unit with $r=i_h+d-\ell$ for digit $\ell$.

Deletion of one unit of digit $\ell$ costs $u_\ell$, where
$u_0=4$ and $u_\ell=133+128u_{\ell-1}$. The higher loop
plants 128 units, executes the lower deleter including its
opener, then moves back and closes. The positional mean is
$$S_0+R+\sum_{\text{digit groups}}\left[
\sum_{j=1}^{h-1}(2g_j+4)\frac{2^j-1}{2}
+(2r+3+u_\ell)\frac{2^h-1}{2}\right].$$
All loop-opener costs are already in $S_0$ except for those
nested inside an executed higher deletion trip.
