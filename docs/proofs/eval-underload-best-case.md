# Eval and Underload best-case bounds

For every $n\ge1$, the default template and its instantiated program have
the same length. Each input slot is replaced by a literal of equal width.

| Generator | Characters | Commands | Written bits |
| --- | ---: | ---: | ---: |
| Eval | $n+2$ | $n+3$ | $8(n+2)+\operatorname{bl}(n+2)+n+1$ |
| Underload | $4n+4$ | $\min(2n+2,n+12)$ | $8(n+1)+\operatorname{bl}(4n+4)$ |

## Eval

Either constant pushes $n$ input bits and the answer, prints it and pops
the exhausted frame. The peak stack contains $n+1$ one-bit values.
The written frame contains the instantiated source and its cursor, which
reaches the source length. The stack pointer stays on its initial stack.

The ordered, counted and two-stack lookups execute at least two commands
per input slot before any conditional skip, push table entries, print and
complete the frame. Each contains at least $2n+2$ characters. The frame
alone includes at least $8(2n+2)$ source bits and the final cursor, so
even this component exceeds the constant's total workspace. The diagram
pushes the $n$ inputs and spends at least three commands per read, with
at least one read per input, so the same bounds hold for it.

## Underload

Either constant pushes the answer and $n$ one-byte input strings, drops
the inputs and prints. No command modifies its source. This gives the
$4n+4$ characters, $2n+2$ commands, stack peak of $8(n+1)$ bits and
cursor peak at $4n+4$.

Every nonconstant begins with $n$ five-character selectors followed by a
quoted tree, its execution command and the final print. Each selector
pushes a three-byte string. Thus the initial pushes alone need $24n$
stack bits. The instruction cursor reaches at least the original length:
execution inserts code into the program, and halting reaches its end.
The constant therefore minimizes both size and workspace.

Every nonconstant path executes the $n$ selector pushes, the outer tree
push and execute, and the print. Within the tree at least one unequal
split must dispatch before reaching a leaf. It pushes both arms, swaps
each into place, and executes the selector (five commands). Either
selector executes three commands. The leaf pushes its answer in one more.
Skipping equal levels or carrying a subtree adds operations to this path.
Thus a nonconstant needs at least $n+12$ commands.

AND attains that count on the all-zero row. Its nonconstant subtrees form
a single chain of decreasing heights, so no nonconstant subtree repeats
and none is carried. The root dispatches straight to a zero leaf, where
the terminal-family rule omits all unused input drops. AND ties the
constant at ten inputs and is faster from eleven.
