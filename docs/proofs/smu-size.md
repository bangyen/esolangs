# Smu worst-case source size

From ten inputs the maximum is the exact length of the four-row dictionary program. The race emits the shorter of this program and the shared tree. Direct constants cost less than $K$ in this range. Through nine inputs the shared-tree proof is in the language ledger.

## Dictionary size

Write $T=2^n$, $K=T/4$ and $d=n-2$. The dictionary spells each four-row mask
as a parenthesized subtree. After block $i$ (numbered from one), the full
tree closes and reopens $h$ levels, where $h$ counts the trailing zero bits
of $i$. After the parentheses already in the tokens, the remaining gap is
$h$ copies of the split macro and a close parenthesis, followed by $h$ open
parentheses. The 48 single-letter tokens include this gap for heights zero,
one and two. Later heights use one extra macro. The last block uses the
zero-gap token and the suffix closes the tree. Expansion therefore gives an
ordinary full tree with the usual terminal split. Its execution and
workspace fit the existing full-tree bounds.

Let $F(n)$ count the fixed definitions, opening parentheses and final
suffix, and let $g_h$ be the gap name at height $h$. The program costs
exactly

$$
F(n)+K+\sum_{h=3}^{d-1}|g_h|K/2^{h+1}.
$$

The generator prices this expression before emitting. Gap names cost one
character through height six and at most $h-5$ thereafter. Summing the
geometric tail bounds the variable part by $(1+1/8+1/64)K=73T/256$. The
fixed part is less than $1100+4n^2$: the initial dictionary has fewer than
900 characters, each gap definition costs at most $3h+5$ (14 at height
three), and the opening
and closing strings cost at most $4n$.

## Witness

Take the largest power of two $r$ with $r2^r\le T$. The witness uses all
$2^r$ masks of $r$ rows equally often. With exactly one copy, enumerate
them. Otherwise enumerate ordered pairs of mask indices $(i,i+1+j)$ modulo
$2^r$, cycling through every $i$ before advancing $j$ from zero. There are
at most $2^{2r-1}$ pairs by maximality of $r$. Their children differ, the
pairs are distinct, and every higher level contains only distinct subtrees.
Thus the shared generator must print all $T/r-1$ splits above its mask
tokens, at least three characters per split. The order of the mask alphabet
does not affect this argument.

To bound the token lengths, sum $11^{-|s|}$ over the rendered tokens $s$ of
all masks at one level. The two leaf tokens start below 48. At any other
level, declared names contribute at most 44, since there are at most
$44\cdot10^{w-1}$ names of width $w$. An inline pad adds at least two
characters to its child, and an inline split adds at least three to its
ordered pair of children. Hence a child sum at most 48 gives a parent sum at
most $44+48/11^2+48^2/11^3<48$. This holds in the generator's final
delimiter pass, including macros it chose to inline.

By the arithmetic-geometric mean inequality the mean length across all $2^r$
tokens is at least $r\log_{11}2-\log_{11}48$. Since $11^2<2^7$ and
$48<11^2$, including the upper splits gives more than $2T/7+T/r-3$
characters. This exceeds the dictionary size from 14 inputs: $2/7>73/256$
and $T/r-3>1100+4n^2$. At 14 use $r=8$; from 15 use $r\le n$ and $2^n/n$
grows faster than $n^2$.

At ten through thirteen inputs the same registered tables emit shared trees of 1,312, 2,304, 4,312 and 7,536 characters. The dictionary wins at 1,237, 1,541, 2,135 and 3,312. Together with the bound above these witnesses attain every regime.
