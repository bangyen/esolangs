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

Beyond 26 inputs the workspace minimum remains open. At 27 the OR tree
is shorter than this lookup.
