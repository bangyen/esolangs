# Qrain source size

At $n\ge5$ put $N=2^{n-2}$, the number of four-row slots. The input and
output framing costs $11n+26$ characters. Count each subtree from its own
flag back to that flag. Entering from or leaving at another cell adds at
most the distances to the flag. For the root the two trips cost $4n-2$.

**Command budget.** A path through a two-sided test costs at most nine
local commands and five moves to and from the next flag. A one-sided guard
costs three, plus two moves to its bit and at most six for its child.
Skipping a test costs at most four moves. The final test fits fourteen
commands including the result flip. Hence a path of $r$ levels costs at
most $14r$ from its flag and back. A constant also fits this allowance.

For a single definition at depth $d$, the main path either traverses at
most $n$ tests or activates the pending flag within $d$ tests. The latter
prefix costs at most $14d+1$ from the root flag and back, including the
activation. Entering the root from the result and leaving for the pending
flag adds $2n-1+2d$. Dispatch and final travel add at most $3+2n-2d-1$.
Only the active path pays the $14(n-d)$ definition cost. Both paths fit
$18n+2$ commands, below the remaining $25n+34$ budget. Whenever a repeat
exists, the single definition therefore competes in the generator's size
comparison.

**Source accounting.** A two-sided test adds eleven characters plus at
most nine moves around its child tours. Sibling folds and one-sided guards
fit the same twenty-character allowance with their unused child omitted.
A four-row tour costs at most 43. A constant or missing four-row slot
can be charged eight. A constant with $r\ge2$ remaining inputs costs at
most $4r$, covered by expanding its $s=2^{r-2}$ slots at eight each and
its $s-1$ internal nodes at twenty each.

Suppose the selected block spans $s$ four-row slots and has $c$ live
copies. At most one copy per sibling pair survives folding. The main and
definition together retain $N-a$ slots where $a=(c-1)s$, counting unused
slots at eight. They save $(c-1)(s-1)$ internal nodes, pay $c$ activations
and three dispatch glyphs. The pending flag lies between the root flag and
the result, preserving the root's total boundary travel. If $V$ bounds
the retained slot charges, the size is therefore at most

$$15n+4+20N-20(c-1)(s-1)+c+3+V.$$

The generator selects the largest repeated span saving. Any live four-row
block of multiplicity $m$ thus satisfies $4(m-1)\le4a$. Moving one copy
into the definition can only reduce multiplicities. For $s=1$ the selected
block appears exactly once among the retained slots and every other block
appears at most $c$ times. Without a repeat, all live nonconstant blocks
are distinct and the size is at most $15n+4+20N+V$. Enumerating these
price limits gives 536, 981 and 1,849 characters at five, six and seven
inputs. The registered tables attain each value.

For a uniform upper bound take $t=167/5$. Only four four-row tours exceed
$t$, with prices 43, 43, 40 and 40. Their total excess is $t-1$, so
$V\le t(N-a)+(t-1)(a+1)$. Substitution leaves at most
$(20+t)N+15n+t+7-21(c-1)(s-1)$. The no-repeat case also fits that bound.
Dropping the nonpositive last term and rounding down gives
$\lfloor(267\,2^n+808)/20\rfloor+15n$ characters.
