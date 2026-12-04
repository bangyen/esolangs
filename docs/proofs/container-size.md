# Container's worst source length

The default maximum is 164, 239, 334, 465 and 633 characters at one
through five inputs. From six inputs it is the packed price $P$ below.
For example, the eight-input maximum is 1,451 characters.

## Pricing the packed lookup

Let $T=2^n$, $s=\min(\max(1,\lfloor(n-2)/2\rfloor),\lceil\log_2(4n)\rceil)$,
$S=2^s$, $e=n-s$ and $B=2^e$. Split the table into $B$ unsigned $S$-bit
words. The high input counter is live for one tick. The word container
starts at the first word and adds each successive difference whose block
address is at most the counter. The low inputs select a bit of that word
by comparing successive binary place values. The selected word is live
for decoding, and the program exits after $2n+2S+2$ ticks. Since $S<8n$,
the default still takes linear time in the input count.

Put $M=2^S-1$, $d=\mathrm{digits}(M)$, $D=10^{d-1}$ and
$q=\lfloor M/D\rfloor$. Let $H$ be the fixed text length, including all
clock, input, counter, decoder and output rules, excluding the first
word's digits and the difference lines. A nonzero difference at $i$
costs its signed decimal length plus $5+\mathrm{digits}(i)$ characters.
The five characters are the newline, space and comparison with `b`.
The initial word costs at most $d$. A difference costs at most $d+1$
signed characters. Attaining that price requires descending by at least
$D$, so at most $q$ consecutive differences can attain it. Thus

$$
P=H+d+(d+6)(B-1)+\sum_{i=1}^{B-1}\mathrm{digits}(i)
     -\lfloor(B-1)/(q+1)\rfloor.
$$

Projection drops input weights and reduces the word size or count.
Its shorter word sequence also fits the full word domain and can be
extended to $B$ by repeating the last word. The unused differences cost
nothing. All fixed names, magnitudes and decoder stage counts fit the
unprojected price. The constant pulse fits inside $H$.

## Attainment

Use rank $r=q-(i\bmod(q+1))$ at block $i$. Put the word in a band starting
at $r(D+u)$ with an offset between zero and $u$. If $(q+1)u\le M-qD$,
each descending step costs $d+1$, each reset costs $d$, and the initial
word costs $d$. This realizes every term of $P$.

Through four inputs the small census gives the maxima above. At five,
the packed and threshold maxima compete. Process the sixteen two-bit
words in order. For each final word and packed price keep the largest
threshold price. An appended word adds its difference line, its internal
bit transition and the boundary transition where present. With no
ignored inputs these two prices are exact. With an ignored input the
threshold emits at most fifteen change lines and already fits below 633.
The resulting maximum of the smaller price is 633, attained by the table
`b4d552d2` in hexadecimal. At six and seven inputs use bytes `d2`
repeated up to the final byte `f5`. At eight through thirteen choose
$u=\lfloor(M-qD)/(q+1)\rfloor$. The offset is the reversed $e$-bit
block index plus the alternating $S$-bit mask starting with one,
reduced modulo $u+1$. Direct emission verifies both competing programs
are long enough. [Finite checks](../../src/esolangs/languages/container/tests/test_packed.py)

From fourteen inputs $4n\le S<8n$. Choose $u=2^{e+1}$ and offset
$2i+(1-(\mathrm{popcount}(i)\bmod 2))$. Here $M+1-qD$ is a positive
multiple of $2^{d-1}$. Also $d-1\ge e+5$ by direct pricing through 29
and $\log_{10}2>0.3$ thereafter. Hence $(q+1)u\le M-qD$.
The low $e+1$ bits are distinct tags. Rank-zero words have odd
population, so no suffix input can be discarded. All prefix inputs
matter because every word differs.

**Threshold sum.** In blocks $2^j\le i<2^{j+1}$ the leading one and the
following $j$ index bits supply $j2^{j-1}$ adjacent bit changes. Each
lies at a row of at least $S2^j$ and costs at least
$6+\mathrm{digits}(S2^j)$. Sum for $1\le j<e$.

**Shared tree.** All $B-1$ prefix parents are distinct and branch. In
each word follow its right half and right quarter. Each contains its tag
since $e+1\le S/4$. The left half of the word or left half of its right
half is fixed by rank. At either split at most $q+1$ words can have
equal halves, since the right child's tag identifies the word.
At most two right quarters are constant. Dropping all three positions
from each exceptional word leaves at least
$N=B-1+3(B-2(q+1)-2)$ distinct nonconstant nodes. At each birth depth
the generator emits an ordinary block for each distinct such residual,
even when other parents share it through relays.

Each ordinary internal name occurs in its declaration and decay, and
twice in the birth rules of at least one surviving child. At least
$B-3$ prefix parents have two surviving children: only the two constant
words can spoil the final prefix layer. For $A(k)$ the sum of the
shortest $k$ distinct base-52 name lengths, the tree therefore costs
at least $2N+4A(N)+2A(B-3)$. The $2N$ counts header colons and newlines.

Direct emission covers the tagged witnesses through eighteen inputs.
The two lower bounds above exceed $P$ for $19\le n<512$ by integer
comparison. From 32 inputs the check may use the simpler ceiling
$B(d+7+\mathrm{digits}(B))$. Indeed $H<2000(n+1)^2<B$: there are
at most $80(n+1)$ fixed lines of at most $24(n+1)$ characters, and
$B>2^n/(8n)$. The polynomial comparison holds at 32 and improves thereafter.

For $n\ge512$, $s\le n/32$. The packed ceiling is at most
$B(2.79n+9)$ using $\log_{10}2<0.31$. The upper half of the blocks
alone supplies $(e-1)B/4$ changes with row addresses of at least
$\mathrm{digits}(T/2)$ digits, exceeding that ceiling. For the tree,
$N\ge3.99B$ and $B-3\ge0.99B$. The $i$th shortest name costs at least
$\log_{52} i-1$. Summing by the integral of $\ln x$, the mean name
length for either count is at least $(e-1)/6-2$. Thus the charged
names exceed $17.94B((31n/32-1)/6-2)>B(2.79n+9)$.
The same tagged word family therefore reaches $P$ at every larger arity.

## Best-case bounds

Either constant attains all three minima on every row. For $n\ge1$, let
$d(n)$ count decimal digits and $b(x)=\max(1,\operatorname{bitlength}(x))$.
The minima are $87+d(n)$ characters, $2n$ ticks and
$145+b(n-1)+2b(n)$ written bits.

The constant source has 87 characters outside the initial countdown
literal. Each odd tick reads one byte and decrements T. The tick after
the last read sees T at zero, prints and exits. The tree and threshold
exit at tick $2n+2$, and the packed exit is later still.

Every nonconstant source includes the clock declaration and increment,
the empty input container, its first two pulse rules and its final
cancellation rule naming $2n$. These six lines alone occupy at least
$32+d(n)$ characters including their internal newlines. Each route also
declares IN, OUT, PRINT and EXIT, with a clock rule each for PRINT and
EXIT. A tree adds at least one mismatch gate with three clock rules;
threshold and packed programs add at least one input window with three
clock rules. These additional lines contribute over 55 characters
including their preceding newlines.

The seven constant container names occupy 128 bits. On the first read
IN and OUT each occupy six bits, the four values other than IN, OUT and
T each occupy one, and T has fallen to $n-1$. This is the variable peak:
before the read, IN needs only one bit and T costs at most one more bit;
afterwards T only decreases. The exit code costs one bit, and the input
cursor and successful-read counter each peak at $b(n)$.

Every nonconstant program writes the variable set. Its six common names
(empty, T, IN, OUT, PRINT and EXIT) cost 120 bits. The tree adds at least
a root, a positive leaf and a gate. The other routes add at least a
window, latch and gate. Thus names alone cost at least 144 bits, and the
clock reaches $2n$, covering the remaining $b(n-1)$ bits of the constant
variable peak. All routes also write the exit code and both input counters.
