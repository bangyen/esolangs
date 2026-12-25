# INTERCAL worst-case source size

Let $g=\min(n,4)$ and $h=n-g$. The generator ships the shortest of the packed
words, the counted select and the walk of a state machine, so its size is at
most that of the words.

## Selecting the answer

Mingle $a\mathbin{\$}b$ puts $a$ in the odd bit positions and $b$ in the
even positions. SELECT keeps the bits at the ones of its mask and packs
them right. Each high input $b$ supplies one checkerboard mask. In
`#65534$'#1$b'` bit zero is $b$, bit one is zero, bits two and three
are one and every later odd bit is one. Adjacent OR including the wrap
therefore gives all ones except bit zero, which equals $b$. Selecting
the odd-position constant with this mask keeps it when $b=1$ and shifts
it right once when $b=0$. Selecting the mingle of two words consequently
returns the entire one-child or zero-child word. The resulting word
always fits sixteen bits.

The low inputs build a one-hot mask, starting at one. At level $j$ (from
zero), mingle the current mask with zero to put its bit at $2i+1$.
Adjacent XOR on the mingle of $2^{2^j}-1$ with the input keeps every
relevant mask bit except the lowest on input one. The possible change at
bit 31 is outside the low decoder. The new position is $2i+1-b$.
After $g$ inputs this selects bit $2^g-1-\mathrm{row}$ of the literal,
in truth-table order.

INTERCAL permits scalar and array names 1 through 65,535, so the $h$
checkerboards fit up to 65,539 inputs. An ignored input goes to one spare scalar,
and the low-mask assignment is split there.

## Counting characters and state

Write $d(k)$ for decimal width. A word expression starts at
$W_0=1+d(2^{2^g}-1)$; $W_j=2W_{j-1}+7+d(j)$. The bodies cost at most

$$
W_h+29+\sum_{j=0}^{g-1}(15+d(2^{2^j}-1))+\sum_{j=1}^h(36+d(j))
$$

characters, in $S=h+3$ statements that add $4S-1+4\lceil S/5\rceil$ for DO,
PLEASE and newlines when every input is read. Each ignored input adds at most two
short statements and halves the table. Since $\sum d(j)/2^j$ converges, both the
size and the work to emit the source are linear in $2^n$.

A random table has no smaller form than its $2^n$ bits, which 16-bit literals
hold in $O(2^n)$ characters, so the class is attained.

Every statement executes once and writes at most one 32-bit scalar, so commands
and written bits are $O(n)$. The counted select runs three statements. The walk
stores at most 254 moves in one array of at most 65,535 cells and runs one
statement an input.
