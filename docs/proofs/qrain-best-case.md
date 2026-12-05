# Qrain best-case bounds

At every input count $n\ge1$, constant one attains the shortest source
and fastest execution, both $n+8$. Its $n$ reads and eight other commands
run straight through. Constant zero takes two more. A nonconstant tree
reads each byte, sets a guard, builds the result, and prints from two
queues. Its initial move to cell $2n+1$, move to the guard, guard setup,
three result commands and two prints alone exceed eight overhead commands.
A lookup likewise reads every byte; its final decoder executes six left
moves and two prints plus the instructions that prepare the output bits.
All those reads and the final decoder moves and prints have distinct
source positions (each input is consumed by its own read or a copy in
the selected prefix).

For one, two and three inputs, the exact workspace minima are 19, 29
and 37 bits, attained by constant one. Exhaust all $2^{2^n}$ truth
tables at each arity, run all $2^n$ rows to halt and sample the native
workspace at entry and after every command. The [workspace model](../../src/esolangs/languages/qrain/interpreter.py)
counts the control pair, addressed nonempty queues, pending output bits
and input cursor.

From four through seventeen inputs the exact minima are:

| Inputs | Written bits | Attaining function on row zero (inputs numbered from one) |
| --- | ---: | --- |
| 4–6 | 44 | Input $n-2$ |
| 7 | 36 | Negate input $n-1$ |
| 8 | 38 | Negate input $n-1$ |
| 9–14 | 38 | Input $n-1$ |
| 15 | 34 | Negate the last input |
| 16 | 35 | Negate the last input |
| 17 | 35 | Last input |

Every tree holds all $n$ bytes in distinct queues before splitting the
first byte, costing at least $9n$ bits including addresses. Its control
pair costs at least five bits (the source exceeds fifteen characters),
the input cursor at least three, and the partial output one.

Every lookup with two or more essential inputs has at least two suffix
reads. Immediately after raising the decoder guard, the first address
byte and the last byte remain in distinct queues (at least nine and
ten bits); the result and guard at addresses at least six and nine
add four and five. With two essential inputs, the nonconstant word
has at least one marked cell, distinct from these queues and at address
at least four, adding four bits. With three or more essential inputs
there is at least one more intact suffix byte instead. At the guard the
instruction cursor is at least sixteen and the pointer at least nine.
Together with the input cursor and partial output, this gives at least
$9+10+4+5+4+9+3+1=45$ bits.

It therefore suffices to generate both constants and both polarities
of each single input. Run each on the all-zero and all-one rows and
minimize the sampled workspace. These rows cover both values of the
tested bit. In a unary lookup every other byte is drained by eight
unconditional pops or appended after the last branch. Its digits
cost one bit each either way. Constant programs also have fixed control
and queue lengths.

From seventeen inputs onward the exact minimum is
$22+b(9n+65)+b(n)$ bits, where $b$ is bit length.

Use the last-input projection. For $n\ge2$ its tree reads the bytes
in physical order and only tests the last input, two cells left of
the result. Adding an ignored leading input adds one read, two moves
to reach the first byte's cell, two to return toward the second byte,
two between successive reads, and four on the guard's round trip to
cell zero. The two-input tree has 61 characters, giving $11n+39$.

The one-essential-input lookup marks cell one, returns to zero, and
drains each ignored byte with `,--------` before reading the last byte.
Its marker and decoder cost 80 characters, giving $9n+71$ in total.
Thus the lookup wins for $n\ge17$.

Write $L=9n+71$. The decoder ends at cell six before `<<<.<<<.`.
The latest instruction cursors at pointer widths three, two and one
are respectively $L-6,L-3,L$. Thus the control peak is $b(L-6)+3$:
the final six commands cross at most one width boundary. The input
cursor costs $b(n)$ and the first print buffers one bit. Each leading
drain starts and ends empty. On either last bit the queue peak is 18:
at guard setup the byte at zero costs nine bits, the marker at one
two, the result at three three and the guard at six four. The following
branch consumes the guard and the low input bit, and any result flip
uses at most one temporary extra bit. This gives the stated total.

To compare other routes, every source has at least $n+8$ characters,
so its control peak is at least $b(n+8)+1$. This can save at most six
bits against the witness since $9n+65<16(n+8)$. The input cursor and
partial output are common. The 32 queue bits already proved for a
multi-input lookup therefore exclude it. Trees hold at least $9n$
queue bits and constants accumulate $8(n-1)$ scratch bits.

For a unary lookup let $t$ count ignored reads after the tested input.
Those bytes are appended to cell six before printing, while cell zero
still holds the seven-bit tail and cell three the one-bit result.
For $t>0$ these queues cost at least $(8t+3)+8+3=8t+14$ bits. Two
trailing bytes already outweigh any control saving. With one trailing
byte the lookup saves at most eight characters: moving one read from
a leading drain to the end saves eight, and the negated projection's
decoder is two characters longer. At the same final walk its control
peak is thus at least $b(L-14)+3$, saving at most one bit. Its 22
queue bits exclude it too. With no trailing reads both polarities
have the same marker and the same guard-setup queue floor; the longer
negated decoder cannot lower the control peak.
