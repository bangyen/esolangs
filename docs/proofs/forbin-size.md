# Forbin's worst-case bounds

The default source maxima are 88, 131, 190, 256 and 353 characters through
five inputs. From six inputs the maximum is the mask lookup price $P$.
At ten inputs it is 1,332 characters. Sizes count emitted text, including
separators. [Price](../../src/esolangs/languages/forbin/tests/formulas.py)

## Pricing the lookup

Let $n$ be the physical input count, $T=2^n$,
$k=\max(2,\min(6,\lfloor\log_2 n\rfloor-1))$, and $v=2^k$.
Each $v$-row word denotes a function of the last $k$ retained inputs.
The four two-row functions are the two literal bits, the last input and
its complement. At each higher level a word with equal halves reuses its
child. Otherwise two column assignments initialize its name from the left
half and overwrite it from the right half when the selector is one.

The remaining $n-k$ bits split into $h=\lfloor(n-k)/2\rfloor$ prefix
bits and $s=n-k-h$ register bits. A prefix branch chooses one of $2^h$
calls. Its $2^s$ arguments are suffix values, and each register bit halves
the active argument window. All physical bytes are read before dispatch.

At a dictionary level with $M$ possible children there are $A=M(M-1)$
unequal pairs. Each child occurs $M-1$ times in each column. Thus two
target lists, two source lists, their separators and one guard price the
complete level exactly. Identifiers use successive base-52 spellings,
skipping reserved words. Let $w$ be the full dictionary's last name width.
Charge every leaf argument $w$ letters and deduct $w-|x|$ once for each
unequal top-level name $x$. The other terms in $P$ count the reads,
dictionary, register, prefix guards and calls directly.

A missing mask deletes its two assignment targets and sources. The saved letters cover
the lost first-use deduction. For $k=2,3,4$ the deduction is at most two
letters. At $k=5,6$ the preceding complete dictionary puts the shortest
top-level name at widths three and six respectively. Deleting masks and
compacting the remaining names can only shorten the program. Equal-half
arguments need no definition and fit $w$. Hence the full price bounds
every table. It is attained when every unequal mask occurs and every extra
argument has width $w$.

Projection shortens the lists of live bits and names. The number of
register cells, prefix guards, and arguments is nondecreasing in the
retained count because each additional bit alternately adds a prefix level or
doubles the register. Existing names never shorten on extension. Missing
definitions pay their deductions as above, even if there are too few
slots for the full dictionary. A discarded input still contributes eight
scratch-or-input targets to the read assignment. With fewer than $k$
retained bits the single literal block has at most 32 entries and costs
less than $16n+500$. For $6\le n<16$ it has at most two entries and costs
less than $16n+100$. Both fit $P$ in their ranges. Constants also fit.

## Attaining the default race

Through three inputs the census suffices. At four inputs consider the
eight-entry literal width. Its two leaves differ at full support. Replacing
one by a printer increases the text by at most ten characters, giving
256. At five inputs two sixteen-entry leaves give 353. Replacing one by a
printer saves enough to cover its definition. Dropping a bit costs only
16 read characters over the smaller maximum. The one-hot table and the
four bytes 0, 255, 1, 2 attain the four- and five-input bounds.
At six through fifteen, list the unequal four-row masks in order, then
successive sixteen-bit integers starting at one, truncating to $T$ rows.
Direct emission reaches $P$ on every one.

At larger arities reserve the first of $p=2^{\min(8,n-k-v)}$ equal regions
for all unequal $v$-row masks in numerical order. Fill its remainder with
the last such mask. Its width is $w$. A single occurrence of mask 1 makes
all prefix positions essential, and its single set row makes all suffix
positions essential.

For the remaining regions choose a word length $L=2^d$, $d\ge k+1$.
Write $m=n-d-1$, $M=2^m$, $c=\min(m-1,(v-2)L/(2v))$, and $K=2^c$.
Take the smallest $d$ with $m>\log_2 p$ and $2c\ge m$. Encode a halfword
index using the $v-2$ free bits per chunk, fixing its high bit to one and
its middle bit to zero. Every chunk is an unequal mask in the widest name
band because its numerical rank is at least $2^{v-1}$ before omitting equal pairs.
The four alphabet widths $v=8,16,32,64$ give $w=2,3,6,12$ respectively.

Word $i$ pairs halfwords $a=i\bmod K$ and $(a+\lfloor i/K\rfloor)\bmod K$.
All $M$ ordered pairs differ. Region $j>0$ lists its $M/p$ consecutive
words, then the same words cyclically shifted by one. Thus each listed
word occurs twice and all aligned pairs of words are distinct, including
across regions. The mask program attains every character charged in $P$.

Put $M'=(1-1/p)M$ and let $A(x)$ be the sum of the first $x$ available
name lengths. Consider any of the five competing literal widths. If a
literal block has at least $L$ rows, its distinct bodies alone cost at
least $2LM'$ characters. Otherwise every listed word has a definition,
two calls and a guard with two child calls. The halfwords are shared.
Before reserving the first region each has $2M/K$ occurrences in distinct
word bodies. The reserved contiguous range removes at most one occurrence
on each side when shorter than $K$, or its proportional share otherwise.
Each remaining region also has $2M/p-1$ distinct prefix guards above its
words. A guard costs at least 14 characters, a call 11 plus its name, and
a definition wrapper 4 plus its name. Hence the literal competitor costs
at least

$$90M'-14(p-1)+3A(M')+(2M/K)A(\lfloor(1-1/p)K\rfloor).$$

The last term charges at most $2M/K$ occurrences per halfword name,
filling the cheapest names first. Additional sharing with the reserved
region still emits each distinct body. Integer comparison covers
$16\le n\le128$. [Cutoff checks](../../src/esolangs/languages/forbin/tests/test_mask_lookup.py)

From $n=128$, $v=64$ and $p=256$. Minimality of $d$ gives
$m\ge 62L/128$, and $c\ge 62L/128-1$ (at $d=7$ this follows from
$n\ge128$). Integrating $\log_{52}i-1$ below the individual name widths
gives $A(x)/x\ge (\log_2 x-2)/\log_2 52-1$. Both charged populations
retain at least half their counts. Substituting and using $\log_2 52<5.75$
leaves more than $T(255/256)5\cdot62/(2\cdot128\cdot5.75)>0.209T$.
The fixed charges cover the constant losses. Literal blocks of at least
$L$ also exceed this. The packed arguments cost at most $13T/64$. The
rest costs at most $200(n+1)^2(2^{64}+2^{\lceil n/2\rceil})$. The six
dictionary levels have fewer than $2\cdot2^{64}$ entries, and the
register lists and upper branches each have $O(2^{\lceil n/2\rceil})$
entries of length at most $n+16$. Geometric sums of register windows and
prefix levels contribute less than twice their largest lists. This
overhead is below $T/1024$ at 128 and 129, and its ratio decreases every two inputs.
Thus the tagged family also wins every larger race.

## Commands and workspace

The literal route takes at most $2\max(n-3,0)+2$ steps. A full mask route
uses one read, one complement and one return. Each of its $k-1$ levels
costs at most five steps for the assignment and the taken one-row loop.
The prefix costs at most $2h$ more because after the first taken guard,
nested guards run inside one statement each. Zero prefix and all-one
suffix attain $3+5(k-1)+2h$ on the source witness. The larger route maximum
is exact. When the literal maximum is needed from nine inputs, use a one
only at row zero. Widening a register
of $B\ge8$ cells adds $B$ parameters, a $2B$-cell window and $2B$ literal
characters, while removing one guard and printer call. Their names are
no longer than the newly allocated cell names plus one letter. Through
19 inputs direct pricing admits the chain. At larger arities it costs less than
$60(n+1)^2<2^{n-5}$, below even the mask argument delimiters.

For a constant, the original peak is $21+2\,\mathrm{bl}(n)$ bits. Otherwise
each live bit local costs eight bits per letter plus one. The full mask
dictionary maximizes their count and widths. All allocated names through
the last high input are live except the register function. The scopes
contribute four further bits and the byte and bit cursors contribute
$2\,\mathrm{bl}(n)+3$. A taken loop frame costs 15 plus the bit widths
of its statement and body positions (zero has width one). The last
dictionary guard is at $2k-1$ with body position one. A prefix whose first
one is at $i$ can reach statement $2k+i$ and body position $h-i-1$ by
setting the remaining prefix to zero. These rows on the full mask witness
attain the largest frame along with all locals. The literal route has at
least 13 fewer one-bit locals and shorter names. Its frame advantage is
under ten bits. For $n\ge16$ take $i=\lfloor h/2\rfloor$ so both cursor
widths are within four of $\mathrm{bl}(n)$. The smaller cases follow by
direct pricing. The original scope and loop prices apply through five.

## Best-case bounds

Either constant attains all three minima on every row. Source takes
56 characters at one input and $2n+64$ thereafter. Execution takes
two statements and workspace takes $21+2\operatorname{bitlength}(n)$
written bits.

The unary constant assigns eight input bits directly. At larger arities
a local function reads one byte per call; its assignment in main has
$n$ one-letter targets and $n-1$ commas. The remaining text costs 65
characters. Both constant digits have the same eight-bit output spelling.
Every nonconstant image has a main assignment with $8n$ targets, hence
at least $16n+7$ characters including its right-hand side. Its register
definition also spells an eight-argument output. Together these exceed
the constant price from three inputs. Exhausting the four unary and
sixteen binary tables gives the stated size minima at the two smaller
arities.

Main executes the read assignment and the output return. Calls within
expressions finish within the enclosing statement. Every nonconstant
layout likewise executes the read assignment before its output statement
or dispatch.

On the constant run the main frame peaks at five bits (function site 4,
scope reference 1 and statement position 0 or 1). The live environments
peak at thirteen: four for main's function and parent, eight for the name
`a` and one for its value. Returning removes the frame and main scope.
At statement boundaries the byte buffer is empty. The input cursor and
bit-read counter reach $n$ and $8n$, giving the formula. Every nonconstant
main has the same initial frame and stores at least a scratch bit and a
retained input bit in distinct locals after the read. It pays at least
the same frame, environment and input-counter costs.
