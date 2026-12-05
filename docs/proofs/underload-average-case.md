# Underload average-case formulas

Choose the input row uniformly and keep the emitted wrapping.
Let $L$ be the filled source length in bytes and $b$ be bit
length. A constant takes $2n+2$ steps plus its number of
whitespace commands outside quotes. Its written workspace is
$8(n+1)+b(L)$ bits. The stack peaks after pushing the answer
and $n$ inputs. The program is read-only and the cursor ends
at $L$.

For nonconstants, use the promise-tree states from the
[workspace calculation](../../src/esolangs/languages/underload/proof_formulas.py).
A state is the remaining command string and stack. For each
state compute $E$, the mean remaining steps, and a distribution
of pairs $(d,h)$ giving remaining bytes spliced and maximum
stack payload bytes, including the present stack. At an empty
command string take $E=0$ and unit mass at $(0,h_0)$,
where $h_0$ is the current stack payload.

A quote pushes the literal contents and consumes the whole
quote in one step. Swap, drop, concatenate and duplicate
update the stack. Printing pops, and whitespace outside a
quote takes one step without changing the stack. Executing
a string pops it and places its contents before the remaining
commands, splicing $q$ bytes for a string of length $q$.
Other commands splice zero bytes. For each successor add
one to its step cost and map each pair $(d,h)$ to
$(q+d,\max(h_0,h))$. Mix these distributions using the
successor probabilities. Cache by remaining string and stack.

In the normal loader a selector is an unresolved three-byte
string until executed. Its two executions prepend `!^:` and
`~!^` with equal weights. Dropping an unresolved selector
requires no branch. A copy operation in the generated tree
duplicates only an answer. A carried promise is ordinary
code on the stack, so executing or discarding it uses the
same recurrence. In the narrow loader instead branch at
the input slot, choosing drop or concatenate with equal
weights. This preserves all bytes in the quoted selector,
including line breaks. Each slot draws a distinct fair bit.

From the initial state the exact mean steps are $E$ and
the mean written workspace is
$$
\sum_{d,h}\Pr(d,h)\bigl(8(L+d+h)+b(L+d)\bigr).
$$
Every nonconstant splices nonempty code. Its program only
grows, the cursor reaches the final length, and the stack
peak is measured independently. There is no runtime input
cursor.
