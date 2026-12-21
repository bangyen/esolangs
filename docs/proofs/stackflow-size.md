# StackFlow worst-case source size

For every input count $n\ge1$, `size_terms(n, "")["S"]` is an upper bound on
emitted character count, attained at every $n\le19$: the reduced diagram
through $n=5$, then the stored table.

## Through five inputs

A name is local to its continuation stack, and one character long: a stack
holds at most 88 nodes.

At each nonroot height $h$, the number of distinct internal names on either
stack is at most $\min(2^{n-h-1},2^{2^h}-2)$: the positions on that side of the
expanded tree, or the masks but for the two constant leaves. The root rule costs
$42+d(n+2)$ and the other rules $42+d(h+2)$ each, where $d$ counts decimal
digits. Each bit rule costs $26+d(n+3)+d(n+4)$, with two rules at $n=1$ and
four otherwise. Stack headers, fixed rules, initial contents and separators
cost $252+89n+2(n+3)+2\sum_{i=1}^{n+4}(d(i)-1)$.

A projection onto $m<n$ inputs keeps the $n$ four-character input slots.
It uses fewer input stacks, no larger stack numbers and no larger name
budgets.

The emitted witnesses have lengths 448, 681, 944, 1207 and 1642. At five
inputs rotate the second complete list by one to keep the selector essential.
A table reading five of $n\ge6$ inputs costs the diagram's five-input worst
case plus four characters a further slot, under the stored bound.

## From six inputs

`stored_table` is always raced, so its longest program bounds the shipped one.
With $2^l$ rows a block ($l=1$, $2$ or $3$) there are $B=2^{n-l}$ blocks of at
most $K=\min(B,2^{2^l})$ kinds. The high inputs feed a Horner counter whose
stacks and rules do not depend on $n$; only the two input stacks' slots grow.
Everything but the block names has one character, so the text is fixed by $B$,
the kinds and the halves: more kinds or halves only add rules. `_stored_size`
prices each stack from its emitted text with all of them.

A kind is named once in its rule and once per block. The 88 most frequent take
one character and the rest, at most 168, two; the gate, named after them, then
takes two in its three mentions. So the spelling costs the mentions of the rest,
which is most when all kinds are equally frequent. Fewer essential inputs give
a smaller table and four characters an ignored input.

The bound is the smallest of $l=1$ (through $n=9$), $l=2$ (through $n=14$) and
$l=3$. A shuffled table with every kind equally often attains it, as the
diagram and the packed columns are longer there. At four characters a block it
is $\Theta(T)$.
