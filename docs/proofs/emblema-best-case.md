# Emblema best-case bounds

Constant zero on the all-zero row attains all three minima for $n\ge1$:
$5n+13$ characters, $5n+6$ commands and $5+b(5n+1)$ written bits,
where $b$ is bit length.

Every first line starts with `st+`, spells five characters per input,
and ends with a two-character halt label. A retained input uses a
three-character doubling block and a two-character slot. An ignored
input uses the same slot between a switch and a clear-and-switch.
A newline and at least the seven characters of the zero halt line
complete the size floor. Constant zero needs exactly these characters.

The initial increment and all five operations per slot execute before
any jump. Each doubling block starts positive and executes its body
at least once. Reaching the halt line takes another command, and even
the shorter zero halt executes two clears, a switch and the final print.
The constant has no doubling or conditional jump, attaining the floor.

After the input slots the position is $5n+1$ on the first line,
including the initial increment. Every run changes the line, the current
register and the printed flag. The increment changes the register pair,
which costs at least two bits. These fields and the position give the
workspace floor. On the witness the inputs are pairs of switches, so
neither register exceeds one. The position peaks at the end of the
first line, the only other line has index one, and no repetition counter
is written.

The shared route, taken only where strictly shorter, meets none of
these minima. Each of its $n$ level lines spells `*+`, the slot,
`{!+!}*` and two labels, more than five characters an input, and runs
its `*+`, the slot and at least one block pass (three commands and the
braces) before it can jump. Its runs write the repetition counter.
Every level line's position passes ten tokens, its last level line has
index at least $n-1$, and the registers, current register, counter and
printed flag add at least five bits, so its workspace is at least
$b(n-1)+9\ge 5+b(5n+1)$ bits.
