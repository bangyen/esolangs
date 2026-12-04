# /// and Thue best-case bounds

The default generators attain the following minima at input count $n$.
Workspace is measured over the entire run, including the initial state.

| Generator | Inputs | Characters | Steps | Written bits |
| --- | --- | ---: | ---: | ---: |
| /// | All | $n+4$ | 3 | $16n+32$ |
| Thue | 1 | 30 | 2 | 18 |
| Thue | 2 or 3 | $n+35$ | $2n$ | $8(n+1)+\operatorname{bl}(2n)$ |
| Thue | At least 4 | $n+35$ | $2n+1$ | $8(n+2)+\operatorname{bl}(2n)$ |

## ///

A constant instantiates to one rule with an $n$-letter pattern, empty
replacement and a single literal digit after the rule. The interpreter
parses the rule, retires it on a miss and prints the digit. The source
peak is $n+4$ bytes and the pattern peak is $n$ bytes. No other field
changes. Every nonconstant starts with a rule, must finish applying it
and must emit the answer. Its initial source alone covers both byte peaks:
a minority-row program contains at least one $n$-letter row and $n$
input slots; a counted program stores $n+1$ two-letter entries beside
the slots. A positional lookup with $m$ essential inputs uses $2n-m$
input and ignore-marker characters plus $2\cdot2^m$ table characters.
The shared layout keeps those $2n-m$ characters and 53 of fixed
`_UNARY` and `_DECODE` rules. A rule `/s/w/` multiplies a symbol's
spelled length by at most $|w|\le2^{|w|}$, so a table and rules of $R$
characters spell at most $2^R$; spelling $2\cdot2^m$ table characters
needs $R\ge m+1$. In each case the fixed rules and separators bring the
total above $2n+4$.

## Thue

At one through three inputs, generate every table, run each row to halt
and sample the text and cursor at entry and after every rewrite. The
identity table attains all three minima at one input. At two and three,
either constant is shortest; the single-one tables 0010 and 00000010
attain the run minima on row zero. Their explicit row rules consume $n$
lines, advance the read marker $n-1$ times and print. The longest text
contains the row and one marker.

From four inputs either constant attains all three minima. Its initial
text contains $n$ round markers and two delimiters, and its source has
33 further characters. Every read replaces a round marker and its right
delimiter by a digit. One rewrite restores the delimiter, then the final
rule prints. The text never grows and reading all lines consumes $2n$
characters.

For nonconstants at these arities, only count and table layouts compete.
Each read produces a digit requiring a further rewrite before the next
read or the distinct final print rule. Count and queued layouts store a
round marker per input beside delimiters, and their rule sets exceed the
constant's fixed overhead. Unqueued layouts store a full table, optionally
packed two entries per symbol. Before lookup their text contains at least
$2^{n-1}$ entries plus delimiters, even when shared blocks first require
expansion. For source size, a shared block of length $s$ costs at least
$s$ characters in its definition and at least $2^{n-1}/s$ in references
or inline blocks. Their sum is at least $2\sqrt{2^{n-1}}\ge n$ for
$n\ge4$, in addition to the fixed lookup rules. An unshared table already
exceeds $n$ characters. This bounds size, execution and workspace across
every default layout.
