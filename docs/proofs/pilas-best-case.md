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
cover all 8, 64 and 2048 table/row pairs respectively. Workspace at
larger arities remains open.
