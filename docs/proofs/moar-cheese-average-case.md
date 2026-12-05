# moar cheese :3 average-case formulas

Let $b(z)=\max(1,\mathrm{bitlength}(z))$. For $n$ inputs a
constant takes $n+2$ steps and writes $9+b(n)$ bits on every
row. It executes $n$ calls to undefined names, enqueues
one byte, then halts. The only frame is the root and its
largest live instruction index is $n$.

With $m$ essential inputs, the packed lookup's queue peaks
at $2^{m-1}+1$ bytes. The symmetric lookup peaks at $m+3$
bytes. Setup enqueues the first input and the packed answer
pairs or the popcount answers with their marker. Each pass
pops the input before enqueuing the next one. Processing a
table byte or the marker removes it before any reenqueuing,
and can contribute at most one replacement. The final pass
also follows that rule. Thus the setup peak holds on every
row.

For the other terms, parse the template with its slots marked
as distinct variables. Each filled slot has the same command
shape and can only supply the name or byte `n` or `y`. Use
a recurrence with a stack of (body, instruction index) frames,
a map of installed definitions and a queue of symbolic bytes.
Advance or pop the current frame before pushing a called body.
An enqueue appends its literal or symbolic byte. A definition
replaces its name's current binding. A call uses that binding
and pushes a frame only for a nonempty body. A dequeue removes
the front byte and invokes its current definition.

When invoking a symbolic byte or name, use the fixed value if
known. If both possibilities invoke the same body or both
invoke nothing, take that successor without fixing the input.
Otherwise split the path equally and fix one value in each
child. Distinct source slots are independent fair input bits.
Each instruction costs one step. An empty frame stack halts
in one more step, as does dequeuing from an empty queue.

At each boundary sum $b(j)+b(i)$ over frames $(j,i)$ and
$8+b(j)$ over definition bindings to body $j$. Take the
maximum of each sum along the path, including the initial
root frame. The frame stack changes and the definitions
start empty. A terminal path that fixes $k$ input bits has
weight $2^{-k}$. Sum its weighted step count for the exact
mean steps. Sum its weighted frame and definition peaks,
then add eight bits per byte of the fixed queue peak, for
exact mean written workspace. The slots use no runtime input,
and folding changes separators without changing the parsed
bodies or their indices.
