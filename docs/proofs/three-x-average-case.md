# 3x average-case formulas

For $n$ inputs a constant takes $n+1$ steps, including the
bracketed print as one command. It writes
$2n+b(n+3)+b(2n-1)$ bits, with
$b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
Each read leaves a two-bit rational on the stack.

A stack lookup with $T$ payload entries, $Z$ of which encode as
zero, takes $6+T+Z$ commands before the reads. The initializer
costs six, and each payload entry pushes a three and retrieves
zero when needed. Let $D(w)$ be one at $w=1$ and $2+w/2$
at larger positive weights. The mean step count is
$$6+T+Z+F+3g+
\sum_{w>0}\left(4+\tfrac12(D(w)+5)\right),$$
where $g$ counts ignored reads and $F$ is five for the flipped
decoder or nine otherwise. An ignored read takes three commands.
An essential read takes four when its guard skips. When entered
it adds $D(w)$ discard commands, four to make zero and one to
leave the guard.

For tree steps and workspace on either nonconstant layout, use
a recurrence on the emitted program. The state carries a concrete
cursor, a stack of symbolic rationals, a stack of loop opener
addresses, a binding map, the input read count and a partial
input assignment. A read pushes the diagram with leaves 0 and 1
on the next independent input. Arithmetic replaces $a,b,c$ with
$(c-b)/a$ pointwise, preserving exact fractions. Use ordered
decision diagrams, splitting operations at the earliest variable
present and merging equal children.

For a guard, test whether the top is zero. A zero skips the
opening guard or leaves the closing guard. A nonzero pushes the
opening address or sends a closing guard back to its body.
On a store or lookup, resolve the key. Whenever the guard result
or key is nonconstant under the current assignment, split on
its first free variable and retry in both children, each at
half weight. Stores pop the key and value, then bind the value.
Lookups replace a key by its binding or by three if unset.
Swaps and prints edit the operand stack as usual. Count one
step per command and stop at source end.

For a rational $q$, its width is $b(\mathrm{num}(q))+
b(\mathrm{den}(q))$. At each boundary sum these widths over the
operand stack and separately over both keys and values in the
binding map. Keep a pointwise peak diagram for each sum, including
overwritten bindings when they were live. Also track the peak sum
of the widths of the active loop opener addresses. All three
components start empty, so an unwritten component has zero peak.

At each terminal path compute the conditional mean of the peak
diagrams by averaging free children and following fixed ones.
Add the loop peak and the two cursor costs $b(L)+b(2n-1)$,
where $L$ is the source length and the row uses single separators.
Weight by $2^{-k}$ for a path with $k$ fixed bits and sum for the
exact mean workspace. Weighting its command count instead gives
the exact mean steps. The recurrence includes the tree's deferred
blocks and both payload polarities of the stack lookup.
