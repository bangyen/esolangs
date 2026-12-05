# Taglate average-case formulas

Choose a valid input row uniformly. Write $n$ for its arity,
$m$ for the essential count, and $L$ for the emitted token count
after parsing, with `gy` and `gz` each counted once. Let $b(x)$
be bit length with a minimum of one. The instruction and input
cursor peaks are $b(L)$ and $b(n)$ on every row.

Constants and affine projections take $L$ steps. For $m\ge2$
let $V$ run over the nibble values of the projected truth table,
with the first bit of each four-row block stored least significant.
For $D$ uniform on $1,2,4,8$, set
$$
Q=\frac{1}{4\cdot2^{m-2}}
\sum_V\sum_{d\in\{1,2,4,8\}}\lfloor V/d\rfloor.
$$
The exact mean steps are
$$
L-\frac{2^{m-2}-1+(m-2)(6m+6)}{2}+4(Q-1).
$$

Each of the $m-2$ half selections tests one fair bit twice.
With $p$ remaining pairs, a zero skips the $p$ rotations
and closing token of the first guard, then the $6m+4$
rotations and closing token of the second. A one executes
both bodies once. Summing $p$ gives $2^{m-2}-1$. After
selecting the nibble, the last two independent fair bits
choose the divisor $D$. The parity loop has one opening
guard and four tokens per trip, including the closing guard.
There are exactly $\lfloor V/D\rfloor$ trips. The static token
count includes one body, hence the correction $4(Q-1)$.
All discard and seed reconstruction tokens execute once.

Let $A$ be the bit size of the literal seed, summing $b$
over its code points. Let $Z$ be the largest queue bit
size during deterministic seed reconstruction, including
its final seed. For a literal seed take $Z=A$. The
reconstruction peak can be computed once from the prefix
before the first read, applying its URL expansion, deletion,
rotation and decrement rules to the empty queue.
For nonconstant tables put $t$ equal to the trailing ignored
input count. The mean written workspace is
$$
b(L)+b(n)+
\begin{cases}
\max(Z,6(n+1)),&m=0,\\
\max(Z,A+6m,6(t+1)),&m>0.
\end{cases}
$$

Every ASCII digit read occupies six bits. All retained digits
coexist with the seed before arithmetic begins. An ignored
read before the last retained digit never raises the number
of live raw digits above $m$. Half selections rotate or drop
cells. Normalization, the affine calculation and the nibble
division only reduce queue width because each arithmetic
result fits within the sum of its operands' widths. Parity
decrements its nonnegative counter and toggles a one-bit
accumulator. At the end only the six-bit answer remains before
trailing reads. This gives the same queue peak on every row.
