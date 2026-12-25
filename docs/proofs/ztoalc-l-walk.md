# ZTOALC L's walks

A ZTOALC L program of $L$ commands needs a walk of the line numbers that
holds each once: from a line it takes the Collatz step, running a command,
or moves up one under `jump if 1`. It must return to no line and end on 2.
[`walk.py`](../../src/esolangs/languages/ztoalc_l/walk.py) races a local rule,
`_steered`, which may be walled in, with `_slotted`, which cannot be and has
$O(L)$ lines and jumps. So the shortest has too.

## Slots

Let $\alpha=\log_2(3/2)$ and $X\ge1695$. Take $q\le X/8.4$ and $p$ coprime with

$$\alpha+\log_2(1+3.5/X)\le p/q\le\alpha+\log_2(1+4/X),$$

slots $b_k=X2^{k/q}$ and stands $s_k=b_k(1+3.75/X)$, $0\le k<q$. The walk
enters slot $k$ at a line $a$ with $b_k\le a\le\lceil s_k\rceil$, jumps up to
$s_k$, and leaves for slot $k+p$ modulo $q$:

- **Up**, if $k+p<q$: at the least odd line $x\ge s_k$, then $3x+1$, to
  $(3x+1)/2$.
- **Down**, otherwise: at the least even line $x\ge s_k$, then the least odd
  $y\ge x/2$, then $3y+1$, to $(3y+1)/2$.

Let $f$ be $3/2$ up and $3/4$ down, and $k'$ the next slot, so
$fb_k(1+3.5/X)\le b_{k'}\le fb_k(1+4/X)$.

**It enters in range.** As $x<s_k+2$ and $y<s_k/2+2$, the next line is under
$fs_k+3.5$, and $s_{k'}\ge fs_k(1+3.5/X)$. Where $fs_k\ge X$ that is enough;
otherwise $b_{k'}\ge X$ bounds the entry by $s_{k'}+1$ all the same. It is at
least $fs_k+1/2=fb_k+3.75fb_k/X+1/2\ge b_{k'}$, since $fb_k<2X$.

**No line repeats.** A step moves $k$ by $p$ and $\gcd(p,q)=1$, so $q-1$ steps
meet different slots. A slot has at least
$b_k\ln2/q\ge5.82\,b_k/X\ge3.75\,b_k/X+2$ lines, so it holds its entry, jumps
and $x$. Down slots start at $4X/3$ less a constant, so their halves are over
3.8 apart, hold $x/2$ and $y$, and lie under $X$ and from $2X/3$. The lines
$3y+1$ lie in $(2X,3X)$, the lines $3x+1$ of up steps in $(3X,4X+4)$, and each
is one to one.

**It ends.** Slot 0 is entered within 5 lines of $X$. From there an even line
halves and an odd one jumps, through lines under $2X/3$, down to 2.

A step runs two or three commands and at most ten jumps, on lines under
$4X+4$, and $q-1$ steps run over $2q$; so $X=O(L)$ will do if $q$ need not be
far under $X/8.4$. It need not: the condition puts $q\alpha$ modulo one in an
arc of length about $0.72q/X$. By equidistribution its solutions with $q$ in
any fixed fraction of $(0,X/8.4]$ have positive density, and those with a
common prime $\ell$ are at most $1/\ell^2$ of them, $\sum_\ell1/\ell^2<0.453$.
So the arc's first fraction on the Stern-Brocot tree, $p_0/q_0$, has
$q_0\le X/8.4$. The build adds it to a neighbour on the tree as often as $q$
stays under $X/8.4$. The sums are in lowest terms and pass half of $X/8.4$, or
$q_0$ does. One lies $1/(qq_0)$ from $p_0/q_0$, on the side with half of the
arc's $0.72/X$, so in the arc once $q_0\ge47$, which it is for all large $X$.
`test_slotted_walks_never_repeat` replays them.

## Size

Cells take $O(\log T)$ characters. Reading the last $m$ inputs by nested
arrays, $2^m\le\frac12\log_2T$, leaves $T/2^m$ cells of `t` and at most
$O(\sqrt T)$ arrays, so $L=O(T/\log T)$ and the program has $O(T)$ characters.
The build takes the least estimate over $m$, which is no
larger than a constant times that. Every command runs once, so a run is
$O(L)$ commands and jumps.

A packed program races these two. Its words take at most $5T/8$ characters and
$T/256$ commands, on a steered walk whose loop in a loop, met at most 8,192
times, builds at most 32 arrays of 384 cells. Being raced, it ships only where it is shorter, so the bound
stands.
