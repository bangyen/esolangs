# Backstroke average-case formulas

Let $n$ be the physical input count, $b(z)=\max(1,\mathrm{bitlength}(z))$
and $u(0)=0$, $u(z)=b(z)$ for $z>0$. The halt and dump contribute
two steps and two flag bits to every path.

In a routed lookup, let $s$ be the one-based position of the
last routed input, or zero if the program is constant. Let
$m$ count routed inputs. A routed stage executes its input and
one router. An ignored stage before the last router executes
all three instructions, since a nonidentity lies ahead. This
costs $3s-m$ commands. With $r=n-s$ trailing ignored inputs,
define $Y=0$ if all their bits are zero. Otherwise set
$Y=3j-2$ for a last one at trailing position $j$, since that
slot still executes but its following no-ops do not. The
probabilities are $2^{-r}$ at zero and $2^{-(r-j+1)}$ at $3j-2$
for $1\le j\le r$. The mean steps are $3s-m+2+\mathbb E[Y]$.

The final cursor is $3s+X+Y$, where $X$ counts how many
payload entries were moved behind the running routers. In
the halving layout it is uniform on $0,\ldots,2^m-1$.
In the counted layout, every set bit moves one entry, so
$X$ has the binomial distribution with $m$ fair trials.
For a constant $X=0$. The two offsets are independent.

The shared diagram always executes $2n+2$ steps. Each level
executes its slot and a router. A router leaves the next slot at
the first cell after itself and brings the chosen pair behind
that slot. The last router places the beam on the first of
the two final entries for zero and the second for one. Its final
cursor is $K-2+t$ for $K$ parsed instructions and output bit $t$.
In all layouts the cursor advances monotonically, so its
workspace term is the mean of $u$ of the final cursor.

To obtain the tape term, scan the source instructions in order,
starting with the identity `[(0)]` assigned ID zero. A literal
instruction adds its canonical spelling to the ID list if it
is new. An input slot has two equally weighted successors, one
per spelling, with the same insertion rule. Keep the probability
of each resulting ID list and add the weighted width of the
current ID at each position. Identical ID lists can be merged.
This gives the mean tape width and accounts for the identity
input spelling also being the literal one output.

Permutations preserve the ID multiset. The first input remains
at position zero and the last identity payload entry remains
nonzero as an ID, so the measured tape is never trimmed or
extended on these paths. A routed nonconstant changes the tape
at its first router, which moves a distinct alternative router.
The shared diagram also changes the tape: its first router moves
the next input ahead of the next pair, or, for a one-input
nonconstant, swaps distinct routers. Constant programs only swap
identical no-ops, so their tape term is zero. Add the applicable
tape term and cursor mean to the two flag bits for exact mean
workspace. Slots use no runtime input, and wrapping preserves
the canonical instruction spellings.
