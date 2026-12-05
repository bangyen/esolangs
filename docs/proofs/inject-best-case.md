# Inject best-case bounds

Either constant attains the three minima on every row. For $n$ inputs
the shortest source has $9n+20$ characters and the fastest run takes
$n+7$ steps. With $b$ denoting bit length, minimum written workspace is

$$
64n+144+b(n)+b(2n)+b(n+7)+b(n+1)+b(n+3)+b(n+4)+b(n+6).
$$

The constant repeats `readto a` and a newline $n$ times, then sends
the single digit in block z. The first read fills the empty scratch
block a; subsequent reads replace its one line. After the send,
execution falls through all six lines of the two blocks. The halt
cursor is $n+7$. The rewritten lines store $8n+16$ characters without
separators. The two span names cost 16 bits and their final delimiter
indices are $n+1,n+3,n+4,n+6$. Only the scratch close moves, by one
on the first read. The input cursor and read counter reach $2n$ and
$n$ on the canonical newline-terminated stream.

Every nonconstant layout starts with $n$ reads at least as long as
`readto a`. Its source also contains a send, both three-line literal
blocks and at least one input block, already exceeding the constant's
fixed tail. Tree escapes close before the literal blocks, and lookup
branches rejoin before the send. Both layouts therefore execute the
two literal blocks and all filled input blocks on the way to exit.
This exceeds the constant's execution count and final line index.

The first read into an empty input block changes both the lines and
the span map, so both whole components count. At exit the reads,
a send, the two literal blocks and a filled input block alone exceed
the constant's stored text. The z and o spans start after the reads
and executable body, with opening and closing indices at least
$n+1,n+3$ and $n+4,n+6$ respectively. Their names and addresses
therefore cover the constant's span cost. The two input counters
are common to every layout.
