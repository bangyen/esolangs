# brainfuck source size

The worst program has 37, 83, 144 and 154 characters at one through four
inputs, by exhaustion. For $n\ge5$ the bound $F(n)$ is the smallest of the
bounds below: 519 characters at eight inputs, 1,462 at ten and 69,139 at
sixteen.
[Integer formula](../../src/esolangs/languages/brainfuck/proof_formulas.py)

## Walk over the table

Let $T=2^n$, $g=2^h\le32$ and $s=g+1$. The table is laid
out last row first, two rows a cell, with an empty cell after every $g$. A
cell holds a pair of rows as a level $q$ modulo four: the answer for last
input $b$ is whether $q-b$ is 1 or 2. The four pairs take four neighbouring
values round zero, in any of four rotations. With the values $-1..2$ a pair
costs four units over the rotations, so one rotation costs the $T/2$ pairs at
most one unit each, and the layout has at most

$$
T+\frac{T}{2g}-1
$$

characters. The first $n-1-h$ inputs, at most eight, are summed as raw bytes into the last
empty cell, doubling between them. The excess $48(2^{n-1-h}-1)$ comes off
modulo 256, before the doubling or after. The sum then moves itself $s$ cells
left and drops by one until it is spent, $2^ms$ cells at a time when $m$ more inputs
follow before the halving ones; each of those moves $2^{m-1}s, \dots, s$ cells
on a one. Each of the next $h$ inputs moves the
far half of the group over the near half on a one, at
$9j+4j^2+3$ characters and a read for $j$ pairs. The last input comes off the
cell left, and a nest counts down what remains, flipping the answer at every
second unit.

Groups of empty cells at the far end of the layout are left out, and taking
the digits off instead of adding them lays the groups out in reverse. A third
form leaves out both ends: the index is lowered by the groups missing at the
near one, and one below zero wraps round to cells past the far one. These race
the plain form, which the bound counts.

Ignored inputs between the essential ones split the summing loop, and filling
the gaps with ignored inputs races that. Filled, the program is the lookup of
at most $n$ inputs with a comma for each ignored input before or after.
[Emitter](../../src/esolangs/languages/brainfuck/lookup.py)

## Two counters

From eight essential inputs a second lookup races, the shorter where chunks
of the table resemble their neighbours. Its first $c=\min(8,\lceil n/2\rceil)$
inputs count $2^c$ chunks of $D=2^{n-1-c}$ cells. A cell holds two rows as a level $h\le7$: the answer for
last input $b$ is whether $h-b$ is 1 or 2 modulo four.

The $c$ chunk inputs form an index $x$, split between two counters either
side of the cells, the right one holding $\lceil x/2\rceil$. Each
chunk but the first is a loop body nested in the one before, entered by
taking one off the counter under the head. It changes the cells from the
last chunk's levels to its own and ends on the other counter, so $x$
bodies run. Both counters are then empty.

A level has two values for each pair, and a shortest path over them moves
at most $2k+1$ in writing $k$ chunks, for every $k$: the excess is relaxed
to a fixed point over the finitely many reachable cost vectors.
[Path check](../../src/esolangs/languages/brainfuck/tests/test_boolean_brainfuck.py)
The chunks are thus at most
$$(2^c-1)(D+5)+D(2^{c+1}+1)+3D+10$$
characters. Adding the reader and decoder gives the bound in the
integer formula. A table whose pairs all swing by two comes within 4% of
it at eight through ten inputs.
[Emitter](../../src/esolangs/generation/two_counters.py)

## Execution and workspace

In the walk a sum is at most 255, so doubling and adding take at most eleven
commands a unit and input, and moving it takes $(2s+3)v+s+3$ with $v$
units left: 1.3 million commands at most with $s=17$, more with later inputs. A halving clears or
moves cells of at most 255 units. All else runs at most once, but for the
six or eight passes of a read, print or fix. The head reaches at most $255s$
cells left of the index, or the end of the layout, whose cells take eight
bits.

In the two-counter lookup everything runs at most once but four loops: reads and prints, 60 commands past their
characters; adding up raw inputs, six commands a unit for at most 255 units
each; copying the sum to both counters, $2D+8$ a unit for at most $2^{c-1}-1$
units; and moving the level out, $2D+7$ for at most seven units. Its tape
gives a cell three bits, bytes read or printed eight with their loop's count
and others one.

Counting ones, toggling a bit and the trees take fewer commands and cells from
three inputs. One and two inputs are exhaustive.

## oBrainfuck

The $k$-th `[` pairs with the $k$-th `]`. In `[A[B]C]` a nonzero cell runs
`A` and `B` in turn, a zero after `B` runs `C`, and a nonzero after `C` goes
back to `B`. So `[<s+>s[-]<s]` walks the count plus one strides of $s$, and
the table is laid out as above with $g=1$, its index summed by flat loops, at
most seven inputs, each later one moving to another gap. That costs at most

$$
3T/2+O(n)
$$

characters; the bound counts the chain, fix, walk, moves and decoder exactly,
and a walk carries up to 256 units. The worst programs have 37, 82, 135 and
152 characters at one through four inputs. From eight inputs the two-counter
lookup above races it; its nests close together on an empty cell, where
ordinal and nested pairing agree.
[Emitter](../../src/esolangs/languages/obrainfuck/generator.py)
