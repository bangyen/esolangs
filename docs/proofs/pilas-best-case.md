# Pilas best-case bounds

Let $b$ denote bit length, $f=3n+10$, and
$k=\min(n,\max(0,\lfloor(f-b(f)-b(n))/6\rfloor))$.
Let $p=3$ at one input and $p=4n-3$ otherwise. The shortest
source has $\min(p+5,3n+13-2k)$ characters. The fastest run takes
$\min(2p-1,4n-2k+15)$ steps.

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

Minimum workspace at one, two and three inputs is respectively 13,
21 and 23 written bits. The last-input projection attains each on the
all-zero row. For each of these arities, enumerate all $2^{2^n}$ tables,
generate the default source and run every row to halt, sampling the
declared workspace initially and after each step. The minima above
cover all 8, 64 and 2048 table/row pairs respectively.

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
Only the counted construction can attain it for all sufficiently
large $n$. Its exact value remains open.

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
