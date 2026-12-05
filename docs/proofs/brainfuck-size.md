# brainfuck source size

The worst program has 109, 186 and 286 characters at one, two and three
inputs, by exhaustion. For $n\ge4$, let $T=2^n$, $k=\lfloor\log_2 n\rfloor$,
$w=2^k$, $h=n-k$ and $B=T/w$. The exact maximum is

$$F(n)=11T/4+16B+55n-4k+w+66.$$

It gives 390 characters at four inputs and 5,476 at ten.
[Integer formula](../../src/esolangs/languages/brainfuck/proof_formulas.py)

## Upper bound

Read the $h$ prefix bits into even cells. Each full fork uses the odd
guard between successive bits. Both arms enter and leave the next level
two cells farther right. The reader ends on the root guard, saving the
first and last moves of the root. Equal sibling tables use four moves
and one child. Expanding such a fold can only increase the price.

Each leaf writes the selected word. Its odd cell $2i+1$ holds code
$c=2f(2i)+f(2i+1)$, or $3-c$ for the inverse layout. Writing the
codes and returning costs at most $2(w-1)$ moves, plus the increments.
The two layouts together need three increments per pair. Their mean
leaf price is at most $2(w-1)+3w/4$.

The next $k-1$ bits move past a power-of-two number of cells on a one.
Each jump ends on a fresh even cell. At the selected cell, three nested
single-pass loops consume the code and unpack its bits onto two even
cells four apart. The inverse decoder initializes both bits to one and
reverses their updates. The last input chooses the bit to print.

For $h\ge2$, reading and reaching the root costs $53h-5$. The full
tree has $18(B-1)-2$ framing characters. Returning to the word costs
$2h-1$, addressing the pair costs $51(k-1)+w-2$, and unpacking,
reading and printing costs 141 or 149. Adding the mean of the two
prices gives $F(n)$. The generator takes the shorter layout and also
races the old generators. On a projection to $r$ essential inputs,
each discarded byte costs one comma, outside the tree. For $r=1,2,3$
the same counts with the actual root moves give upper bounds of 148,
219 and 315 before discarded bytes. From four inputs, adding a bit
increases $F$ by at least one, including when $w$ doubles. Constants
use at most $n+23$ characters.
[Emitter](../../src/esolangs/languages/brainfuck/lookup.py)

## Attainment

Every leaf of the witness ends in a pair of code one or two, so both
layouts travel the full distance. The total direct code sum is $3T/4+4$.
The inverse sum is eight lower, cancelling its eight extra decoder
characters. The public generator attains the formula on the finite
witnesses from four through nineteen inputs.
[Witnesses](../../src/esolangs/languages/brainfuck/tests/resource_witnesses.py)

For $n\ge20$, use the sixteen balanced octets and their index from the
[Qrain proof](qrain-size.md#attainment-against-the-flag-tree).
Complement pairs balance the unedited code sum. Changing the first
octet from 00101101 to 11111101 adds four units and preserves its
last pair. This unique odd-weight octet preserves every prefix split,
depends on all three low bits and rules out an affine table. All other
octets are balanced, ruling out either singleton counter.

At most one repeated residual per depth can be deferred by the flag
tree. The aligned-block count in the Qrain proof applies in either
polarity and covers less than 0.081 of the $M=T/8$ octets, including
all deferrals of octet size or larger. For each choice of deferred
nibble and pair, the sixteen brainfuck octet tours sum to at least
770 characters and each costs at most 86. Every surviving octet
starts and ends on its flag. Omitting all ancestor and definition
costs, and dropping the edited octet, leaves at least
$(770/16-86\cdot0.081)M-86>5T$ characters. Since $w\ge16$ and
$55n+w+66<T/4$, the packed price is below $4T$. Thus the witness
attains $F$ in the full race.
[Octet tour check](../../tests/proofs/flag_word_bounds.py)

## Execution and workspace

For a projected table use $r$ in place of $n$ when computing $h,k,w$,
with $k\ge1$. Discarded bytes add $n-r$ commands. Reading each prefix
bit costs 49 commands. Reader travel costs at most $4(h-1)$ for $h\ge2$,
a fork executes at most fourteen commands on a path, and reaching the
word takes at most $2h$. Together these cost at most $69h-4$ for $h>0$
(including the one-bit root) and zero for $h=0$. The word costs at most
$7w/2-2$, addressing at most $51(k-1)+w-2$, and decoding at most 149.
For $r\ge4$ their sum is at most $69r-18k+9w/2+90\le75r+49$.
For $r=1,2,3$ the corresponding bounds are 154, 219 and 288 before
discarded bytes. These fit $75n+49$ at $n\ge4$.

The rightmost possible cell is $2h+w+4$. At most $w/2$ cells hold a
two-bit pair code. All other cells hold single bits, apart from at most
two ASCII bytes during input or printing. Thus the tape costs at most
$2h+3w/2+15$ bits. Add the bit lengths of $2h+w+4$, $n$ and $F(n)$
for the pointer, input cursor and instruction counter. The full-support
layout bounds every projection since $h,w$ are nondecreasing. Direct
substitution covers $4\le n\le7$. For $n\ge8$, $F(n)<32T$, $w\le n$,
$h\le n-1$ and the pointer needs at most one bit beyond the bit length of
$2n$. The sum fits $7n+\mathrm{bl}(2n)+\mathrm{bl}(n)+\mathrm{bl}(47n+51)$.

At three inputs the thirty newly selected programs take at most 210
commands and 33 bits over all their rows. At one and two inputs the
generator keeps its original choices. OR still attains the registered
command and workspace bounds. Its counter uses at most $47n+51$
characters, while a full-support word lookup needs at least $49n+49$
for the normalized reads and print alone.

## Best-case bounds

For $n\ge2$, constant zero minimizes source at $n+22$ characters and
execution at $n+82$ commands. The final-input projection on the all-zero
row minimizes workspace at $8+\operatorname{bl}(n+120)+\operatorname{bl}(n)$
written bits. At one input the three minima are 99, 99 and 16,
all attained by constant zero on row zero.

The constant reads $n$ bytes into one cell, then runs a six-iteration
loop adding eight to the output cell each time. Outside the commas,
its source has 22 characters. The opening bracket executes once and
the twelve-command body including the closing bracket executes six times;
the initial move, six setup increments, final move and print bring
the total to 82 commands. Constant one adds an increment.

Every nonconstant route executes all $n$ commas, at least 48 input
decrements and at least 48 output increments. The counter reader
subtracts 24 twice per byte. Affine streams normalize every selected
byte; the packed decoder always normalizes the final selected input.
Thus even skipping every data-dependent loop body cannot beat the
constant's execution.

For $n\ge3$ each nonconstant source has at least $n+120$ characters.
The affine stream has one comma per input, at least one selected
byte's 48 decrements and 22-character toggle, and a 50-character
output tail. Ordinary tree readers spend 49 characters per input
before their output tails; counter readers spend $35n-7$ before a
tail of at least 49. Both exceed $n+120$. The direct packed decoder
alone costs 141 characters with one comma; the other $n-1$ commas
are additional, and the inverse decoder is longer. The last-input
projection emits exactly the minimum-length affine stream.

At halt the instruction cursor reaches the source length, and the
input cursor reaches $n$. Every nonconstant run moves the pointer and
has at least two allocated cells by output, including a six-bit ASCII
answer. This adds at least eight bits. The projection reads into cell
zero, skips its toggle on the all-zero row, then moves to cell one
to form ASCII zero. Its tape peaks at seven bits and its pointer at
one bit. Either constant instead pays 16 bits for tape and pointer;
the shorter cursor saves at most three bits since $n+120<8(n+22)$.

At one and two inputs, exhaust the four and sixteen tables respectively,
running every row to halt and measuring the generated source, commands
and written components. At two inputs the minima are 24, 84 and 17,
agreeing with the formulas.
