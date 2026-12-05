# Backstroke best-case bounds

Constant zero on the all-zero row attains all three minima at every
$n\ge1$: $22n+7$ characters, two steps and two written bits.

All three layouts, the shared-subtable diagram included, emit one input
permutation and at least two routers per physical input. The input costs nine characters, and even the identity router
`[(0)]` costs five. Counting the three separators before the next
group or table entry gives at least 22 characters per input. Every
layout ends with at least one entry, of length seven for zero or nine
for one. The projected constant-zero layout uses two identity routers
per input and a single zero entry.

On the all-zero row every input permutation is also an identity. With
no nonidentity instruction ahead, the interpreter halts at the first
instruction. The next step prints the tape, whose final entry gives
the answer. Only the halt and print flags change. Every complete run
sets both flags in separate steps, proving both lower bounds.
