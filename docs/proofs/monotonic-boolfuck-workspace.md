# Monotonic Boolfuck workspace

At one and two inputs exhaustive native execution gives workspace maxima
25 and 31 bits, command maxima 34 and 55, and source maxima 37 and 85
characters. From three inputs the maximum workspace and execution both
occur on the all-one input to the function that prints zero exactly when
one input is zero.

## Which layout wins

Write $w=2n+3$ for the counted block width and $u=(n+1)w-1$ for the
largest setup offset. The machine starts at its rightmost set cell, so
the coordinate at offset $x$ is $x-u$. Every block sets offsets
$2,4,\ldots,w-1$ and sets offset zero if its output is one.
Constant tables take their own layout. Thus there are at most $n$
output cells set. With exactly $n$, setup takes $a=3n^2+8n+6$ commands
and the whole program has $L=5n^2+27n+16$ characters. Each input one
executes the closing bracket and retests the opening bracket. The
longest counted path executes $L+n$ commands, exceeding the tree's
$21n+13$ ceiling.

Let $A_r$ be the tree body rejecting all ones and $B_r$ the body
rejecting exactly one zero, on $r$ inputs. The two final-bit forms cost
$A_1=35$, $B_1=25$. A nonconstant node adds 23 characters. The zero arm
of $A_r$ consumes $r-1$ bytes and emits a constant one in $8(r-1)+12$
characters after cancelling opposite moves. Its leading left also cancels
the parent's preceding right. Both arms of $B_r$ are nonconstant. Hence
$$A_r=A_{r-1}+21+8(r-1)+12,\qquad B_r=23+B_{r-1}+A_{r-1}.$$
The stored tree includes two setup characters. Substitution gives
$L-(2+A_n)=n^2-2n+12>0$, so a profile omitting only output $n$ takes
the tree. At $n=3$, $2+B_n$ exceeds $L$ by 42. Its next increment is
$23+A_n>10n+32=L(n+1)-L(n)$ for $n\ge3$ by the first recurrence.
The counted layout therefore wins on the profile omitting only $n-1$.

## Set cells

Let $b(x)=\max(1,\operatorname{bitlength}(|x|))+[x<0]$.
The tape only grows, so its peak is the sum of $b$ over final set cells.
The witness sets every output coordinate except $(n-1)w-u$.
Every competing counted profile omits at least one coordinate as costly:
omitting only the cheaper final output would select the tree.
The mandatory setup coordinates are the same for every profile.

Number the input ones from zero. If the $j$th one is read at input $i$,
its coordinate is $jw+3+2i-u$. Since $i\ge j$ and all these positions
are negative, that cell costs most when $i=j$. The all-one row attains
all $n$ such costs. A row with fewer ones loses at least the final cost
$b(-(w+1))\ge5$. The consumed-input cursor always peaks at $b(n)$.

## Control and buffers

Setup, moves with empty buffers and halt use four buffer bits. The first
bit of each input leaves 24 and seven remaining, costing ten bits across
the four buffer fields. Printing costs at most eleven: outgoing 48 or 49,
seven bits used and two empty input fields. All control peaks are
therefore at most $b(L)+b(-u)+11$. On the witness's first read the
control already costs $b(a+1)+b(3-u)+10$, within four bits of that
ceiling since $4a>L$ and $b(3-u)\ge b(-u)-1$. Losing any input one
cannot increase total workspace. With all inputs one, smaller profiles
have no later post-setup PCs and the same pointer sequence. Printing
zero instead of one never increases an output field's width. Thus the
witness also wins the joint comparison over programs and rows.

Before read $i$ on the witness the PC is $p=a+i(w+14)$ and the pointer
is $x=iw+3+2i-u$. Its first bit and following move cost
$b(p+1)+b(x)+10$ and $b(p+2)+b(x+1)+10$. Subsequent junk reads have at
most nine buffer bits and the PC can gain only one bit before they end.
Empty buffers cannot beat the first read. Printing peaks just before the
last output at $b(L-1)+b(2-w)+11$: the first bit has smaller buffers,
and all later pointer addresses cost at most $b(2-w)$.
[The workspace formula](../../src/esolangs/languages/monotonic_boolfuck/proof_formulas.py)
takes the largest of these control costs and adds the tape and input peaks.

A tree path writes at most $2n+1$ cells up through coordinate $2n+2$:
it sets its origin and at most two cells per tested input. Skipping inputs
writes on the set neighbor. The pointer stays within $4n+4$ even while
exiting both guards at each level. Constants fit the same limits.
The source-size bound gives a PC width of at most $n+5$. Together these
cost at most $(2n+1)b(2n+2)+n+5+b(4n+4)+11+b(n)$ bits. This is below
the witness at $n=3,\ldots,7$ by substitution. From eight inputs,
$b(2n+2)\le n-2$, $b(4n+4)\le n-1$ and $b(n)\le n$ put it below
$2(n+1)^2-1$ bits, already required by the mandatory counted cells.

## Best-case bounds

At one input the minima are 20 characters, 20 commands and 19 written
bits, attained by constant zero on row zero. At $n\ge2$ constant zero
minimizes source at $3n+19$ characters, while returning the last input
minimizes execution at $8n+19$ commands on every row.

The constant sets $n$ consecutive cells and returns to the first in
$3n-2$ characters. Its eleven-character loop consumes a byte on each
set cell. The zero printer costs ten characters, the one printer twelve.
Every nonconstant tree and counted source spells out at least $8n$ reads,
eight outputs and one set, already at least $3n+19$ for $n\ge2$.

For execution, the zero constant costs $14n+9$ including its loop
rechecks. Counted programs execute at least $(n+1)^2$ setup sets
and $(n+1)(2n+3)-1$ setup moves before reading or printing. Both
constructions exceed $8n+19$ for $n\ge2$.

On a tree path, subtract the mandatory $8n$ reads. Through the first
tested byte the initialization and reader execute seven other commands.
With no ignored prefix they spell `1>>1<`, then a right and a left
around the seven pad bits. With a prefix, cancellation moves the
ignored commas just after the initial set and preserves these seven
commands. If the first test is the last input, the positive final-bit
handler takes twelve commands. The negated handler takes at least
twelve on either bit by tracing its two guards.

Otherwise the first fork alone executes both opening brackets, the
closing bracket and its opening-bracket recheck on the taken arm,
and the right move between guards. Together with the seven reader
commands and eight outputs this already costs $8n+20$. The last-input
projection attains $8n+19$ with the positive final-bit handler. At
$n\ge2$ it distinguishes equal-weight rows, so it keeps its tree.

Exhausting every table and row through three inputs gives workspace
minima of 19, 22 and 24 bits respectively. Constant zero on row zero
attains each. For $n\ge4$ the exact minimum is $16+b(8n+18)+b(n)$ bits. Return
the last input on row zero. Only cells 0 and 2 are set, costing
three bits. The tree has $8n+19$ characters and its pointer stays
between 0 and 3. Just before the final output, the PC costs $b(8n+18)$,
the pointer at 3 costs two bits, and the buffers cost eleven. No state
costs more: the halted PC has the same width, and reading uses at most
ten buffer bits. The input cursor peaks at $b(n)$.

Every tree sets cells 0 and 2 at its first test. Before the eighth
output it has consumed all inputs, accumulated the eleven buffer bits
and moved to a zero cell at coordinate at least 2: each leaf ends
its high-bit suffix on or to the right of its entry, and the root
final-bit handler ends at 3 or beyond. Without a fork, only the two
signed last-input handlers are possible. The negative handler has a
longer suffix and both finish at their last source character.

At a fork taking the one arm sets the tested cell as well. If the
first fork takes that arm, its extra tape bit covers any PC saving:
the distinct read commands and seven preceding outputs already put
the PC at or above $8n+7$, within one bit of $b(8n+18)$. If the
first fork takes the zero arm instead, its entire one arm precedes
the selected output in source, including eight other outputs. The
seven first-test setup and reader commands, all $8n$ reads on the
selected path and its first seven outputs then put the PC beyond
$8n+18$.

A constant sets cells 0 through $n-1$, costing at least $n+2$ bits
for $n\ge4$. Its last output at pointer $n$ and PC at least $3n+18$
costs eleven buffer bits. Since $b(8n+18)\le b(3n+18)+2$, these
terms cover the tree minimum. Counted setup alone sets at least
$(n+1)^2$ cells, already enough with the cursor throughout this range.
