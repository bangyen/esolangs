# BrainIf worst-case bounds

Through seven inputs the residual DAG has the maxima in the
[ledger](index.md#generator-ledger). From eight inputs the shorter of the
DAG and a suffix-word program has exactly $F$ characters in the worst case.

## Pricing the word program

Take the largest $s$ with $2^s+2s\le n$ and let
$k=\min(5,\min(3,s)+\lfloor(n-2^s-2s+1)/3\rfloor)$, so $q\le32$ ranks stay below 48.
Put $q=2^k$, $w=2^s$, $h=n-k-s$, $G=2^h$, $M=qG=T/w$, $c=2^w$.
The first $k$ inputs set cell 1 to a selector $i<q$. A tree on the
next $h$ inputs selects one of $G$ groups. Its $q$ guarded gotos dispatch
the selector to the corresponding $w$-bit word. The first matching input
guard overwrites the selector with 48 or 49. Each remaining suffix bit
selects the left or right half until the output routine prints one byte.

The output routines start at lines 2 and 53. The two-bit words start at
56. Below the top, each present word has four lines. At the top each
has $q+2$. Deleting words only moves the remaining libraries, selector,
prefix and landing earlier. In a complete library with $a$ distinct
halves, each half has $2a$ incoming gotos; deleting words cannot
increase the number or address of these references. At the top,
the most frequently referenced word occupies the lowest address.
Among $M$ references, this ordering maximizes total address digits at
uniform frequency over all $c$ words: transferring a reference from a
more frequent earlier word to a less frequent later one cannot decrease
the price. Equivalently every prefix of the sorted frequency list,
padded with zeros, has at least its uniform share. Here $c$ divides $M$.

The rest has fixed instructions and monotone target addresses. After
$p$ completed leaves, the right child beginning with leaf $p>0$ has
$u=p+d-\operatorname{popcount}(p)-v_2(p)$ preceding forks in a tree of
height $d$. The first $p$ leaves account for the completed subtrees;
the active ancestors supply the remaining forks. Its address relative to
the prefix start is $(q+1)p+3u$. In the selector it is
$3p+p(p-1)/2+3u-1$ because leaf $i$ has $i$ increments and the root
needs only one read. Summing decimal widths at powers of ten gives
[$F$](../../src/esolangs/languages/brainif/proof_formulas.py).
From ten inputs a second bank races, with $k=3$ and the largest $s$ with
$2^s+2s\le n+1$. $F$ is the smaller of the two full prices, as the witness below
holds the words of both equally often.
A whole constant costs at most $28n+770<F$ (directly at eight and nine,
then even the dispatch costs at least $12T/n$).

## A witness survives both layouts

Take the largest $H$ with $H+2^H\le n$. Write $L=2^H$, $C=2^L$,
$P=T/(2L)$ and $B=\sqrt C$. List all $L$-bit words numerically if
$2P=C$. Otherwise concatenate the pairs $(i,i+j\bmod C)$, cycling all
$i$ for each $j=1,\ldots,P/C$. Complement the whole table if its last
bit is one. The $P$ pairs are distinct and nondiagonal. All upper blocks
are distinct; all lower words occur. Every input is essential. Every
$L$-bit word occurs equally often, so the same holds for the aligned
$w$-bit words ($s\le H$). This table attains the full bank price.

The DAG has $P-1$ upper forks, $P$ mixed pairs and complete lower
layers. Each node pays 28 characters for its reads, saving 17 at the
root. The output code adds at least 805. The $P-1$ upper forks have at
least one goto each, with distinct destinations. The $P$ pairs have
at least one goto each and at least $2P-C$ in total: a child can follow
only one parent. At multiplicity $m=2P/C>1$, each child retains at
least $m-1$ references. For $m=1$ the $P$ remaining targets are distinct.
In each complete layer with $a$ halves, every half retains at least
$2a-2$ references: falling through from a diagonal can remove two.
Distinct targets have addresses at least $1,3,5,\ldots$ in sorted order,
since each starts a block of at least two lines. Each goto also pays
12 characters before its address digits, including its newline.

The [integer comparison](../../src/esolangs/languages/brainif/tests/test_banks.py)
checks these lower charges against $F$ at $8\ldots63$ and a relaxed
bank price at $64\ldots1024$. In that relaxation each tree goto pays the
landing's digit width, every word target the selector's width, and all
word entries the cost of a top entry.

For $n\ge1025$, $w\ge512$, $8\le q\le32$, $n/w\le2+(2s+1)/w<2.038$,
and $c\le T/w^2$. There are fewer than $1.01c$ word blocks; even all
blocks together place the selector below $36c$. The landing is below
$2T$. Hence their decimal widths are at most $.302w+3$ and $.302n+2$.
Including newlines, charge the prefix at most
$G(59+.302n)+M(14+.302w)$, and the library at most
$1.01c(382+.604w)$. The fixed outputs and selector cost less than
$12000+70(.302n+2)$. Substitution gives a total below $.43T$.

Write $\log$ for the decimal logarithm. The digit sum on $y$ distinct
targets is at least $y(\log y-1)$ by integrating $\log x$.
The fixed goto characters cover this unit loss, including use of
$P\log P$ for the $P-1$ upper gotos. For $P\ge C$, the upper, mixed,
and first complete layers alone cost at least
$$P\log P+(2P-C)\log C+(2B-2)B\log B
\ge (3P-B)L\log2>.44T.$$
For $P=C/2$ the first two layers instead contribute $2P\log P$,
and the same complete layer contributes $(C-B)\log C$, again above
$.44T$. Thus the DAG is strictly longer on the witness throughout.

## Commands and written bits

The bank executes one entry jump, $3k-1$ selector tests, at most $i+3$
instructions at selector leaf $i$, $3h$ prefix tests and at most $i+2$
instructions at its leaf. The suffix needs at most $q+2+4(s-1)$, and
the zero tail including landing takes 52. All ones on the cycle witness
attains their sum, $3n+s+3q+53$. The DAG takes at most $4n+49$.
Where the latter can dominate (first at $n=42$, always from 106),
its [longest path](../../src/esolangs/languages/brainif/tests/resource_witnesses.py)
uses at most four distinct blocks per layer. Its size is at most
$4n(52+2\operatorname{digits}(16n+54))+900+2\operatorname{digits}(16n+54)$,
less than $12T/n$ from 32 onward (the polynomial bound obtained by
replacing each digit width by $n$ already suffices). Thus the DAG still
wins there. The native test emits this four-block recurrence directly at
32 to 128 inputs and compares it byte for byte to ordinary generation
at eight and sixteen. The larger of the two path bounds is exact.

On its all-one row the bank leaves 49 in the first two cells and builds
48 in cell 2. The three six-bit cells and two-bit pointer are maximal.
The input cursor reaches $n$ and the instruction cursor reaches the
longer full layout's line count $R$ at halt, giving $V=20+\operatorname{bl}(n)
+\operatorname{bl}(R)$. Every other bank has at most $R$ lines.

The DAG's two ASCII cells and pointer cost at most 13 bits. At each
physical input depth charge up to four lines per distinct residual,
including a copied ignored read: distinct nodes following that ignored
input already have distinct residuals there. The sum of layer caps is
$N=2P-1+\sum_{j=1}^H 2^{2^j}\le2P+2C\le6P$. Allowing its fixed tails,
the DAG has at most $4N+70$ lines (trailing ignored OR reads use a
single chain). For $n\ge8$ this is less than $128R$ since $R\ge M\ge2P$.
The seven extra bank bits cover its cursor.

At $n=1,\ldots,7$ the two-cell maxima use instruction widths
$6,7,7,7,7,8,8$. For ordinary DAGs the raw envelopes $4N+54$ are
$58,66,82,98,130,194,258$. At five and seven inputs at least three
lines fall away: a missing node saves four, two ignored levels save at
least four, and with at most one ignored level the first parent in at
least three successive internal layers takes a fallthrough. OR and
constant chains fit the same widths (at most $2n-1$ OR nodes, four
lines apiece, plus $2n+10$ for its tail). Native rows of the small DAG
witnesses reach each listed width with both cells and the full input cursor.
