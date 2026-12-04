# Piet best-case bounds

At scale one, default minimum area is $\Theta(n)$ codels, minimum
execution is $2n+O(\sqrt n)$ steps, and minimum written workspace is
$\Theta(\log(n+1))$ bits. Through 37 inputs the exact step minimum is
$2n+1$, attained by the last-input projection.

Every construction needs at least $2n$ operations. A literal product
or majority with $m$ essential inputs reads $n$ numbers, pops $n-m$
ignored ones, combines $m-1$ retained values and prints. Constants
pop the first $n-1$ inputs, then prepare and print their result.
Both table lookups spend at least two operations per input building
the row number before printing. Each operation occupies its own
colour block and takes a transition; a separate final step detects
the blocked exit. This gives floors of $2n+1$ codels and $2n+1$ steps.

The last-input projection has $n-1$ read/pop pairs, one read and one
print. All $2n$ operations use unit blocks. Its flat strip occupies
$3(2n+2)$ codels and executes exactly $2n+1$ steps. The area race can
only reduce that area. The competing packed layouts add a push/pop
pair and a bounded number of turn and bridge steps per lane. Their
column budgets are $\sqrt{2n}+O(1)$; each full lane fits that many
unit operations up to a bounded end allowance. There are therefore
$O(\sqrt n)$ lanes, giving the execution upper bound in either layout.

For $n=1$ through 37, render those operations as a strip and compare
with the three default short-bridge layouts, retaining the strip on
an area tie. The strip wins throughout. At 38 the projection packs
into 231 codels against the strip's 234 and executes 110 steps.
The exact minimum there remains open.

All runs write the successful-read count and input cursor, reaching
$n$ and $2n-1$ respectively. On the projection's zero row the stack
holds at most one input bit between operations. A packed turn adds at
most two small operands and consumes them before the next lane.
Direction, chooser and halt flag have bounded width. Both raster
coordinates are bounded by the linear area, giving the matching
logarithmic workspace upper bound.

Through 18 inputs the exact minimum area is $6n+6$ codels. A strip
has three rows and at least $2n+2$ columns, including the entry and
halt blocks. A packed raster adds two operations to the original
sequence, so its horizontal runs occupy at least $2n+2$ codels. With
one or two lanes it has at least three rows per lane (the last lane
after a turn is separated by three rows). Hence its area is at least
three times the total run length.

With three or more lanes the height is at least seven. For a column
budget $C\ge18$, the first lane starts at column two and has room
$C-6$. Its first rejected block has size at most two: the special
penultimate block and final pop would both fit on the second lane.
Thus it uses at least $C-7$ codels, and the right turn extends three
columns past the end of that run. The width is at least $C-1\ge17$.
The resulting 119-codel floor exceeds $6n+6$ through 18 inputs.
The last-input strip attains the minimum throughout.

Through 37 inputs minimum workspace is
$b(2n+1)+3+b(2n-1)+b(n)$ bits, where $b$ is bit length. In addition
to the two input counters, every run writes the halt flag. A flat
strip reaches column $2n+1$ or higher; its two-coordinate position
costs at least $b(2n+1)+1$ bits and the first read charges at least
one stack bit. The same floors apply to a single packed lane, whose
horizontal run alone spans at least $2n+2$ codels.

For multiple lanes, even the special three-codel fit check leaves at
most two unused codels on the first lane. Its run therefore reaches
at least column twelve, charging at least five position bits. Turning
west charges two direction bits, and duplicating the first turn operand
puts two integers on the stack. These components total at least nine
bits, covering $b(2n+1)+2$ throughout the claimed range. On row zero
the last-input strip attains the position and stack floors with a
fixed direction and chooser.
