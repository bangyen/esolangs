# brainfuck source size

The worst program has 109, 186, 286 and 374 characters at one through four
inputs, by exhaustion. For $n\ge5$, let $T=2^n$,
$k=\min(n-2,\lfloor\log_2(3n)\rfloor+2)$, $w=2^k$, $h=n-k$ and $B=T/w$.
The word lookup costs at most

$$
W(n)=7T/4+15B+54n-3k+2w+71.
$$

This is the exact maximum $F(n)$ from five through seven inputs, 464
characters at five. From eight, $F(n)$ is the smaller of $W(n)$ and the
[second lookup's bound](#two-counters): 2,545 characters at ten.
[Integer formula](../../src/esolangs/languages/brainfuck/proof_formulas.py)

## Upper bound

Read the $h$ prefix bits into even cells. Each full fork uses the odd
guard between successive bits. The reader ends on the root guard, saving
the first move of the root. A leaf ends on the empty cell past the last
code of any word, and each level one cell further: the one arm's loop
exits there, and the zero arm's test one cell on fails. Equal sibling
tables use three moves and one child. Expanding such a fold can only
increase the price.

Each leaf writes the selected word. Its odd cell $2i+1$ holds code
$c=2f(2i)+f(2i+1)$, or $3-c$ for the inverse layout, less one. The
walk across the word costs $w$ moves. A pair 00 or 11 costs three
units in the two layouts together, 01 or 10 one. Some pair is mixed,
or the last input would be ignored, so the two sum to at most $3T/2-2$.

The next $k-1$ bits move past a power-of-two number of cells on a one.
Each jump ends on a fresh even cell. At the selected cell, one more unit
restores the code, then three nested single-pass loops consume it and
unpack its bits onto two even cells four apart. The inverse decoder
initializes both bits to one and reverses their updates. The last input
chooses the bit to print.

Reading and reaching the root costs $53h-5$, for $h\ge2$. The full tree
has $15(B-1)-1$ framing characters and $Bw$ moves in its leaves. The one
walk back costs $w+h$, addressing the pair $51(k-1)+w-2$, and unpacking,
reading and printing 142 or 150. The shorter layout costs at most the
mean of the two, $W(n)$. The generator also races the old generators. On a
projection to $r$ essential inputs, each discarded byte costs one comma,
outside the tree. For $r=1,2,3$ the same counts with the actual root
moves stay below 374. From four inputs, adding a bit increases $W$ by
at least one, including when $w$ doubles. Constants use at most $n+23$
characters.
[Emitter](../../src/esolangs/languages/brainfuck/lookup.py)

## Attainment

The witness doubles each row of a balanced $(n-1)$-input table, so its
pairs are 00 and 11 in equal number. One 00 becomes 10, which keeps the
last input essential, and three more become 11. The direct units then
sum to $3T/4+3$ and the inverse ones to eight fewer less two, so both
layouts cost $W(n)$. The public generator attains the formula from five
through seven inputs.
[Witnesses](../../src/esolangs/languages/brainfuck/tests/resource_witnesses.py)

## Two counters

From eight essential inputs a second lookup races the word. Its
$n-1-m-c$ first inputs fork, with $m=\min(6,\lfloor(n-2)/2\rfloor)$ and
$c=\min(8,n-1-m)$, and each leaf is a chain that writes $2^c$ chunks of
$D=2^m$ cells. A cell holds two rows as a level $h\le7$: the answer for
last input $b$ is whether $h-b$ is 1 or 2 modulo four.

The $c$ chunk inputs form an index $x$, split between two counters either
side of the cells, the right one holding $\lceil x/2\rceil$. Each
chunk but the first is a loop body nested in the one before, entered by
taking one off the counter under the head. It changes the cells from the
last chunk's levels to its own and ends on the other counter, so $x$
bodies run. Both counters are then empty.

A level has two values for each pair, and a shortest path over them moves
at most $2k+1$ in writing $k$ chunks, for every $k$: the excess is relaxed
to a fixed point over the finitely many reachable cost vectors.
[Path check](../../src/esolangs/languages/brainfuck/tests/test_boolean_brainfuck.py)
A chain is thus at most
$$(2^c-1)(D+5)+D(2^{c+1}+1)+3D+10$$
characters. Adding the reader, forks and decoder gives the bound in the
integer formula. A table whose pairs all swing by two comes within 3% of
it at eight through ten inputs.
[Emitter](../../src/esolangs/generation/two_counters.py)

## Execution and workspace

For a projected table use $r$ in place of $n$ when computing $h,k,w$.
Discarded bytes add $n-r$ commands. Reading the prefix and reaching the
root costs $53h-5$ commands, and a fork at most eleven on a path, one
fewer at the root. A leaf costs $w$ moves and at most $w$ units, the walk
back $w+h$, addressing at most $51(k-1)+w-2$, and decoding 142, or 150
for the inverse. Their sum is at most $65n-14k+4w+91$. It is attained by
the all-ones row when the inverse ships and the last word holds only
threes. From seven inputs it exceeds the $75n+49$ of OR and the other
trees; through six it is below.

The head reaches cell $\max(3h+w,2h+w+4)$. At most $w/2$ cells hold a
code of $-1$, eight bits each; the rest of the word is empty. A suffix byte adds
five bits and the prefix, the far cells and the empty ones one each. Thus the
tape costs at most $9w/2+3h+6$ bits. Add the bit lengths of the head's
reach, $n$ and the source length for the pointer, input cursor and
instruction counter. From four inputs this exceeds OR's
$7n+\mathrm{bl}(2n)+\mathrm{bl}(n)+\mathrm{bl}(47n+51)$, which is the
maximum through three.

In the two-counter lookup a fork runs one chain, and everything else runs
at most once but three loops: adding up $i$ inputs, six commands a unit;
copying the sum to both counters, $2D+8$ a unit for at most $2^{c-1}-1$
units; and moving the level out, $2D+7$ for at most seven units. Its tape
gives a cell three bits, bytes read or printed six and others one. The
caps on $c$ and $m$ keep both polynomial in $n$.
