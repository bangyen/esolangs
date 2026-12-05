# Qrain average-case formulas

Use the emitted command string. Represent every queued bit as an
affine XOR of the independent input bits and a constant. The tape
queues and pending output queue start empty. A read appends
$(B_i,0,0,0,1,1,0,0)$ for input $i$. The plus command appends
one XOR the current queue front XOR the output front. An empty
front is zero. Dequeue removes one bit. A dot transfers up to
eight current bits and removes the first eight pending bits if
a byte is complete. Thus each stored bit remains affine.

A path tracks the instruction and tape cursors, both kinds of
queue and a system of linear equations over $\mathbb F_2$.
Reduce the tested front at a bracket against that system. If
it reduces to a constant, take its prescribed successor.
Otherwise extend the system with the front equal to zero in one
successor and one in the other. Each extension has half the
parent probability because the unresolved linear form is
balanced on the parent solution space. Opening brackets skip
past the match on zero, and closing brackets jump back past
the opener on one. Charge one step for every executed command.

Let $b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$.
On each path track three maxima across command boundaries
including entry and exit. For control take the maximum of
$b(\mathrm{pc})+b(\mathrm{ptr})$. For tape take the maximum
of $\sum_{j:q_j\ne\emptyset}(b(j)+|q_j|)$, where $q_j$ is
the queue at address $j$. For pending output take the maximum
of its bit count. These widths depend only on the path and
queue lengths. Control changes on every run and both queue
components start empty. Add $b(n)$ for the input cursor.

At source exit, weight the command count and workspace
separately by $2^{-k}$, where $k$ is the rank of the path's
system. Sum over the terminal paths for the exact means.
This covers flag trees, including deferred flags, and word
lookups of either polarity.

For a constant answer $a$ the mean steps are $L=n+10-2a$.
The control peak is $\max(b(n+6-2a)+2,b(L)+1)$, comparing
the last position on result cell two with exit on cell zero.
The tape peak is $13-a+\mathbf{1}_{n>1}\,(1+8(n-1))$ bits: the first byte
costs nine, the result queue costs four for zero or three
for one, and the scratch queue holds the other bytes.
Add one pending output bit and $b(n)$ for the input cursor.
