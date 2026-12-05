# CreativeScript v2 best-case bounds

Either constant attains all three minima at every input count $n\ge1$:
$6n+6$ characters, $n+1$ commands and
$1+\operatorname{bl}(n+1)+\operatorname{bl}(2n-1)$ written bits.

The constant emits one five-character `in! z` per input and a six-character
literal output, separated by $n$ newlines. Every lookup retains those
reads with names at least as long, emits a six-character output and adds
arithmetic commands. Each command executes once.

The instruction cursor reaches at least $n+1$, and reading the $n$
single-digit integers and their separators advances the input cursor to
$2n-1$. At least one initially unset variable receives an integer, costing
at least one bit. The constant overwrites just one slot with 0 or 1, each
one bit, and halts with its instruction cursor at $n+1$.
