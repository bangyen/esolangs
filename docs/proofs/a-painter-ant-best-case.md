# A Painter Ant best-case bounds

Constant one on the all-ones row attains all three minima: $2n+1$
characters, $4n+2$ executed commands and $3+b(2n)$ workspace bits,
where $b$ is bit length.

The witness is `P` followed by $n$ copies of `NS`. It paints the origin
white. Both moves require a white destination, so the ant stays there.
The grid, position and instruction cursor therefore repeat at the end
of pass two. Constant zero adds a final paint. Every nonconstant layout
has a build prefix and emits an input setter and both reset commands
`SN` per input, giving at least $3n+1$ characters.

A pass of length $S$ executes all $S$ commands. Every build paints a
cell on the first pass, and painting black also leaves a stored grid
entry. The grid starts empty and no command removes an entry, so the
initial boundary cannot repeat. Completion requires at least two passes.

A painted cell charges at least three bits for its two coordinates and
colour. The instruction cursor visits $S-1$, charging at least $b(2n)$
bits. For the witness the only grid entry is the white origin, costing
exactly three bits. Neither coordinate nor the visited extent changes.
