# BFStack best-case bounds

Returning the last input attains all three minima for every $n\ge1$:
$2n$ characters, $2n$ commands and $6+\operatorname{bl}(2n)+
\operatorname{bl}(n)$ written bits. The projection emits $n-1$ copies
of `,<` followed by `,.`. Every row leaves just its final ASCII byte
on the stack; no loop runs.

For a block of $r$ unread inputs, both the source and any taken path
cost at least $2r$. A projection reads each byte, pops every unselected
byte and prints. A constant drains with `,<` and then builds the answer.
The indexed encoder charges two commands per ignored byte and at least
a comma and a decrement per essential byte before reaching its decoder.
These charges are distinct source characters as well as executed commands.
In the recursive construction an ignored prefix contributes `,<`; a
branch starts with a push, increment and read before either child runs.
Induction on the remaining inputs gives the same lower bounds whichever
child supplies the answer.

The instruction cursor reaches the source length and the input cursor
reaches $n$. Every run pushes at least one six-bit ASCII digit onto the
data stack. In the last-input projection the stack never holds a second
byte, so its peak pays exactly these three costs.
