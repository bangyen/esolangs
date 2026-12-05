# EGL best-case bounds

For $n\ge1$ inputs, constant zero attains all three minima on every row:
$n+6$ source characters, $n+2$ commands and $8+b(n+2)+2b(n)$ bits
of written workspace, where $b$ is bit length.

The default program starts with `2,1:`, reads each ASCII digit into
the first cell with `x`, then executes `>=` to print the zero in the
second cell. Constant one adds a literal increment. Both grid layouts
for a nonconstant table execute the initial `vv`, one unguarded read
per input and the final `=`. Their dimension headers take at least four
characters. These mandatory commands give both length and step floors.

At halt the instruction cursor equals the body length, at least $n+2$.
The input cursor and read counter both reach $n$. Reading ASCII 48 or
49 writes a six-bit cell and charges the entire grid, at least seven
bits including the second cell. Every layout changes a coordinate:
the constants move right and the painted grids move down. This costs
at least one more bit. Constant zero meets each floor and writes no
loop state.
