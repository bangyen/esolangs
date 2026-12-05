# Retrograde average-case formulas

Let $n$ be the input count, $L$ the parsed command count and
$b(x)=\max(1,|x|.\mathrm{bitlength})+[x<0]$. Use the generated
suffix after the $2n-1$ setter and move commands, including its
move cancellations. The prefix leaves the pointer at $n-1$,
direction forward and cells $0,\ldots,n-1$ equal to the input.

Walk the suffix symbolically. A path carries a partial assignment
of input cells and a mask of toggles since the prefix. Moves and
toggles update the pointer and mask in the current direction.
For a brace, the current bit is its initial value XOR its mask bit.
If the initial bit is an unassigned input, split the path into two
equal weights and fix that bit in each child. A set current bit
jumps to the matching brace and reverses direction before advancing.
All other commands have deterministic successors. This partitions
the rows into terminal subcubes. With $f$ fixed inputs, a terminal
path has weight $2^{-f}$.

For each terminal path let $s$ be its suffix command count, $P$
the maximum $b(p)$ over its pointer positions including the prefix,
and $d$ indicate any reversal. The path costs $2n+s$ steps
including the dump. It exits forward at cursor $L$, as each
generated block restores its entry direction and the suffix walks
off the right end. Thus the cursor contributes $b(L)$, and the
printed flag contributes one bit. Direction contributes $2d$.

For either tape half, index cells by their bit positions in its
packed mask. Record every cell toggled by the suffix, including
toggles later undone. At threshold $k\ge1$, consider cells with bit
position at least $k-1$. Let $q_k$ be the number of free inputs in
that range. The probability that the half's written peak is at
least $k$ is one if the range contains a fixed one or a recorded
toggle, and $1-2^{-q_k}$ otherwise. An input one was written during
the prefix, and a suffix toggle guarantees a one on at least one
side of that command. With neither, the half stays zero and is
unwritten. Summing the threshold probabilities gives the conditional
mean peak $H$ of the half. The negative half has no input cells.

The exact means are the terminal-weighted sums of $2n+s$ and
$b(L)+P+1+2d+H_{\rm left}+H_{\rm right}$. For constant zero these
reduce to $2n+1$ steps and $b(2n)+b(n)+n+2^{-n}$ bits. For
constant one they give $2n+2$ steps and
$b(2n+1)+b(n)+n+2$ bits.
