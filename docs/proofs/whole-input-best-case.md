# Best-case bounds with the input loaded at entry

For every input count $n\ge1$, constant zero attains the following minima.
The input row is all zeros for Blindfolded Arithmetic and arbitrary for
Chicken and Fargo.

| Generator | Characters | Commands | Written bits |
| --- | ---: | ---: | ---: |
| Blindfolded Arithmetic | 11 | 2 | 8 |
| Chicken | 1 | 1 | $8n+5$ |
| Fargo | 1 | 3 | 11 |

## Blindfolded Arithmetic

The all-zero row loads 1 into register i. The constant program
`i=i-i;i=i/a` clears i and halts by division by zero. Every lookup
begins by setting a to 1 and c to 2. Both assignments execute for every
positive input and further instructions follow. Each assignment takes
five characters, plus a separator between assignments. Every generated
run changes the configuration (six registers and an instruction index),
so each of its seven integer fields costs at least one bit. Halting sets
another bit. The constant on input 1 keeps all seven fields within one
bit, and input was consumed before the first snapshot.

## Chicken

A single newline emits one exit opcode. It prints and pops the zero pad
in one command. Every program emits at least one opcode and executes at
least one command. The written cell array initially contains the self
reference (zero bits), the $n$ input bytes, at least one opcode and the
pad. Its initial size therefore costs at least $8n+2$ bits; exiting pops
a cell, so the array counts even for constant zero. The instruction pointer
starts at 2 and advances, costing at least two bits, and the stop flag
costs one. The single exit reaches pointer 3 and never grows the array.

## Fargo

Every emitted program ends in the top-level print call `$`. Entering its
frame, processing its token and returning take three steps. The frame
holds the one-byte token and two one-bit integers (position and result).
Its empty function name, pending arguments and bindings add no bits.
Entering a top-level call also advances the instruction index, costing at
least one bit. Constant zero consists solely of this call; the output
number starts at zero, and printing leaves it there.
