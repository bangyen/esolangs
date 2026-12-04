# Befunge and Fish best-case bounds

In the default layout either constant attains each minimum on every input
row. Size is the area of the emitted rectangle in cells.

| Generator | Input count | Cells | Commands | Written bits |
| --- | --- | ---: | ---: | ---: |
| Befunge | $1\le n\le13$ | $2n+3$ | $2n+3$ | $2+\operatorname{bl}(2n+2)+\operatorname{bl}(2n-1)$ |
| Fish | $n\ge1$ | $2n+3$ | $2n+3$ | $7+\operatorname{bl}(2n+3)+\operatorname{bl}(n)$ |

## Befunge

The constant row reads and pops each integer with `&$`, then pushes the
answer digit, prints and halts. Every default lookup traverses a header
of distinct cells before halting. Plain and six-bit headers charge two
commands per ignored input and five per essential input before decoding.
In the nibble header the first two essentials cost nine commands together.
The third costs one and each further essential costs four. Thus every
header pays at least $2n$ for its reads and more than three for its
decoder, print and halt. Area is at least the number of visited cells.

The constant peaks at one stack bit. Its horizontal coordinate reaches
$2n+2$, the stop flag changes, and the input cursor consumes $2n-1$
characters. All lookups pay for that flag and cursor, visit a positive
column, and push a printable table cell with `g` (at least six stack bits).
This suffices throughout the cap because $2n+2\le28$.

## Fish

The constant row uses `i~` per byte and ends with a digit, `n` and `;`.
Every default lookup runs straight across a header. Its ignored reads
use two commands each; the essential reads use at least four each,
including in the packed, symmetric and integer-coordinate fallback forms.
Decoding and printing cost more than three further commands. The vertical
parity form starts with a turn, reads $n$ times, adds $n-1$ times, takes
the remainder with `2%`, then prints and halts. Its length is at least
$2n+4$. Each form visits a different cell per step, bounding area too.

Every run pushes a six-bit ASCII input byte, sets the stop flag and
advances the input cursor to $n$. The header traverses at least $2n+3$
cells along one axis, so its written coordinate reaches at least $2n+2$.
This even integer has the same bit length as $2n+3$. The constant uses
just one byte on the stack and writes no other component.
