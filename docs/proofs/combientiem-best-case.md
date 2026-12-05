# Combientièm best-case bounds

Either constant attains all three minima for every input count $n$:
$n+17$ source characters, $n+21$ steps including the dump, and
$8n+231$ written bits.

For constant zero the unwrapped source starts with
`N!NbLDNaLDNQ0LDD!`, followed by the $n$ input characters. The
16-character definition takes twelve steps: the opening N consumes
its name and each of three L commands consumes a quoted D. Invoking
the root takes one step. Its ten-character body `NbDNaDNQ0D` takes
seven, clears both input definitions and leaves zero in Q. Each
remaining input takes one step, then one step prints the result.

The initial continuation costs $8(n+17)$ bits and is its longest:
the only expansion prepends ten characters after consuming the
17-character prefix. The dictionary peaks at eleven characters,
ten in the root and one in Q. Empty entries cost zero bits. Q has
pointer value 16 under the interpreter's first-occurrence indexing,
the largest pointer visited, costing five bits. Mode and printed
flag cost one bit each. Substituting either input character leaves
these peaks unchanged.

Every nonconstant layout defines two leaves and at least one internal
node. Without macros these definitions occupy at least $2(16)+13=45$
characters before the root invocation. With macros the corresponding
floor is $10+2(14)+11=49$. Thus even the initial continuation alone
costs more than the constant's entire workspace. While installing the
definitions each step consumes at most two source characters; at
least 23 steps precede the root invocation. Every input character is
subsequently interpreted, which also puts the execution count above
the constant's minimum.
