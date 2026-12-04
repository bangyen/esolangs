# Minsky Swap's default compact programs

Write T=2^n and let m count essential inputs. A nonsymmetric lookup
holds the final essential bit in scratch and stores the other m−1
bits as a unary index. Its command line has 2^m+6m+12 commands at
full support of the projection. Each ignored input adds four commands
before the held bit or sixteen after it. Convexity in m bounds the
length by max(T+6n+12,16n+4).

**Source.** Pair targets 00, 11, 01, 10 cost one, one, one and two
decimal digits respectively. With m≥2 at least one pair differs from
10, or only the low bit would matter. Replacing the last 10 by 11
retains every essential input and gives a nonsymmetric table (rows
1 and 2 differ despite equal weight). All other jump targets depend
only on the positions of the essential inputs. With m=1 the negated
input uses the two-digit target on its sole pair.

At full support the end target is T+6n+13. Seven jumps use it. Each
of the n−1 stages before the held bit uses its skip target twice.
Counting the command line, separators and remaining target digits gives
5T/2+8n+23 plus the widths of those seven end targets and the 2(n−1)
stage targets.

For n=2..9, enumerate the nonempty subsets of essential positions.
For each, price the extremal pairs above and the symmetric cascade
with one jump per population count (both leaf targets have one digit).
The largest pair prices with m<n are 91,131,171,211,258,312,498,836.
The full-support prices are 67,89,121,173,272,450,788,1444; symmetric
prices are at most 49,65,81,97,113,129,145,161. The first-input negation
wins through five inputs, including the unary maximum of 51.

For n≥10 and m<n, the command line costs at most T/2+16n+12.
There are at most T/4 pair targets, each at most three characters
including a separator. At most 8n+10 other targets cost at most n+1
characters each: every address is bounded by max(T+6n+13,16n+5),
below 10^n. The resulting price is less than 5T/2 at n=10, and its
polynomial overhead grows by less than a factor of two per input.
The symmetric route fits the same bound: at most 8n+7 commands and
3n+4 targets. Constants have one target and at most 3n+3 commands.
Thus the full-support pair price is exact from n=6 onward.

**Written workspace.** The register pair and pointer together need at
most n+2 bits from n=3. Full support uses two scratch bits and at most
n−1 index bits. A trailing ignored bit can increase scratch to three
bits but leaves m≤n−1; a zero index still uses one bit. The symmetric
route uses at most 3+bl(n) and constants use less. Add one bit for the
dump latch and the bit length of the command count for the cursor.

At n=4, a pair program with m≥2 has at most 60 commands
(maximize 2^m+6m+12+16(4−m) for m=2..4). A symmetric program has
at most 39. With m=1 the cursor can take seven bits, but the index
is always zero, so registers and pointer together need at most five.
Both cases therefore fit in 13 bits. At n=1,2 the corresponding
register and pointer ceiling is n+3; the first-input negation on all
ones attains 10 and 12 bits. At n=3 it reaches 12 bits.

From n=5 the largest cursor width is bl(T+6n+12): at five inputs
the ignored-tail endpoint has the same bit length, and thereafter
the full-support length dominates. On the all-ones input the
full-support pair witness holds index T/2−1 and scratch 2 at the
same time. It writes the pointer, reaches the full command cursor,
and sets the dump latch. The same witness attains 13 bits at n=4.

**Diagram.** The generator also builds the quasi-reduced diagram and ships
it when shorter, which it is on every extremal table above, so these
maxima are now bounds, not attained. Past line 1 a diagram only jumps
forward, except for one leaf of at most four commands, so no command runs
twice outside it: K = commands + 5 bounds its run. The line stays within
commands + 1, the first register within 1, and each `+` and run runs at
most once, so the second register stays within the command count:
W = 2·bl(commands + 1) + 4 bounds its workspace.

## Best-case bounds

Constant zero attains all three minima on every row. The compact source
costs $2n+2+\operatorname{digits}(2n+2)$ characters. Execution takes
one command followed by the post-halt dump. Workspace through the dump
is $\operatorname{bitlength}(2n)+1$ bits.

The command line is a zero-register jump followed by the $n$
two-character setters, with no swaps between them because the jump
skips them all. Its only operand, on the next line, is the one-based
address $2n+2$. The jump leaves the cursor at $2n+1$. Only the cursor
and dump flag change. Constant one adds three prefix commands and
shifts its end target forward.

Every program emits two setter characters per physical input. Every
cascade stage also has at least one control command, except the held
input in the pair cascade, whose final swap covers it, so a cascade's
command count $L$ is at least $3n$. A diagram opens with six leaf
commands before its first setter, so its $L$ is at least $2n+6$. Every
nonconstant includes a leaf jump to $L+1$, so the target line and
newline cost at least $1+\operatorname{digits}(2n+2)$ characters and
the commands exceed the constant's $2n+1$. Every run executes an entry
command, reaches a cursor at least $2n+1$, and sets the dump flag.
