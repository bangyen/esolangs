# Unlambda average-case formulas

Choose a valid ASCII row uniformly. A constant takes $14n+2$
steps and $32n+17+b(n)$ written bits, with $b$ the bit length.
The reader and constant printer have the same costs on both
input characters. See the [constant proof](unlambda-best-case.md).

For a nonconstant, use the continuation graph of the
[execution bound](../../src/esolangs/languages/unlambda/proof_formulas.py).
Start at evaluation of the parsed term with an empty continuation
and no current character. Each successful read stores a fresh
unresolved character. Advance deterministically until a query
or echo needs its value. At that point take the two continuations
for characters 0 and 1 at equal weights. Remember the chosen
character until it is overwritten. No branch is needed when an
unresolved character is overwritten or the run ends without
observing it. Every branch therefore has its exact probability
under uniform rows.

For a graph state let $E$ be the expected remaining transitions.
Let $T$ and $K$ be the distributions of the maximum task and
continuation payload bits from that state through halt.
At halt use $E=0$ and point masses at the current widths.
At other states take one plus the weighted successor mean for
$E$. For each payload, take each successor distribution and
replace every peak below the current width by that width.
Mix the updated distributions with the same successor weights.
A transition that observes an unresolved character counts only
once, regardless of which value it observes.

Price each payload recursively by its stored atom bytes.
Applications, evaluation and return constructors forward
the sum of their fields. A promise retains its term, a partial
application retains its name and arguments, and a continuation
retains its pending frames. Repeated occurrences pay their full
payload even when an implementation shares storage. The
unresolved character has the same width as either ASCII value.
It does not enter a task until an echo resolves it.

From the initial state the exact mean steps are $E$ and the
mean written workspace is $\mathbb E[T]+\mathbb E[K]+9+b(n)$.
The task and continuation both change. The current character,
halt flag and fully consumed input cursor contribute the
remaining terms. The component maxima are measured independently.
