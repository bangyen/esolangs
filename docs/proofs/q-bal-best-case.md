# Q-BAL best-case bounds

At every input count $n\ge1$, full parity attains all three minima:
$3n+8$ characters, one command and $4+\operatorname{bl}(n)$ workspace bits.

The parity source wraps $n$ copies of `in` and $n-1$ plus signs in
`(...)|2->out`, adding nine characters. Ignoring an
input adds a two-character zero weight, and complementing adds `+1`.
A constant wraps the same sum with a digit, a zero multiplier, parentheses
and the output attachment, costing $3n+10$. A lookup retains all reads
and separators and adds at least a one-digit numerator and `/2^` before
the parity wrapper.

Every route emits one attachment and reads every input line in that command.
The initial program-counter queue holds 1 and the final queue holds 2,
costing three bits including its key. Each encoded input line is a digit
and a newline, so the cursor reaches $2n$ and costs $1+\operatorname{bl}(n)$ bits. At command boundaries all other components retain
their initial values, so every complete run attains the same workspace.
