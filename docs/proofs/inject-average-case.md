# Inject average-case formulas

Let $n$ be the input count, $L$ the original line count and $C$
the sum of original line lengths without separators. Let $R$ be
the set of distinct `readto` destinations and $r=|R|$. For a
delimiter originally on zero-based line $i$, define
$$d(i)=i+\#\{a\in R:\operatorname{open}(a)<i\}.$$
The first read into each initially empty destination inserts one
line after its opening. Later reads of that destination replace
its one digit. The insertions are in the inert tail, beyond all
tested guards and jump targets. Table rewrites replace just one
line, so they do not affect delimiter indices.

Set $M$ to zero for the constant, tree and unbanded lookup
layouts. In a banded lookup set $M$ to the selected chunk's length
minus one. Every chunk has the same length and replaces the one
digit initially in the table. Subsequent halvings only shorten
that line. Thus the stored text peaks at $C+r+M$ characters.
The span map peaks once all destinations are filled, since
delimiter indices increase monotonically. Both components change
on every row.

With $b(x)=\max(1,\mathrm{bitlength}(x))$, exact peak written
workspace is the same for every row and equals
$$8(C+r+M)+b(L+r)+b(2n)+b(n)
 +\sum_a\left(8|a|+b(d(\operatorname{open}(a)))
                      +b(d(\operatorname{close}(a)))\right).$$
The sum covers all span names $a$. The remaining terms cover
the final line cursor, newline-terminated input position and
read counter. The generated exits fall off the last line.

A constant executes $n+7$ steps. An unbanded lookup with $m$
essential inputs executes $4n+5m+10$ steps. Each halving runs
both tests and the three lines of exactly one guarded block.
Outside those guards there are $n$ reads, the send, nine
table and constant lines, and $3n$ filled input-block lines.

For the mean steps of a tree or banded lookup, compute remaining
cost on the original line indices, beginning after the $n$ reads.
The end has zero cost. Ordinary lines charge one and advance one.
An unconditional skip charges one and continues just after the
close of the block opened on the following line. A conditional
skip uses that successor on equality and the following line
otherwise. If its bit was fixed by a prior test, use that value.
For an unfixed bit, average both successors, fixing the tested
value in each. All generated skips are forward and have a block
opening on the following line. The recurrence counts the original
tail lines, so add $n+r$ to include the reads and inserted digits.
