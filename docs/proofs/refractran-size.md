# REFRACTRAN worst-case source and path bounds

The default template's worst length is 13, 38, 75 and 111 characters at
one through four inputs, by generating all 65,812 tables. From five inputs
$S(n)$ below bounds it. The generator emits the shortest of a decision
diagram and up to three banks, so the least of their bounds holds for every
table.

## The bank

Let $c$ low inputs index $w=2^c$ columns and the other $h=n-c$ index
$R=2^h$ chunks. Every name below is a distinct odd prime. $A_s$ is the
product of the primes of the high inputs set in $s$, $L_j$ that of the low
inputs set in $j$, and $N_s$ that of the columns $d_j$ chunk $s$ marks: the
rows whose answer is not column $j$'s more common one. With $A_0$ replaced
by $t$, emit

```text
t*inputs   1/(k*z) ... L_j/(k*z)  L_j*d_j/(k'*z) ...   y/q  y/(t*z)   ... N_s*g_s/A_s ... N_0*g_0/t
```

with $j$ ascending and $s$ descending. Tags $k$ use 2, the low input primes
outside $L_j$ and primes of their own; $k$ is odd exactly when its answer
is one. Guards $g_s$ use $N_s$'s primes and primes naming nothing else.

**Forward.** Decoder denominators need $z$, the turn's need $q$ or $z$, and
the integer has neither. The bank's first firing denominator is the first
$A_i\mid A_s$, so $i\subseteq s$; supersets of $i$ precede it, hence $i=s$.

**Back.** The integer is now $N_sg_sL_j$, times $t$ if $s\ne0$. A chunk
$i>s$ fires only if $N_ig_i\mid N_sg_s$. The $N$ are squarefree and guards
add no column prime outside $N_i$, so then $N_i\mid N_s$ and $g_i\mid g_s$,
but $g_i>g_s$ for every such $s$. The turn's numerator $y$ is absent. In the
decoder, the same superset argument selects column $j$, its marked fraction
first, which fires exactly when $d_j\mid N_s$.

**Out.** The integer gains $kz$. A decoder fraction passed on the way holds a
tag dividing neither an earlier $k$ nor, sharing no prime with it, the rest.
If $t$ is present, the last turn fraction takes $tz$ for $y$ and the one
before it $y$ for $q$. No high input prime or $t$ is left, so the bank is
passed and the integer dumped. It is even exactly when $k$ is.

## The bank's characters

There are $F=2w+2+R$ fractions at most. A number takes at most one digit
more than its logarithm, so separators and first digits cost at most $4F$,
the root 1 and each input `*p^$` 4. The rest is $\sum\log_{10}$ over the
factors. A column prime is used at most $R/2+1$ times, a high input's
$R/2+1$, a low input's and $z$ at most $2w+1$, $t$ three times, $y$ twice
and $q$ once. The generator gives smaller primes to names used more, which is
the least sum for a table's uses, so no more than any fixed order gives for
these maxima. The $i$-th tag's odd part is at most the $i$-th integer $u_i$
over the tags' own primes: the next such integer above every earlier odd
part divides no earlier tag, with or without a factor of two. Likewise $g_s$
is at most the $(s+1)$-th integer $v_{s+1}$ prime to every other name. Thus

$$
B_c(n)=1+4n+4F+\Big\lfloor\sum_i U_i\log_{10}p_i
+\sum_{i\le2w}\log_{10}2u_i+\sum_{i\le R}\log_{10}v_i\Big\rfloor,
$$

$U_i$ the maxima in descending order and $p_i$ the odd primes. An ignored
input costs 4 characters, less than an input of either form. $S(n)$ is the
least of the diagram's bound below and $B_c(n)$ over the raced $c$; the
diagram's is $O(2^n)$, so $S$ is. It is 198, 749, 2,107 and 6,758 at five,
eight, ten and twelve inputs.

## Three fractions per node

The input bits are exponents of consecutive primes $x_d$, starting at 5.
The initial integer also contains the root counter. Terminal counters 2
and 3 encode false and true. For a node with counter $a$, fresh marker
$m$, children $z,o$ and input prime $x$, emit these fractions in order:

```text
1/(z*m)  x/(o*m)  1/a
```

An edge to a child's first parent in emission order drops $m$.

Fractions print their products as decimal integers. An inactive node misses
all three tests. At an active node the last fraction consumes $a$ and
reverses the scan. If $x$ is present, the inverse middle fraction consumes
it and releases $om$. Otherwise the inverse first fraction releases $zm$.
Both restore forward travel. On the zero path the middle test then misses
because $z\ne o$. A released child passes only parents emitted after
the releasing one. Those edges carry their own fresh markers, which are
absent, so none fires; the bare first-parent edge comes before every
other parent. Depth increases on the active path,
so a consumed input is never tested again.

Constants use $4n+1$ characters. For parity the initial integer is
$2^e$, where $e$ is the input weight plus one for uncomplemented parity.
The two fractions `1/3 1/4` exchange each pair of twos for a three.
The final integer is odd exactly when $e$ is even. This costs $4n+9$.

## Decimal widths

Counters and the markers of nodes with a marked edge take the smallest
primes past the inputs, in reading order. With $C$ decision nodes that is
at most $2C$ labels, each at most $w$ digits, where $w$ is the width of
the $2C$-th such prime. Let $C_d$ count nodes at depth $d$, $V$ count
nonterminal child references, and $D_d$ count digits in $x_d$. Every
nonroot node has one bare edge, so $V-C+1$ nonterminal edges multiply
two labels; a literal edge is at most $2$ or $3$ times a marker.
Including the initial token, spaces, slashes and numerators, the
emitted character count is at most

$$
w+\sum_d(3+D_d)+\sum_d C_d(8+D_d)+wC+w(C-1)+2w(V-C+1)+(w+1)(2C-V).
$$

The coefficient of $V$ is $w-1\ge0$, and every term grows with $C$, so
these maxima bound it. The sieve limit is $O((C+n)\log(C+n))=O(2^n)$.

All terms are monotone in the counts. With $r=n-d$ inputs left, each
node must occupy a distinct position and have distinct child functions.
For $B=2^{2^{r-1}}$ possible children and $u=B-2$ nonconstant ones,
$C_d\le\min(2^d,B(B-1))$. Among the first $C_d$ pairs, at most
$A=\min(C_d,u(u-1))$ can have two nonterminal children. At most
$4u$ more can have one. Thus $V_d\le2A+\min(C_d-A,4u)$.

## Execution and written workspace

On a decision path every fraction is scanned once, with four extra
inspections per selected zero edge and two per one edge. A final command
dumps the integer. The longest weighted path therefore gives the exact
command maximum for each diagram.

In a bank, let the chunk's fraction be at $a$, the decoder's at $i$ and the
last at $e$. The run inspects $a+1$, then $a-i$, then $e-i$ fractions, two
more if $s\ne0$, and dumps. The written integer takes at most six values,
each a product of the primes above. Maximizing both over every chunk and
column is exact, since every row is feasible.

At each reachable counter retain the largest feasible product $F$ of
markers and unused input factors with every unconstrained bit set.
Initially $F=\prod x_d$. For either child the largest feasible product
from this parent is $Fm/x$, with $m=1$ on a bare edge. A zero test requires $x$ absent on entry,
while a one test consumes it. Every untested bit is free on this prefix.
Maximizing incoming products at shared nodes is therefore exact. The
intermediate reflection only divides the integer, so the peak $P$ is the
largest counter times its product, including the root and both terminals.
The integer, direction, cursor and print flag then use
$\mathrm{bl}(P)+2+\mathrm{bl}(3C)+1$ written bits.

A constant writes only the print flag in one command. For parity the
all-ones row maximizes $e$. The two fractions and dump take
$3+2\lfloor e/2\rfloor$ commands. Cursor and print flag use three bits;
with a reflection the direction adds two and the initial integer adds
$e+1$, since every exchange reduces its value.
