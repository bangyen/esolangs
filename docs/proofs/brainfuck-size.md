# brainfuck worst-case source size

The worst program has 109, 186, 286 and 374 characters at one through four
inputs, by exhaustion. For $n\ge5$, let $T=2^n$,
$k=\min(n-2,\lfloor\log_2(3n)\rfloor+2)$, $w=2^k$, $h=n-k$ and $B=T/w$.
The exact maximum is

$$
F(n)=7T/4+15B+54n-3k+2w+71.
$$

It gives 464 characters at five inputs and 2,753 at ten.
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
mean of the two, $F(n)$. The generator also races the old generators. On a
projection to $r$ essential inputs, each discarded byte costs one comma,
outside the tree. For $r=1,2,3$ the same counts with the actual root
moves stay below $F(4)$. From four inputs, adding a bit increases $F$ by
at least one, including when $w$ doubles. Constants use at most $n+23$
characters.
[Emitter](../../src/esolangs/languages/brainfuck/lookup.py)

## Attainment

The witness doubles each row of a balanced $(n-1)$-input table, so its
pairs are 00 and 11 in equal number. One 00 becomes 10, which keeps the
last input essential, and three more become 11. The direct units then
sum to $3T/4+3$ and the inverse ones to eight fewer less two, so both
layouts cost $F$. The public generator attains the formula on the finite
witnesses from five through twenty inputs.
[Witnesses](../../src/esolangs/languages/brainfuck/tests/resource_witnesses.py)

For $n\ge20$, the halved table is made of the sixteen balanced octets
with their index from the
[Qrain proof](qrain-size.md#attainment-against-the-flag-tree).
The edited octet is unique, which preserves every prefix split, depends
on all its inputs and rules out an affine table. All other octets are
balanced, ruling out either singleton counter.

At most one repeated residual per depth can be deferred by the flag
tree. The aligned-block count in the Qrain proof applies in either
polarity and covers less than 0.081 of the $M=T/16$ octets, including
all deferrals of octet size or larger. A doubled row is a constant pair,
which the tree writes as one leaf. For each choice of deferred
nibble and pair, the sixteen brainfuck octet tours sum to at least
770 characters and each costs at most 86. Every surviving octet
starts and ends on its flag. Omitting all ancestor and definition
costs, and dropping the edited octet, leaves at least
$(770/16-86\cdot0.081)M-86>2.5T$ characters. Since $w\ge128$ and
$54n+2w+71<T/64$, the packed price is below $2T$. Thus the witness
attains $F$ in the full race.
[Octet tour check](../../tests/proofs/flag_word_bounds.py)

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
