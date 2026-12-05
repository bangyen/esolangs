# Sonata best-case bounds

Either constant attains all three minima on every valid row. Let $n$ be
the input count, $q=\lfloor n/512\rfloor$ and $r=n\bmod512$.

| Input count | Characters | Steps | Written bits |
| --- | ---: | ---: | ---: |
| 1 through 55,040 | $2n+5$ (16 at two) | 2 | $8\max(n,2)+2$ |
| 55,041 and above | $n+1725$ | $q+r+4$ | $16n+42$ |

Below the mask threshold a constant is one two-character variable per
input plus five characters. Two inputs require two guarded rules, totaling
16. A minority-row program includes the constant default; the alternative
four explicit rows at two inputs cost 27. Every index program includes
all $n$ variables in setup and additional index and final rules. Every
successful run must rewrite the initial digits and then halt on the
two-character answer. Both strings count toward the peak of the written
text; the stop and render flags add one bit each. A constant goes directly
from the input to the answer.

At the threshold every route first marks the input, then installs the
input and an $n$-digit mask beside a table of length $2^m$, where $m$ is
the number of essential inputs. The source costs $n+161+2^m$, plus 1,563
characters for the block-skip rule when $n-m\ge512$. A constant pays that
surcharge and stores one table character. Omitting the skip requires
$m>n-512$, so the longer table exceeds the entire saving.

Each mask rewrite consumes either 512 input digits or one. Consuming all
$n$ therefore takes at least $q+r$ rewrites, attained by the constant's
unbroken zero mask. Mark, setup, answer selection and halt cost four more.
The setup string carries four delimiters (!, &, @, #), the input, the mask
and at least one table digit. A constant peaks at those $2n+5$ characters;
subsequent rewrites only shrink the text. Adding the two flags gives the
workspace minimum.
