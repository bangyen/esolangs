# REFRACTRAN's exact source and path bounds

The default template's worst length is 13, 41 and 118 characters at one
through three inputs. From four inputs the formula below gives the exact
maximum, including 213 at four inputs and 8,863 at ten.

## Three fractions per node

The input bits are exponents of consecutive primes $x_d$, starting at 5.
The initial integer also contains the root counter. Terminal counters 2
and 3 encode false and true. For a node with counter $a$, fresh marker
$m$, children $z,o$ and input prime $x$, emit these fractions in order:

```text
1/(z*m)  x/(o*m)  1/a
```

Fractions print their products as decimal integers. An inactive node misses
all three tests. At an active node the last fraction consumes $a$ and
reverses the scan. If $x$ is present, the inverse middle fraction consumes
it and releases $om$. Otherwise the inverse first fraction releases $zm$.
Both restore forward travel. On the zero path the middle test then misses
because $z\ne o$. A fresh marker prevents a previously selected child from
triggering another parent's fractions. Depth increases on the active path,
so a consumed input is never tested again.

Constants use $4n+1$ characters. For parity the initial integer is
$2^e$, where $e$ is the input weight plus one for uncomplemented parity.
The two fractions `1/3 1/4` exchange each pair of twos for a three.
The final integer is odd exactly when $e$ is even. This costs $4n+9$.

## Decimal widths

For $C$ decision nodes assign their $2C$ distinct counters and markers
from one band $[b,3b)$ with $b=10^k$. Use the smallest $k\ge1$ whose
capacity, less the input primes in the band, covers $2C$. The first two
bands contain 6 and 37 primes. For $k\ge3$ budget $\lfloor b/(2k)\rfloor$.
Indeed the number of primes exceeds
$b(3/(\ln 10+\ln 3/k)-1.25506/\ln 10)/k>b/(2k)$ by the prime-count
inequalities (3.5–6). The resulting sieve limit is
$O((C+n)\log(C+n))=O(2^n)$. [Rosser and Schoenfeld, p. 69](https://projecteuclid.org/journals/illinois-journal-of-mathematics/volume-6/issue-1/Approximate-formulas-for-some-functions-of-prime-numbers/10.1215/ijm/1255631807.pdf#page=6)

A counter or marked terminal has $k+1$ digits. Two band primes multiply
to a number in $[b^2,9b^2)$ with $2k+1$ digits. Let $C_d$ count nodes at
depth $d$, $V$ count nonterminal child references, and $D_d$ count digits
in $x_d$. Including the initial token, spaces, slashes and numerators,
the emitted character count is exactly

$$
k+1+\sum_d(3+D_d)+(3k+11)C+\sum_d C_d D_d+kV.
$$

All terms are monotone in the counts. With $r=n-d$ inputs left, each
node must occupy a distinct position and have distinct child functions.
For $B=2^{2^{r-1}}$ possible children and $u=B-2$ nonconstant ones,
$C_d\le\min(2^d,B(B-1))$. Among the first $C_d$ pairs, at most
$A=\min(C_d,u(u-1))$ can have two nonterminal children. At most
$4u$ more can have one. Thus $V_d\le2A+\min(C_d-A,4u)$.

## Simultaneous attainment

Let $h$ be the largest height with $h+2^h\le n$. Put $c=2^{2^h}$,
$m=c-2$ and $q=2^{n-h-1}$. For $n\ge6$, $c\ge16$ and
$c/2\le q\le c^2/2\le m(m-1)$. Use $q$ distinct unequal pairs covering
the $m$ nonconstant words of width $2^h$. If $q=c/2$, pair consecutive
words and append the last pair reversed. Otherwise take cyclic offsets
1 through $\lfloor q/m\rfloor$ from each word and the next offset from
the first $q\bmod m$ words. All selected pairs and their ancestors are
distinct at their height and have two nonterminal children. Every
smaller word occurs as a half of a nonconstant word, so every unequal
child pair appears at each saturated height. This attains $C_d$ and $V$
together and costs more than either special form.

At five inputs take the two unequal ordered pairs of nonconstant two-bit
words and six distinct pairs with exactly one literal. At four inputs
`1110110110010110` reaches the formula. Exhaustive generation of all
65,812 tables through four inputs gives 13, 41, 118 and 213.

## Execution and written workspace

On a decision path every fraction is scanned once, with four extra
inspections per selected zero edge and two per one edge. A final command
dumps the integer. The longest weighted path therefore gives the exact
command maximum for each template.

At each reachable counter retain the largest feasible product $F$ of
markers and unused input factors with every unconstrained bit set.
Initially $F=\prod x_d$. For either child the largest feasible product
from this parent is $Fm/x$. A zero test requires $x$ absent on entry,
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

## Best-case bounds

Either constant attains all three minima on every row: $4n+1$
characters, one step and one written bit. Every layout starts with a
root of at least one digit and includes one factor per input. Each
factor needs a multiplication sign, at least one base digit, a caret
and a one-character exponent. A constant uses base 3 for every factor,
a one-digit root and no fractions.

Every complete run dumps its final integer in binary and sets the
printed flag. With no fractions the first step performs that dump;
only the flag changes. The initial integer can grow with the input
weight and contributes zero written bits because it stays read-only.
