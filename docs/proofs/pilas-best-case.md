# Pilas best-case bounds

Let $b$ denote bit length, $f=3n+10$, and
$k=\min(n,\max(0,\lfloor(f-b(f)-b(n))/6\rfloor))$.
Let $p=3$ at one input and $p=4n-3$ otherwise. From two inputs the
shortest source has $\min(p+5,3n+13-2k)$ characters and the fastest
run takes $\min(2p-1,4n-2k+15)$ steps. At one input the shared
route's identity `,.` (7 characters, 3 steps) is one character shorter
than the tree's `,.0`, whose root residue is never folded.

The two witnesses are the last input and constant zero. The last-input
tree drops each preceding byte with `,:-`, then reads and prints its
answer. Each surrounding fold contributes a trailing add. The leaf's
final zero cancels the first such add, leaving $p$ main-line commands.
All execute once. The newline and idle line cost five characters, and
one idle step separates successive main steps. Constant zero retains
$k$ bytes and drains the rest with `,{}`. The nonzero ASCII byte skips
the closing brace, so each drain costs three characters and two main
steps. Building and printing 48 costs eight more main steps. Constant
one adds an increment.

For any nonconstant tree, count distinct main-line commands on the
selected path. Each ignored level contributes its three-command drop
and one add. Each split executes at least its nine-command read and
normalization. A terminal projection contributes at least three commands
for its selected input and four for every remaining byte. A constant
leaf contributes four per remaining byte plus its output and residue.
At most one zero/add pair on the path cancels: only the terminal
residue ends in zero, and removing it exposes the print. Thus the
path costs at least $4(n-1)+3-2=p$ for $n\ge2$. At one input there
is no enclosing add. This bounds both the emitted line and the
number of main steps. A counted program executes its nine-command
read and normalization for every byte before the output tests,
which also covers $p$.

A shared program (the route holding the subtable id on line one's
stack) is never shorter or faster than these. Its first byte stays
as read, so every id after the first level is at least 48. Each later
level reads a byte, scales it, subtracts a literal of at least 96 and
adds; a level of $m_k$ subtables with $m_{k+1}$ children then makes
$2m_k-m_{k+1}$ moves, at least $n-1$ in all since the counts telescope
from $m_0=1$ to $m_n=2$. A head after the first has at least six
characters and a move at least six (`:{w+1}` with $w\ne0$), so the
first line has $L\ge12n-10$ characters. Every head, every move's
duplicate and brace, each read and the print run on every row: at
least $8n-6\ge p$ main commands.

Minimum workspace at one, two and three inputs is respectively 12,
21 and 23 written bits. The last-input projection attains each on the
all-zero row (at one input as the shared identity `,.`). For each of these arities, enumerate all $2^{2^n}$ tables,
generate the default source and run every row to halt, sampling the
declared workspace initially and after each step. The minima above
cover all 8, 64 and 2048 table/row pairs respectively.

A shared program from two inputs uses at least $23+b(n)+b(12n-10)$
bits. Just before its second level's literal finishes, the stack holds
the id (at least 48), the scaled byte (at least 48) and the literal's
last two parts, which sum to at least 96: one is at least 87, or both
at least 48, so 8 bits at least. Those 20 bits persist across an idle
step, before or after which the idle stack holds a zero. The pointers
reach $b(L)+1$ at halt, and the turn and cursor add $1+b(n)$. This
exceeds every minimum below through 36 inputs.

At four and five inputs the exact minima are 25 and 27 bits. For the
two constants and all $2n$ signed input projections, generate the
default program and run every row. The last input attains both minima;
the other programs use at least 28 and 29 bits respectively.

Every remaining program either counts or executes a first tree split.
Both normalize an ASCII byte by building 48: immediately before the
last doubling the stack contains the byte and two copies of 24,
costing 16 bits. The input cursor and turn add $b(n)+1$. The main
pointer reaches at least $p$ and the idle pointer costs at least one
bit, giving 25 bits at four inputs. At five inputs one more bit beyond
this argument's 26 is required. A split below the root retains a zero
from the preceding ignored input. A counted program or root split
instead has a main line of at least 32 characters. Counting uses five
nine-command reads. A root split retains at least 25 framing commands
after both zero/add cancellations, and each child contains four reads
and a print. The main pointer therefore costs at least six bits.

For larger arities the minimum is $4\log_2 n+O(1)$ written bits.
The exact large-arity minimum is given below.

A tree has at least $n$ stack entries immediately after the final
read. Each earlier ignored input leaves a zero, and each enclosing
split keeps its flag under the selected child. A projection keeps its
answer byte under subsequent drops. Inside either kind of leaf the
drops accumulate zeros until all reads finish. A root constant instead
retains $k=n/2+O(\log n)$ six-bit bytes. Both routes cost $\Omega(n)$.

Every counted run reaches the final count test, which builds $n$ on
the stack. Spelling each $j$ requires at least $\lceil j/9\rceil$
digits and at most twice that many commands. Summing over $1\le j\le n$
gives a main line of length $\Theta(n^2)$ for every counted program.
At halt the main pointer thus costs $2\log_2 n+O(1)$ bits. The stacks
and input cursor each contribute at least $b(n)$ more.

For the matching upper bound use parity on the all-zero row.
At each depth before the last, parity has complementary nonconstant
halves. The tree emits both children, hence at least $2^{n-1}$
projection leaves with distinct print commands. The counted candidate
has $O(n^2)$ characters: each of its $n+1$ tests spells a count using
$O(n)$ digits and adds. Thus the generator selects counted parity for
all sufficiently large $n$.

Its input sum stays zero on this row. Each test duplicates the sum and
builds its count with a running subtotal and one digit at a time.
Subtraction and the output block also use constant stack depth, and
the idle line holds at most one zero. All values have magnitude at most
$\max(n,49)$, and only the subtotal or the subtraction result has unbounded width.
The stacks therefore cost at most $b(n)+O(1)$ bits. The main pointer
indexes the quadratic source, the idle pointer and turn have bounded
width, and the input cursor stops at $n$.

At $n=11$ generated parity uses 34 written bits on row zero, against
35 for the last-input projection on that row.


At six inputs the exact minimum is 28 bits. Across all 64 rows the
two constants each need 40; the twelve signed projections need at
least 28, attained by returning the last input. For the other runs,
the normalized read's byte and two copies of 24 persist across an
idle step. Before or after every idle step its stack has a zero,
except the initial empty state which also pushes zero. This gives
17 stack bits. A nonroot first split retains at least one earlier
zero and its main pointer costs at least five bits. A root split or
counted line instead has at least 32 characters as at five inputs.
Including the idle pointer, turn and three input-cursor bits gives
28 in either case.

For $7\le n\le127$ put $L=|\operatorname{counted}(0^n1)_{\rm main}|$,
the length of the first line for AND, and define
$$
T=n+14+b(n)+b(4n-3),\qquad
C=19+b(n)+\max(b(L)+1,b(L-14)+2)+[n=67].
$$
The exact minimum is $\min(T,C)$ through 36 inputs. At seven and eight
inputs the last input wins with 29 and 31 bits. At nine it ties AND at
33 bits. Thereafter AND on row zero attains the minimum, except that at
20 inputs NOR on row zero attains 35 bits. From 37 inputs AND takes the
shared route (28n-15 characters against 1,022 counted at 37), so it no
longer attains $C$. The minimum from 37 inputs is open: it is at least
$\min(T,C,23+b(n)+b(12n-10))$, the first two for tree and counted
programs and the last for shared ones.

For a nonconstant tree, immediately before either of its last two
reads, earlier reads have left at least one stack entry each. If the
last read is a drop, duplicating its byte costs twelve bits above
$n-1$ entries. Otherwise it starts a terminal projection, so the
penultimate read was a drop or split. Above $n-2$ entries it then
needs at least twelve bits (a split needs sixteen). In either case
the idle zero gives at least $n+11$ stack bits. The last main
instruction executes and its pointer is at least $4n-4$, of the same
width as $4n-3$. Across the preceding idle step at least one idle
pointer has width two: the idle cycle visits positions 1, 2, 3.
The turn and input cursor give the remaining $1+b(n)$ bits in $T$.
For a constant the retained bytes and two copies of 24 cost $6k+10$
bits. Adding at least $2b(n)+2$ for pointers, turn and cursor covers
$\min(T,C)$ throughout this finite range.

A counted program has at least one increment pair across its output
bodies, so its main length is at least $L$. Its second normalized read
retains the sum, the byte and two copies of 24; with the idle zero
this costs at least 18 bits. At halt the pointers cost at least
$b(L)+1$. At the last test's opening brace the main pointer is at
least $L-14$, and persists across an idle step, giving the other
pointer floor. At 67 inputs a final sum of three or more already adds
one stack bit: before the last one is normalized the prefix sum is
at least two. For final sums zero, one and two the singleton-profile
reduction below gives a lower bound even if the reduced program
were to lose the race. On each of the six reduced runs the pointer
peak is 14 bits, one above the general pointer floor at 67.

To check attainment, emit the last-input tree for $n=7,8,9$ and
the counted AND for $7\le n\le127$, substituting counted NOR at 20.
Run row zero to halt and sum the component peaks. The counted totals
equal $C$ throughout. AND and NOR both win their source races here:
their trees have $n-1$ splits on the path to the exceptional row.
Each split retains at least 23 framing commands after cancellations,
and its constant sibling drops all remaining inputs. The tree lower
bound $23(n-1)+3n(n-1)/2$ exceeds $L$ throughout the range.

For $n\ge128$ the following gave the exact minimum, with at most
$2(n+1)$ explicit runs, before the shared route took AND: it is now
the minimum over counted programs only. For each $0\le s\le n$ use row
$0^{n-s}1^s$. Let $W(n,s,j)$ be the written bits of the counted
program whose sole one output is at count $j$, on this row. Then
$$
\min_{0\le s\le n}\min\bigl(W(n,s,s),W(n,s,n-[s=n])\bigr)
$$
is the workspace minimum. Choosing the indicated singleton-weight table
and row attains each term. Its source, including all count tests, can be
built directly from $n,s,j$.

Every nonconstant symmetric table selects its counted candidate in this
range. Pick adjacent weights with different outputs, and two rows
at these weights differing only in the last bit. Each residual on
their common prefix is symmetric and nonconstant. With at least two
variables it can neither ignore the next input nor project it. Thus
the tree splits all along the prefix. The untaken siblings alone
contain at least $n(n-1)/2$ read characters, unaffected by zero/add
cancellation. The counted line has fewer than
$30(n+1)+n(n+1)/9$ characters: charge ten per input, at most
$2\lceil j/9\rceil$ for spelling each positive count, and at most
sixteen other commands per test. This is shorter for $n\ge128$.

On row zero the counted input sum has width one. Its stacks cost
at most $\max(18,b(n)+7)$ bits: normalization retains at most the
sum, byte, two copies of 24 and idle zero; a test keeps two zeros,
one subtotal, one digit and the idle zero. The print fits the same
bound. The line length is below $n^2$, hence the two pointers,
turn and cursor add at most $3b(n)+3$ bits. This total is less
than $n$ from 128 onward (and remains so at bit-width jumps).
Every tree needs at least $n$ bits at the final read. The root
constant's $6k$ retained bits also exceed $n$ here by the formula
above. Consequently a minimizing run must count.

For a fixed final count $s$, placing its ones last minimizes every
prefix sum. The sequence of commands before the count tests is
independent of input values. Raw bytes 48 and 49 have equal width,
as do the normalized bits. Only the accumulated sum can change a
stack width during these reads, and it is nonnegative. After the
reads the two executions have identical state for the same profile.
Thus the sorted row suffices.

Finally fix the selected output at weight $s$. Only its body runs.
If it prints one, delete the increments in all other bodies. If it
prints zero, retain just one increment pair in the latest other body
(at $n$, or $n-1$ when $s=n$). These changes preserve every executed
stack operation and the idle phase. At corresponding steps the main
pointer can only decrease: every prefix of skipped bodies contains
at most as many retained pairs as before. This includes jumps over
tests and the final pointer at halt. The resulting profile is
nonconstant and wins the race just proved, giving the claimed minimum.
