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
the tree. The minimum beyond fourteen inputs remains open.
At sixteen inputs, XOR of the last two emits 81 characters and takes
38 bits on the all-zero row, below the constant’s 42.
