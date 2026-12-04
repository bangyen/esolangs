# Trml best-case bounds

| Input count | Shortest source (characters) | Fewest steps | Least workspace (written bits) | Witness |
| --- | ---: | ---: | ---: | --- |
| 2–5 | $5n+11$ | 2 | $8n+1$ | AND |
| 1 or 6 and above | $2n+121$ | $n+2$ | $16n+17$ | Last input |

The row-rule layout has four characters of declarations, a default
rule of length $3n+3$, a dollar sign and an $n$-digit initial object.
Every eligible table is nonconstant, so at least one minority rule
is required. Its pattern takes at least $n$ characters and its answer
and punctuation take three more. AND needs exactly one such rule,
with a literal at each position. Its source is shorter than either
wrapper layout throughout the row-rule range. Any row rewrites the
whole object to one digit, then a second step prints it and halts.

Outside that range the generator uses a parity state or a tree.
Both store a two-character term per physical input followed by N.
Parity adds just its state character; the tree adds its root wrapper
and at least one answer digit. The parity header is 119 characters,
the tree header 145. Returning the last input is parity on one
essential bit, so its $2n+2$-character object attains both the source
and workspace floors. In either layout only the root matches:
one rewrite consumes each input, one unwraps the answer at N, and
one prints it. Thus neither can beat the two-step row layout.

Workspace counts the changing object at eight bits per character
plus one halt bit. Every rewrite shortens the object, so its initial
length gives the exact peak in all three layouts.
