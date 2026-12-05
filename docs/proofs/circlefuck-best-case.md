# Circlefuck best-case bounds

Either constant on any row attains all three minima. For $n$ inputs the
source has $n+4$ characters, execution takes $n+3$ commands, and peak
workspace is $6n+26+b(n+2)+b(n+3)+b(n)$ bits, where $b$ is bit length.

The constant emits $n$ commas followed by `<.@` and its literal answer.
The reads overwrite cell zero, then the head wraps to the answer,
prints it and halts on `@`. Each comma and either ASCII input digit
cost six tape bits. The four trailing cells cost 25 bits together, so
the written tape peaks at $6n+25$. The instruction cursor reaches
$n+2$, the head reaches $n+3$, the input cursor reaches $n$, and
halting writes one bit.

Both nonconstant layouts start by moving left and clearing the
trailing index cell. They contain at least five setup characters before
the $n$ distinct commas. Every command and table digit occupies one
cell of at least six bits. The first decrement changes the tape, so its
initial size counts. The first move wraps to the last cell, and the
last read lies beyond offset $n+2$, before any cell deletion. Thus both
cursor peaks and the tape meet the constant's floors. Every complete
run also pays for all $n$ reads and the halt flag, and executes at
least the initial move, the print and the halt in addition to the reads.
