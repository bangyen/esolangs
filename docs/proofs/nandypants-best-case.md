# Nandypants best-case bounds

Constant zero attains all three minima on every valid row:
$8n+11$ characters, $8n+11$ commands and
$15+\operatorname{bl}(8n+10)+\operatorname{bl}(n)$ written bits.

It reads all $8n$ bits, sets B with one NAND and emits eight bits with
two toggles of A. Each operation is one character and executes once.
Constant one takes two additional commands. Every chain and bank reads
all $8n$ bits and runs a printer containing eight output instructions
and at least two toggles. Both start with the two extra operations
`v^`. The chains have only forward jumps and the bank places all reads
before dispatch. Thus at least this many distinct read and print tokens
also appear in the source.

After seven output bits, the partial byte is 48 or 49 (six bits), and its
count is 7 (three bits). The input buffer, remaining count and both tape
pointers cost at least one bit each. The token cursor is at least $8n+10$
then: the constant has executed all but its last output, the chain has
advanced past its prefix and reads, and both bank printers lie beyond
the complete read and dispatch code. The cursor for the constant-one
program is two tokens farther along. Each tape holds a one at some point
and the input cursor reaches $n$, giving the stated lower bound.

Constant zero uses only tape address zero, costing one bit on each tape
at peak. During input its shifted byte and remaining count use at most
five and three bits, with the output fields each one bit. During output,
the seven-bit prefix gives the largest control cost. On the final token
the output fields reset, more than offsetting any extra cursor bit.
