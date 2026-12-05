# Lorry best-case bounds

Constant zero on the all-zero row attains all three minima. At one
input they are 24 characters, 17 steps and 14 written bits. At every
$n\ge2$ they are 35 characters, 27 steps and 12 written bits.

Every program ends with the same 17-character transfer from depot 2
to depot 1. Testing depot $k$ uses $2k$ refuels, $k$ outward moves,
one withdrawal and $k$ return moves. Its following opening bracket
costs another step, giving $4k+2$ before any loop body. The final
transfer therefore executes at least ten commands, followed by one
dump step.

Constant zero first drains each existing input among depots 1 and 2,
using the test and an empty bracket pair: seven characters for depot
1 and eleven for depot 2. Empty depots skip each closing bracket and
the final transfer body. Constant one adds an increment sequence.
Every nonconstant has at least one table change, whose chain link
alone costs seventeen characters (six for the test and opener, ten
for the update and one closer). At two or more inputs its prefix is
nonempty: even the first-input projection must drain depot 2.
This gives the source floor in both ranges.

Before the final transfer, every layout spends at least six steps
on depot 1 and, when present, ten on depot 2. Ignored depots pay these
costs in their drains. Essential inputs pay them in the unary weighted
tests or Horner input tests, with one exception: depot 1 may already
hold the leading index. In that case the first doubling starts with
the six-command index test; with only depot 1 essential, the first
table-change test supplies those six commands instead.

Every run reaches the source length, visits depot 2, holds at least
four fuel units for that visit and sets the dump flag. These cost
respectively the bit length of the source length, two, three and one
bits. At one input the visit also extends the tape through depot 2,
charging three one-bit cells. From two inputs onward the witness
already has both depots, and its zero tape never changes. Its tank
peaks at four and its pointer at two.
