# 1 + i best-case bounds

Minimum source length and executed commands both equal
$\min(2n,n+3)$. Returning the last input emits `B$` for each preceding
input followed by `Bp`. Constant one emits $n$ reads followed by
`:>p`. Both run straight through.

Every path executes $n$ distinct reads and a print. A branch also
executes two function literals and a dispatch. Among straight paths
the constants have at least two extra commands before the print. A
projection discards each ignored bit; a two-input tail discards its
ignored bits and executes at least one operation on its kept bits.
Thus these paths cost at least $2n$ commands when they keep one or
two inputs. A parity calculation or counted lookup with multiple
kept bits drops ignored bits and adds the kept bits, costing at least
$n-1$ commands beyond the reads and print. Every executed command
occupies a distinct source position: a branch calls one nested child
and ends there. The execution floor therefore bounds length as well.

Minimum workspace is $6+2b(2n-1)$ written bits, where $b$ is bit
length. Every run consumes $n$ digits and the $n-1$ intervening
separators. The last-input projection has one frame with root offset
$-1$ (two bits) and command cursor peaking at $2n-1$ before print.
Its stack peaks at one exact complex input: the real and imaginary
parts each use a one-bit numerator and denominator.

On any straight path the root cursor reaches at least $n$ before
print. Two simultaneous numbers cost at least eight bits, covering
the projection's four stack bits and the possible one-bit cursor
saving. With room for just one number, each of the first $n-1$ reads
must be followed by a removal before the next read, so the cursor
itself reaches $2n-1$.

On a path with $d\ge1$ dispatches, the two function values at each
dispatch survive the call. Child code supplies its own operands;
the dispatch pops only its decider. The values component thus costs
at least $34d$ bits: each function stores the two-character tag
`fn` and a source offset. Among the $d+1$ successive frames one
executes at least $m=\lceil n/(d+1)\rceil$ reads. A read always has
a following command in its frame, so its command cursor reaches $m$.
Since $2n-1<2(d+1)2^{b(m)}$, the projection's cursor costs at most
$b(m)+\lceil\log_2(2(d+1))\rceil$ bits. The retained functions alone
cover that difference plus the projection's six other frame and
stack bits. The input cursor is common to all paths.
