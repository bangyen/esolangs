# Bleh worst-case source size

Exhaustive generation at one through four inputs gives maxima of 79, 89,
109 and 149 characters. From five inputs the bound is the packed lookup's
length $P$; a table reaches it at every arity checked, five through 23.

## Packing and pricing

Write $T=2^n$, $k=\min(\max(2,n-3),\lceil\log_2(32n)\rceil)$, $p=n-k$ and
$B=2^p$. The selector `s(a,b)` reads an input and returns one argument.
Bleh evaluates an argument when it is forced, so the other never runs and
selectors nest without names. `q(a,b,c,d)` reads two inputs.

The first $p$ inputs select one of $B$ literals, which store four answers
in the low nibble of each character from `@` to `O`. They cost $T/4+2B$
characters, $6\lfloor(B-1)/3\rfloor$ for the `q` calls and 4 for an `s`
when $p$ is odd. Each decoder stage keeps the text or drops its first half,
one or two inputs at a time, and the last two inputs pick a bit of the
first character. The decoder's text depends only on $n$. The generator
emits the shorter of this lookup and the diagram, so $P$ is a bound. An
ignored input costs `o ` once per place it is read in and halves the rest.

## Attainment

The witness puts every nonconstant word of width $w$ in order, two per
parent, where $w$ is the largest power of two with $w+\log_2w\le n$. Later
parents are distinct cyclic offsets. Every input is essential and every
parent is distinct, so the diagram must write each parent out. Direct
pricing gives a diagram longer than $P$ at five through 23 inputs.

## Execution

From one read to the next a selector takes 12 steps on zero and 13 on one.
A `q` adds two to its pair, a named node two, and `o` two. No level
pays more than 16, and entry and print take at most 8.
Halving a literal of $c$ characters makes $c/2$ single-character skips of
four steps each. Over all stages with $K=2^k$ they take under $2K$, so a run
takes at most $16n+2K$ steps. The all-ones row of a packed program takes
$12n+2K+2\lfloor p/2\rfloor+1$.

## Written workspace

A literal character is eight bits, each charged as an eight-bit character.
The literals weigh $16T$ bits together. The nested selector sits whole in
the first thunk and in control while it is forced, and its arguments sit in
the heap: $16T(1+1+1+\tfrac14+\tfrac1{16}+\dots)<54T$ with the call text.

On a one, a halving keeps each skip's result. From $c$ characters they sum
to under $3c^2/8$, and over all halvings to under $c^2/2$ with $c=K/4$,
which is $2K^2$ bits. The remaining $K^2$ covers the live literal, the
addresses and the skip frames. Each level adds a raw byte and constant
call frames, within $700n$.

A packed program's charge depends only on $n$ and the row, as every
literal character has eight bits. A diagram ships only when shorter than
$P$. Its argument frame and control hold at most $8P$ bits each, and the
arguments below a level with $h$ inputs left at most
$8\min(P,5\cdot2^h)$, so it stays within the same bound.
