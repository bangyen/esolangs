# Trml average-case formulas

Let $n$ be the physical input count. For a fixed generated template,
the mean steps and mean peak written bits are also the per-row values.

| Selected layout | Mean steps | Mean peak written bits |
| --- | ---: | ---: |
| Row rules | $2$ | $8n+1$ |
| Parity state | $n+2$ | $8(2n+2)+1$ |
| Prefix tree | $n+2$ | $8(2n+1+2\ell)+1$ |

Project the table onto its essential inputs to compute $\ell$, the
number of tree leaves. A constant span contributes one leaf. Otherwise
split the span in half and add the two leaf counts. The full binary
tree encodes one character per internal node and one per leaf, for
$2\ell-1$ characters.

In the row layout, the first rewrite replaces the entire $n$-digit
object by its answer. The default rule covers rows that miss the
minority rules. The next step prints. In either wrapper layout, one
root rewrite consumes each two-character input term, including ignored
ones and those after an early tree leaf. One more rewrite unwraps the
answer at N, and one step prints. The initial parity object contains
a state and N in addition to the input terms. The tree object has
a root wrapper, N and the encoded tree.

All rewrites strictly shorten the object. The first rewrite marks
the text written, so its initial length contributes to the written
peak. Printing writes the one-bit halt flag. Input digits occupy one
character each and runtime input is unused.
