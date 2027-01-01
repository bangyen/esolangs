# INTERCAL worst-case source size

Let $m$ of the $n$ inputs matter. The generator ships the shortest of the packed
words, the counted select and the walk of a state machine, so its size is at
most that of the words.

## Selecting the answer

Mingle $a\mathbin{\$}b$ puts $a$ in the odd bit positions and $b$ in the
even positions. SELECT keeps the bits at the ones of its mask and packs
them right, so a mask with one bit set takes one bit.

Each five inputs, from the last back, build such a mask, starting at one. At
level $j$ (from zero), mingle the current mask with zero to put its bit $i$ at
$2i+1$. For $j<4$, adjacent XOR on the mingle of $2^{2^j}-1$ with the input keeps
every relevant mask bit except the lowest on input one. The possible change at
bit 31 is outside the mask. The new position is $2i+1-b$. The fifth input may put
the bit at 31. In `#65534$'#1$b'` bit zero is $b$, bit one is zero, bits two and
three are one and every later odd bit is one. Adjacent OR including the wrap
therefore gives all ones except bit zero, which equals $b$, and the new position
is $2i+b$.

Two inputs next to each other in the program, at levels 0 and 1 or 2 and 3, share
one select. In `#255$'a$b'` the inner mingle puts $b$ at bit zero and $a$ at bit
one, and the outer one moves them to bits zero and two under the ones of 255 at
bits 1, 3, ..., 15. Adjacent XOR then gives $1-b$ at bit zero, $1-a$ at bits one
and two, ones at bits 3 to 15, zeros from 16 to 30 and $b$ at bit 31. Mingling
with zero twice, `'m$#0'$#0`, puts bit $i$ at $4i+3\le15$ for $i\le3$. The mask
keeps $4i$ places of bits 3 to $4i+2$ below it and $(1-b)+2(1-a)$ of bits zero to
two, so the new position is $4i+3-2a-b=2(2i+1-a)+1-b$: two levels' position. The
first pair starts from one, whose bit would go to 3, so it selects `#8`, and `#3`
covers bits zero to three for `#255`. The fifth input keeps its own level.

A mask's assignment selects without an outer group: grouping only separates
operators, and a statement holds one select.

The masks may instead take five inputs from the first, the last mask taking the
last inputs. That mask is used once, so `READ OUT` selects by its expression and
the program has one statement fewer. The program is raced against the other and
exists only when no ignored input comes after the last mask's first input.

The last five inputs' mask takes the answer's bit of every 32 rows, which two
mingled literals hold in the order of its positions. The mask before it takes one
of 32 such results, mingled in a tree: one bit each at the leaves, sixteen in each
half of the root. The first mask may have fewer inputs, and with $m\le4$ a
literal is not mingled.

`READ OUT` shows the answer $a$ as `#0$"'a'$#1"`: $a\mathbin{\$}1$ is 1 or 3, and
under `#0` its bits move to the even places, 1 or 5: `I` or `V`, one character
each, so the output's shape does not tell the answer.  The page groups every
operator ("operators must be grouped"); each group takes the other mark than the
one around it.

INTERCAL permits scalar names 1 through 65,535, so the masks fit up to 327,675
inputs. An ignored input goes to one spare scalar, and a mask's assignment is split
there: the mask so far is assigned and the next level starts from its scalar. The
two inputs it parts are read a level each.

## Counting characters and state

Write $d(k)$ for decimal width. The bit of 32 rows costs at most $W_1=18$
characters. The tree over $2^r$ results quotes each of them and each mingle, so
$W_{j}=2^{r}(W_{j-1}+5)-1+d(j)$, with $r=5$ but for the last. The first pair of a
mask takes 18 characters, the second 28 and the fifth input 25, so a statement of
five inputs takes exactly $74+d(j)$ and one of fewer less; the one-level masks'
$97+d(j)$ is now only an upper bound.
With $S=\lceil m/5\rceil+2$ statements, the bodies add 25 for the two last, and DO,
PLEASE and newlines $4S-1+4\lceil S/5\rceil$, one statement fewer when the last
mask is read in `READ OUT`. Each ignored input parts at most one pair, adds at
most two short statements and halves the table. Each level divides the results by 32, so both
the size and the work to emit the source are linear in $2^n$.

A random table has no smaller form than its $2^n$ bits, which 16-bit literals
hold in $O(2^n)$ characters, so the class is attained.

Every statement executes once and writes at most one 32-bit scalar, so commands
and written bits are $O(n)$. The counted select runs three statements. The walk
stores at most 254 moves in one array of at most 65,535 cells and runs one
statement an input.
