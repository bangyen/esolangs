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

The last five inputs' mask takes the answer's bit of every 32 rows, which two
mingled literals hold in the order of its positions. The mask before it takes one
of 32 such results, mingled in a tree: one bit each at the leaves, sixteen in each
half of the root. The first mask may have fewer inputs, and with $m\le4$ a
literal is not mingled.

INTERCAL permits scalar names 1 through 65,535, so the masks fit up to 327,675
inputs. An ignored input goes to one spare scalar, and a mask's assignment is split
there.

## Counting characters and state

Write $d(k)$ for decimal width. The bit of 32 rows costs at most $W_1=18$
characters. The tree over $2^r$ results quotes each of them and each mingle, so
$W_{j}=2^{r}(W_{j-1}+5)-1+d(j)$, with $r=5$ but for the last. Four levels of a mask
take $67$ characters and the fifth $25$, so its statement takes at most $97+d(j)$.
With $S=\lceil m/5\rceil+2$ statements, the bodies add 15 for the two last, and DO,
PLEASE and newlines $4S-1+4\lceil S/5\rceil$. Each ignored input adds at most two
short statements and halves the table. Each level divides the results by 32, so both
the size and the work to emit the source are linear in $2^n$.

A random table has no smaller form than its $2^n$ bits, which 16-bit literals
hold in $O(2^n)$ characters, so the class is attained.

Every statement executes once and writes at most one 32-bit scalar, so commands
and written bits are $O(n)$. The counted select runs three statements. The walk
stores at most 254 moves in one array of at most 65,535 cells and runs one
statement an input.
