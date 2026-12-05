# INTERCAL’s worst-case source length

Let $g=\min(n,4)$, $h=\min(n-g,65535)$, and $e=n-g-h$.
The maximum is the length of the packed program with every literal at its
widest. At one through six inputs it is 62, 79, 97, 117, 172 and 241
characters. At ten it is 1,249.

## Selecting the answer

Mingle $a\mathbin{\$}b$ puts $a$ in the odd bit positions and $b$ in the
even positions. SELECT keeps the bits at the ones of its mask and packs
them right. Each high input $b$ supplies one checkerboard mask. In
`#65534$'#1$b'` bit zero is $b$, bit one is zero, bits two and three
are one and every later odd bit is one. Adjacent OR including the wrap
therefore gives all ones except bit zero, which equals $b$. Selecting
the odd-position constant with this mask keeps it when $b=1$ and shifts
it right once when $b=0$. Selecting the mingle of two words consequently
returns the entire one-child or zero-child word. The resulting word
always fits sixteen bits.

The low inputs build a one-hot mask, starting at one. At level $j$ (from
zero), mingle the current mask with zero to put its bit at $2i+1$.
Adjacent XOR on the mingle of $2^{2^j}-1$ with the input keeps every
relevant mask bit except the lowest on input one. The possible change at
bit 31 is outside the low decoder. The new position is $2i+1-b$.
After $g$ inputs this selects bit $2^g-1-\mathrm{row}$ of the literal,
in truth-table order.

INTERCAL permits scalar and array names 1 through 65,535 and literals
0 through 65,535. When the high selectors exhaust the twospots, stash the
extra prefix bits before binding the remaining inputs. Each packed block
contributes one Boolean to a stash. Retrieve pairs into the opposite
stash and reduce with one saved selector per pass. Each pass reverses
block order, so the next pass exchanges the mux operands. The final
pair prints directly. All setters still occur once in physical order. A projected lookup can
write ignored slots to one spare scalar and split the low-mask assignment
at those slots. It wins only when shorter.

## Counting characters and state

Write $d(k)$ for decimal width. A word expression starts at
$W_0=1+d(2^{2^g}-1)$; $W_j=2W_{j-1}+7+d(j)$. Count the bodies of the
low-mask statement and the $h$ selector assignments as

$$A=8+\sum_{j=0}^{g-1}(15+d(2^{2^j}-1))+\sum_{j=1}^h(36+d(j)).$$

For $e=0$ the bodies cost $A+W_h+21$ and there are $S=h+3$
statements. Otherwise put $b=2^e$. The bodies cost
$A+46e+(W_h+19)b+48(b-1)+8(b-2)+18$ and $S=h+4e+7b-3$.
The terms count the prefix bindings and retrieves, initial block results,
pair reductions, intermediate stashes, output and halt. Add
$4S-1+4\lceil S/5\rceil$ for DO, PLEASE and newlines. This bounds
the default race, including direct constants, whose $n$ short setters fit.
Since $\sum d(j)/2^j$ converges, both the size and the work to emit the
packed source are linear in $2^n$.

Every statement executes once. The low mask reaches $2^g$ bits on a zero
suffix. Each high checkerboard reaches 32 bits on input one. A retrieved
prefix selector reaches two bits on zero; each stashed value is one bit.
These choices are independent. The written scalar maximum and the peak
of the stash keys and lengths therefore give the exact written-state
price, including in wrapped source.

## Attainment through 35 inputs

Through three inputs exhaust the tables. From four through 21, choose
each sixteen-row literal uniformly from 10000 through 65535 with
`Random(1847).randrange(10000, 65536)`. Directly pricing both generators
gives the packed maximum at each arity. The 22-input public witness below
emits 3,671,393 characters and runs both outputs.

Use the 54,633 five-digit words whose byte halves are different and both
nonconstant. A word inlined by the shared diagram costs at least twelve
characters: its top mux has two nonconstant children. A named word read
as a scalar can cost less than the six-character literal, but over all
scalar names the total shortfall is at most
$4(9)+3(90)+2(900)+9000=11106$ characters. Spilled references cost more
than six. Each full mux above a word costs at least the packed syntax:
a named selector is numbered four higher than its packed counterpart,
and an inline selector is longer.

At 22 through 35 inputs, use the first 10,000 words for 40,000 distinct
ordered pairs. In round $k=1,\ldots,4$, pair word $i$ with $i+k$ modulo
10,000. Every word has eight distinct readers. Its prospective name costs
at most six characters, including the dot: fewer than 300 smaller
Boolean functions precede these words, plus the input and selector
variables. Eight reads justify naming even a twelve-character mux under
the generator’s inequality. Fill the other pair positions from the next
40,000 words with the same cyclic shifts, starting at one. They supply
$40000(39999)>2^{30}$ distinct off-diagonal pairs. All 32-row blocks
and all their ancestors are distinct and have different children.
Hence the diagram prints all upper muxes. The first 10,000 definitions
add at least 20 characters each; their reads lose at most $8(11106)$.
The remaining words are inlined or have names at least six characters
long. The surplus covers the packed decoder and bindings (under 2,000
characters throughout these arities).

## Attainment at 36 through 40 inputs

There are $Q=2^{n-5}$ pair positions. Use $r=8$ rounds through 39
inputs and $r=12$ at 40. Make $D=2\lfloor Q/(2r)\rfloor$ distinct
32-row blocks by cyclic shifts over $M=54000$ words. Here $D<M(M-1)$.
Divide the $D$ blocks into equal halves. In round $k$ pair $i$ in the
first with $i+k$ modulo the half size in the second. Fill the remaining
fewer than $2r$ positions from the next round. Every block has at least
$r$ distinct readers; all 64-row blocks and their ancestors are distinct.

Compare each 32-row block to its 20-character packed counterpart.
Across the $D$ distinct definitions the combined operand deficit is at
most $2v(11106)$, $v=\lceil D/M\rceil$. All shorter word names are
scalars even in the diagram’s pre-spill pricing: there are fewer than
65,535 words, lower nodes and input aliases. A prospective block name
costs at most eleven, and its assignment overhead including that name is
at most twenty. With eight readers a block of length at least sixteen
is named; with twelve, fourteen suffices. Thus an unnamed block has
at least one child reference costing at most three or two respectively.
There are at most $U=2v(99)$ or $2v(9)$ such blocks. Each extra inline
copy loses at most eight characters.

For $N$ named blocks the sum of their actual reference lengths is at
least $17N-L$, where
$L=15(65535)+22212(\lceil\sqrt D\rceil+2)$.
Scalars lose at most fifteen each against seventeen. A spilled
`,a SUB #b` costs seven plus both decimal widths. The spill square has
side at most $\lceil\sqrt D\rceil+1$ since the lower names fit the
scalar namespace. In each row or column all positive indices together
lose at most 11106 digits against width five. A named block contributes
$r$ reads plus a definition with its target, eight statement characters,
and its expression. Relative to $r$ packed copies the resulting surplus
is at least

$$(17(r+1)-20r+28)(D-U)-(r+1)L-2v(11106)-8(r-1)U-40r.$$

The final allowance covers the incomplete round. Substitution at the
five arities gives more than $8D,11D,14D,15D,3D$ respectively,
covering the packed setup each time.

## Attainment from 41 inputs

In the first aligned 41-input subtable, take $2^{19}$ distinct 32-row
atoms from the same cyclic word-pair list. Make $D=2^{33}$ distinct
64-row blocks by cyclic shifts of these atoms. Use four rounds of the
half-to-half matchings above. Every block has four distinct readers.
For extra inputs fill the other aligned subtables with the repeating
five-digit word 42330. The first subtable preserves all the required
readers and every literal still has five digits. In each pairing family
the distinct upper blocks distinguish every upper input, and the word
and pair alphabet distinguishes every lower one. Above 41 the first
subtable differs from the filler on every new input axis. Projection
therefore preserves the full witness price.

Suppose the diagram fits its namespace. An inlined atom costs at least
twelve. Fewer than 100,000 atoms can have a pre-spill scalar spelling
under seven characters. At most $2(100000)D/2^{19}$ blocks involve one
of them. Each remaining block costs at least $8+7+7=22$ before naming.
Four readers suffice even for an eleven-character prospective name,
since $3(22)>20+4(11)$. This forces over 5.31 billion names. The
diagram’s scalar-plus-square layout can address only
$65535+65535^2=4,294,901,760$ names. A wider spill would emit an illegal
dimension literal. Thus only the packed layout is admissible for this
witness. Once the result variable itself is out of range the same
conclusion holds directly. The literal and register limits are guest
syntax, independent of host memory.

## Best-case bounds

The shortest default source is the constant layout, of length
$12n+25+4\lceil(n+2)/5\rceil$. The minimum execution is
$S=\max(3,n-1)$ statements. The minimum workspace is 12 bits through
four inputs and $10+\operatorname{bl}(n+2)$ bits thereafter.

Count a constant setter with its DO and newline at twelve characters.
Every diagram setter is at least as long. The output and halt are
mandatory, and a diagram adds a result assignment. In a packed layout
each ignored or high input costs at least a setter. Each low input adds
at least sixteen characters to the mask expression, even when several
share one assignment. Only the low inputs can share a statement, at most
four per program, saving at most three statements and hence four PLEASE
characters. Even one low input pays that difference. The packed output
and halt cost at least their constant counterparts.

All statements execute once. With at least one binding, output and halt,
and at most three bindings saved, every route costs at least $S$.
Through four inputs the packed size witnesses above use one mask,
output and halt. From five through 65539 inputs the packed size witnesses
use four low inputs and one statement per remaining selector, without
stashes. Beyond that range take AND of the last four inputs. The diagram
has no legal result variable. The projected lookup uses one short dummy
setter per ignored input and one mask for the final four. The full lookup
binds the same prefix with longer high selectors or additional stash
statements, and adds block reductions, so the projection wins.

Every route assigns a scalar. Its key costs at least nine bits and
its value at least one. The instruction cursor reaches the statement
count, contributing at least $\operatorname{bl}(S)$ more. Through four
inputs the packed witness on the all-ones row attains twelve bits:
the sole mask is one and the cursor reaches three. Above four inputs
every nonconstant route writes at least two scalar keys. A diagram
binds separate physical inputs; a packed lookup adds a dummy, high
selector or stashed-prefix register beside the low mask. Both keys
remain in the scalar map. This exceeds the possible one-bit cursor
saving over the constant, which overwrites only .1 with one-bit values.
