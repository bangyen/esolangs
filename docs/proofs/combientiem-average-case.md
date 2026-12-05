# Combientièm average-case formulas

Let $n$ be the input count, $A$ the number of named internal
nodes, $B$ the number of named answer leaves, and $c$ indicate
the use of the two macros ($A+B>5$). Let $w$ count line breaks
inserted between source units. Start with probability one at the
root and send half of each internal node's incoming probability
to each child, adding both contributions if they coincide.
Stop propagating at leaves. Let $V$ be the sum of the
probabilities at internal nodes, the mean number visited.

Installing the macros costs eight commands when present.
Each internal definition costs $10-2c$ to install and each leaf
costs $12-2c$. The opening N consumes the name and each L consumes
a quoted character within its own step. An internal body costs
$6+2c$ to run, and a leaf body costs $7+2c$. Replacing the
literal N and its target with a macro adds one dispatch step
each time. Each internal visit also enables one source input
to invoke the next node name, at one extra step beyond the
input character itself. Every input and inserted newline costs
one step. Root invocation and the dump cost two more. The
exact mean steps are
$$8c+(10-2c)A+(12-2c)B+n+w+9+2c+(7+2c)V.$$

For workspace, let $L$ be the filled source length in characters.
Let $P$ be the largest dictionary slot among all installed names,
the two input names and Q. Compute slots by numbering distinct
characters in first-occurrence order in the initial pointer
character, R and the source, starting at zero and doubling each
number. Both input names already occur in the definitions, so
their later substitutions do not affect the slot numbering.

The continuation peaks at its initial $L$ characters. The
definitions are installed without expansion. Once they are
consumed, dispatch can prepend at most one node body and a
two-character macro, or an input binding before dispatching
that body. The consumed definition prefix is longer than any
of these additions. The installed dictionary holds
$$H=4c+(8-2c)A+(10-2c)B$$
characters. An internal node adds two one-character input
bindings at peak. The terminal leaf clears both before writing
the one-character answer. A constant therefore adds one
character at peak, and every nonconstant adds two.

With $b(z)=\max(1,\mathrm{bitlength}(z))$, the exact written
workspace is $8(L+H+1+[A>0])+b(P)+2$ bits on every row.
Empty dictionary entries have zero width, and mode and printed
flag contribute one bit each. The slots use no runtime input
cursor. Either unwrapped constant gives $n+21$ steps and
$8n+231$ bits.
