# 3x best-case bounds

At every input count $n\ge1$, either constant emits the shortest source
($n+3$ characters) and takes the fewest commands ($n+1$). Its program
reads with $n$ question marks and prints a three-character bracketed
literal in one command. Every nonconstant tree and stack lookup emits
and executes a question mark per physical input, then emits a longer
output expression ending in the print command.

Through twelve inputs the minimum workspace is
$2n+\operatorname{bl}(n+3)+\operatorname{bl}(2n-1)$ bits.
Each read pushes a rational bit: numerator and denominator cost one bit
each. A constant leaves all $n$ on the stack. Its instruction cursor
reaches the source length, and its input cursor consumes the $n$ digits
and $n-1$ separators. Every route pays at least these cursor costs.

For a nonconstant lookup the key initializer begins with four consecutive
literal threes. For a nonconstant tree the first named input executes
the same four pushes at the start of its scale operation. A nonconstant
root must name an input: skipping every input would give one answer for
all rows. Four copies of the rational 3/1 require twelve operand bits.
This covers the constant's $2n$ operand bits for $n\le6$.

For $7\le n\le14$, every nonconstant run costs at least
$22+6+\operatorname{bl}(2n-1)$ bits. In a tree, the first named read
leaves its two-bit input below the scale prefix. After the first zero
is constructed and the next four threes are pushed, the stack holds at
least $2+3+2+12=19$ bits. The named store writes a rational key and
value costing at least four more. The $n$ reads, 20-character scale, store (at least three characters)
and closing output expression (at least two) occupy at least 32 characters.

In a lookup, initialization peaks at twelve operand bits and binds key
3. An ignored input executes `?3v`, binding its bit to 3. The two
distinct bindings then cost at least ten bits: key 3 and value 3 cost
three apiece, and the other key and value at least two apiece. Bindings
persist even when overwritten. With no ignored inputs, the payload
alone pushes $2^n$ rationals before the first read. Either lookup has
at least three characters per physical input, six for initialization,
three for the two different payload values and five for output. Its
instruction cursor therefore also costs at least six bits.

This floor covers the constant through twelve inputs. At thirteen and
fourteen inputs it gives exactly 33 bits, attained by negating the last
input on the all-zero row. The emitted lookup has respectively 60 and
63 characters; its operand and binding peaks are twelve and ten bits,
with no loop entered. At fifteen inputs the same projection selects
the tree.

For $15\le n\le26$ the minimum is $32+\operatorname{bl}(2n-1)$ bits.
OR of the last two inputs on the all-zero row emits a lookup of length
$3n+34$, shorter than its $n+87$ tree. These lengths follow by emitting
the two-input OR and adding three characters per ignored lookup input
or one per ignored tree input. Its four payload entries cost nine bits:
three zeros and one three. Reads and skipped guards need at most five
more operand bits, and the final `3#3x` needs six. All cleanup stores
bind zero to three alongside the initial binding of three to zero.
The seven-bit instruction cursor, fifteen operand bits and ten binding
bits attain the bound without entering a loop.

For the lower bound, omit the common input cursor. Constants already
use at least 30 operand bits and a five-bit instruction cursor. Every
tree uses at least six instruction bits. With two or more essential
inputs, each needs its own stored key, so the nineteen operand bits
proved above and at least eight binding bits suffice. With one essential
input the tree retains all $n-1$ ignored reads, at two bits each.

For a single essential input the identity and negation trees have
lengths $n+42$ and $n+51$, by counting the one-input sources and adding
one read per ignored input. Both beat or tie the $3n+21$ lookup, and a
tie selects the tree. Every remaining lookup needs at least seven
instruction bits: each essential read adds a guard and cleanup of at
least ten characters in place of a three-character ignored read, on top
of the initializer, payload and output. With no ignored inputs the
payload alone suffices. Otherwise the bindings cost at least ten bits.
Three or more essential inputs push at least eight two-bit payload
entries. With two essential inputs the nonconstant payload costs at least
nine bits. Entering either guard charges a return address of at least
three bits in addition to the twelve-bit initialization peak. Skipping
both leaves the whole payload for the output suffix, whose pushes add
at least six operand bits in either decoder.

The same lower bound holds through 30 inputs. From 27 through 30,
use table `1011` on the last two inputs, again on the all-zero row.
It has the same lookup length and component peaks as OR, but its tree
costs $n+96$, keeping the lookup shorter through 30.

At 31, 32 and 33 inputs the minima are respectively 39, 40 and 41 bits.
XOR of the last two inputs on the all-zero row has a $3n+33$ lookup
against an $n+100$ tree. Its two zeros and two threes occupy ten bits;
the output suffix adds six. The bindings cost ten bits and both guards
are skipped, giving $26+\operatorname{bl}(3n+33)+\operatorname{bl}(2n-1)$.

To see the extra operand bit is necessary, count the two-input sources
and add one tree character or three lookup characters per ignored input.
The only two-essential-input payloads costing nine bits are the four
tables with three ones. In order `0111`, `1011`, `1101`, `1110`, their
tree lengths are $n+87,n+96,n+84,n+90$. Each beats the $3n+34$ lookup
from 31 inputs, regardless of the positions of the two reads. Every
remaining two-input payload costs at least ten bits. Skipping both guards
therefore needs at least sixteen operand bits at output. Entering one
charges at least four return-address bits (the opener follows the
six-character initializer and the payload) alongside the twelve-bit
operand peak. With more essential inputs the payload already costs
at least sixteen bits.

Every eligible lookup uses at least $3n+32$ characters: two essential
reads of weights one and two with a nonconstant four-entry payload give
that minimum, and further essential reads only enlarge it. This has
the same bit length as $3n+33$ at all three arities. With ignored inputs
add the ten binding bits; without them the payload alone exceeds the
bound. A tree with two or more essential reads uses at least seven
instruction bits (two scales plus the reads), nineteen operand bits and
eight binding bits. A constant or single-essential-input tree already
retains at least $n-1$ rational inputs.

From 34 through 61 inputs the minimum is 50 bits. Use table
`10111001` on the last three inputs and run the all-zero row. The
three-input tree and lookup have lengths 177 and 59. Each ignored
input adds one and three characters respectively, giving $n+174$ and
$3n+50$. The lookup wins through 61; at 62 the tie selects the tree.
Its five zeros on the operand stack (encoded from the five one
outputs) and three threes cost nineteen bits. All guards skip, and
the output suffix raises the operand peak to 25. The two bindings
cost ten bits. The two cursors cost eight and seven bits.

For the lower bound, each tree read either leaves a two-bit input on
the stack or binds a distinct key. The retained operands and persistent
bindings thus cost at least $2n$ bits together. Constants retain all
reads. For two essential inputs, enumerate the ten essential four-row
tables: the maximum tree length minus lookup length at 34 inputs is
$-1$ (attained by XNOR). Moving ignored reads preserves both lengths,
and each additional ignored input reduces the difference by two.
Single-input lookups already lose the race.

With at least three essential inputs a lookup has at least eight
payload characters, six initializer characters, five output characters
and three guards costing at least ten characters each in place of
three-character ignored reads. Thus its instruction cursor costs at
least eight bits. Without ignored reads the payload alone exceeds 50
bits. Otherwise add ten binding bits and seven input cursor bits.
Four or more essential inputs contribute at least 32 operand bits.
With three, if the table has $j$ ones, the complemented decoder is
selected for $j<6$. The payload then costs $24-j$ bits; otherwise it
costs $16+j$. Both cost at least nineteen. Skipping all guards preserves
the payload beneath six more operand bits at output. At the first
entered guard, the full payload and two-bit input are still present,
and the opener's address costs at least four bits. Either route supplies
the remaining 25 bits.

At 62 through 64 inputs the minimum is 51 bits. For each of the
218 three-essential-input tables, emit the tree and lookup at three
inputs and subtract their lengths (tree minus lookup). An ignored
read anywhere reduces this difference by two. The maximum difference
is 123, and among tables with five ones it is 118. Thus no five-one
lookup wins at 62, and no three-input lookup wins at 65 or later.
Every surviving three-input lookup now needs at least twenty payload
bits, plus the six operand or operand-and-address bits proved above.
Table `01101001` on the last three inputs has a 181-character tree and
58-character lookup before padding. On row zero its selected lookup
attains 26 operand, ten binding and fifteen cursor bits.

At 65 through 116 inputs the minimum is 72 bits. Use
`0110100110111001` on the last four inputs. Its four-input tree and
lookup have 311 and 86 characters, so the lookup wins through 116.
On row zero the payload has nine zeros and seven threes (39 bits).
The output suffix adds six operand bits. Bindings cost ten bits, the
instruction cursor nine and the input cursor eight.

Trees and constants already cost at least $2n$ bits. For a four-input
lookup with $j$ ones, the decoder flips for $j<10$. The payload costs
$48-j$ bits when flipped and $32+j$ otherwise, hence at least 39.
Skipping all guards or entering the first costs at least six further
bits as above. Relative to the witness of length $3n+74$, only the
payload and decoder vary: the payload can lose at most eight characters
(each nonconstant table has both digits), and the witness already has
the short decoder. Thus every four-input lookup has length at least
$3n+66\ge261$ and needs nine instruction bits or more. Each has ignored
inputs, giving the ten binding bits. With five or more essential inputs
the payload costs at least 64 bits by itself, in addition to the eight
input cursor bits.

At 117 and 118 inputs the minima are 73 and 74 bits. For each
four-essential-input table, subtract the lookup length from the tree
length at four inputs. Grouping by the number of ones from 1 to 15,
the maxima are 127, 174, 202, 227, 230, 230, 230, 227, 225, 220,
211, 202, 180, 152 and 114. A lookup wins exactly when its difference
exceeds $2(n-4)$. The cheapest surviving payload therefore costs 40
bits at 117 and 41 at 118. On row zero the last-four-input tables
`0110100110010110` and `0110100110011000` attain these floors plus
six operand, ten binding and seventeen cursor bits. Five essential
reads already require 64 payload bits, ten binding bits and the input
cursor; with no ignored reads the payload alone suffices.

At 119 through 209 inputs the minimum is
$95+\operatorname{bl}(3n+114)+\operatorname{bl}(2n-1)$ bits.
Use parity of the last five inputs with its all-zero entry changed to
one. Its five-input tree and lookup have 531 and 129 characters.
Padding therefore selects the lookup through 205. For 206 through 209
use `10011000100110111011100101101001` on the last five inputs.
Its tree costs $n+533$ characters, its lookup $3n+114$, and it also
has 17 ones. At 209 the lookup wins by one character. Row zero skips all
guards. The 17 zeros and 15 threes cost 79 operand bits, the decoder
adds six and the two bindings cost ten.

No four-input lookup wins from 119 onward. With five essential reads
and $j$ ones, the payload costs $96-j$ bits for $j<18$ and $64+j$
otherwise. Only $j=17$ attains 79, and all such lookups have the
witness length. Every other payload costs at least one extra bit.
It can save at most one instruction-cursor bit: only the payload
and decoder lengths vary, saving at most sixteen characters from
$3n+114$. Skipping or entering a guard still costs at least six
additional bits, and an ignored read forces ten binding bits.
With six or more essential reads the payload alone costs at least
128 bits, exceeding the witness throughout this interval.

At 210 through 215 inputs the exact minima are 114, 115, 116, 116,
117 and 118 bits. The following five-essential-input words attain them
on row zero after padding on the left.

| Inputs | Ones | Word |
| --- | ---: | --- |
| 210 | 17 | `01101001101110011011100110011000` |
| 211 | 16 | `01101001101110011001100010010110` |
| 212–213 | 15 | `01101001101110011001100010001001` |
| 214 | 14 | `01101001100110001001100010010110` |
| 215 | 13 | `01101001100110001001100010001001` |

To bound all five-input trees, fix key lengths 10, 10, 7, 7, 4 in
depth order and one for the result. Frequency ordering and sharing
can only shorten the plain tree. The root must split into distinct
16-row halves. Enumerate the 65,536 possible halves separately.
Price the left with incoming result one and the right with incoming
result zero, one or unknown, as returned by the left. A constant costs
zero if unchanged, otherwise six to write zero or three to write one.
A projection costs three plus its key length and leaves an unknown
result. Equal halves cost one copy. For a split add its key, two
opening characters, and one closing character if the right child
closed a guard or four otherwise. The two child results merge to their
common value or unknown. The root's right half uses the same closing
rule. Include five reads, five 20-character scales, five two-character
stores with their keys, and the nine-character output.

For each ones count and intermediate result, retain the two longest
distinct halves on each side (including the root closing cost on the
right). This suffices because each left half excludes only itself on
the right. For total ones counts 1 through 31, subtract the lookup
length from the largest combined price $P$ and compute
$5+\lfloor(P-\mathrm{lookup}-1)/2\rfloor$. These upper limits on the
last winning arity are, in order,

```
78 112 136 158 172 186 198 211 212 214 215 215 215 214 213 211
210 209 209 207 203 198 194 189 178 167 153 139 120 98 70
```

The five-input payload and guard floors above now give the displayed
minima; every surviving five-input lookup has a ten-bit instruction
cursor throughout 210–215. No five-input lookup can win from 216 onward.

At 216 through 384 inputs the minimum is
$175+\operatorname{bl}(3n+186)+\operatorname{bl}(2n-1)$ bits.
Concatenate the 211-input and 210-input witness words in that order
to obtain the essential six-input table. Its tree and lookup have
905 and 204 characters before padding; at 356 the prices are 1,255
and 1,254. The 33 ones encode as zeros, giving $33\cdot2+31\cdot3=159$
payload bits. As above, skipping all guards adds six operand bits,
and the two bindings cost ten. Entering a guard also pays at least
six bits beyond the payload. Among six-input tables with $j$ ones,
the payload costs $192-j$ for $j<34$ and $128+j$ otherwise. Only
$j=33$ reaches 159 bits, always at the witness length. Another payload
can save at most one instruction-cursor bit, since only the 64 entries
and decoder vary. Seven essential reads already cost at least 256
payload bits, and trees cost at least $2n$ bits.

For 357 through 384 use the 33-one word
`0110101110111001101110010110100110010110100110001011100010011000`.
Its unpadded tree costs 962 characters; at 384 its lookup wins
1,338 to 1,340. No six-essential-input lookup wins beyond 397.

To verify the cutoff, extend the 16-row calculation above. For a block
of height $h$ group by ones count, incoming and outgoing result (zero,
one or unknown), and whether a guard was closed. Keep the maximum
fixed-key body length per group. Enumerate the 16-row groups exactly,
using key index $h$ for the input at a node of height $h$ and index
zero for the result. For heights five and six, each group supplies an
equal-halves candidate at twice its ones count and the same price.
Also admit the leading input projection at cost $3+|K_h|$, where
$K_h$ is key $h$. Deeper projections have equal halves. To split,
combine any two groups whose intermediate results agree, adding
$|K_h|+2$ and either one or four closing characters according to the
right group. Mark the combined guard closed. Allowing identical halves
in this split can only raise the bound.

At height six take incoming one, add the six reads, stores and output
($138+\sum_{i=1}^6|K_i|+9$ characters altogether), and subtract the
six-input lookup length for that ones count. Applying the strict
padding cutoff as above gives at most 387 inputs for 33 ones and at
most 397 over all counts (the latter at 23 ones).

At 398 through 697 inputs the exact minimum is
$335+\operatorname{bl}(3n+322)+\operatorname{bl}(2n-1)$ bits.
Append `0010100110111001100110001001011001101001101110011011100110011000`
to the 384-input witness word. This seven-essential-input table has
65 ones, a 1,724-character tree and a 343-character lookup before
padding. The lookup wins through 697 inputs. Row zero attains the
319-bit payload, six extra operand bits and ten binding bits. As for
six inputs, this payload is uniquely cheapest by ones count: it costs
$384-j$ for $j<66$ and $256+j$ otherwise. Any competing seven-input
lookup can save at most one instruction-cursor bit. Eight essential
inputs require 512 payload bits alone. The intervals 385–397 and
698 onward remain open.

For all arities the minimum workspace is $\Theta(n)$. A constant gives
the linear upper bound. Trees retain or bind every input, giving the
$2n$ floor above. For a winning lookup with $m$ essential inputs, it
suffices to show $n=O(2^m)$: its initializer pushes all $2^m$ payload
entries before the first read, at two or more bits each.

Bound the length of the competing plain tree by assigning key zero to
the result and key $m-d$ to the input at depth $d$ (root depth zero).
The generator's frequency ordering can only shorten this assignment.
A key with index at most $h=m-d$ costs at most $1+3h$ characters.
A split emits that key, two opening characters and at most four
closing characters. A projection emits one result key, its input key
and two commands. Either fits in $7+3h$ characters outside children.
A constant writes at most six characters. Charging every potential
internal node and every bottom leaf therefore bounds the body by
$$
6\,2^m+\sum_{h=1}^m2^{m-h}(7+3h)\le19\,2^m .
$$
The prefix costs at most $n+m(23+3m)$ for reads, scales, keys and
stores, and the result-key-zero output suffix costs nine characters.

A winning lookup has at least $3n$ read characters and $2^m$ payload
characters. Comparing lengths gives
$2n<18\,2^m+m(23+3m)+9$. The lookup needs at least $2\,2^m$
workspace bits, so a workspace minimizer using a lookup has
$m=O(\log(n+1))$ by comparison with the constant. Substitution gives
a workspace floor of $2n/9-O(\log^2(n+1))$ bits.

For $n\ge37{,}749{,}720$, minimum workspace is at least
$14n/29$ bits. Price the source and operand bits of each lookup entry
together. Within a 256-row block let $k$ count the two-character
entries. Its payload has length $L=256+k$ and costs $P=768-k$ bits.
The generator uses one decoder for the whole table; globally there
are at most $2^{m-1}+1$ two-character entries.

Use the fixed-key group recurrence above through height eight. At each
height the maximum body prices over all incoming states are 187, 387,
787, 1587 and 3190 for heights four through eight. Let $C_j$ be the
height-eight maximum at ones count $j$, including all outgoing states.
The following maxima over $0\le k\le256$ give the block inequality
$7(C_j-L)-29P\le762+\lambda(k-128)$ for either decoder.

| Two-character entries | $j$ | $\lambda$ | $\max_k(7C_j-94\cdot256+22k-\lambda(k-128))$ |
| --- | ---: | ---: | ---: |
| Ones | $k$ | 11 | 762 |
| Zeros | $256-k$ | 32 | 762 |

For $B=2^{m-8}$ blocks, summing the last term adds at most 32, since
the decoder is fixed and $\sum k\le128B+1$. Collapsed branches can
omit block costs. Above the blocks, splits cost at most $|K_h|+6$
at height $h$. Per block their sum is at most $19+3/64$: heights
9–15 use 13-character keys, and from 16 onward the excess above 13
is at most $3(h-15)$, weighted by $2^{8-h}$. This allowance also
covers a projection or constant at an internal node.

Beyond the three characters per physical read, the lookup guards
emit at least $2^{m-1}-1=128B-1$ discard commands (sum half of each
weight greater than one). Write $P_{\rm total}$ for all payload bits.
A winning lookup therefore satisfies
$$
14n < 29P_{\rm total}
 + [762+7(19+3/64-128)]B+32+7[m(23+3m)+10].
$$
The coefficient of $B$ is $-43/64$. The total correction is $-7102$
at $m=23$; thereafter $B$ doubles while the positive terms grow by
less than a factor of two. For $m\le22$ the earlier length comparison
requires $2n<75{,}499{,}439$. The full payload is live before
the first read, and trees and constants already cost at least $2n$.
