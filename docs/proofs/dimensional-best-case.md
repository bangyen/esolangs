# Dimensional best-case bounds

With the default layout, either constant attains the minima for every
$n\ge1$: $n+3$ characters, $n+2$ steps and
$6+\operatorname{bl}(n+3)+\operatorname{bl}(2n-1)$ written bits.

Each of the $n$ reads is one `d`. The constant follows them with a
two-character literal and a print, two more commands. Both lookup
constructions retain every read and execute at least 48 increments and
a print to output an ASCII digit. This also bounds their source length:
the final increments are written individually.

Every run writes a six-bit output digit to a tape cell, finishes with the
instruction cursor at the source length, and consumes $2n-1$ characters
for the input digits and their separators. The constant performs every
read and the literal assignment at the origin. Its only written cell has
empty coordinates, its value never exceeds 49 and its pointer never moves.
