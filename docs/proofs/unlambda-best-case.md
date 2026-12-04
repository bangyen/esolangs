# Unlambda best-case bounds

Either constant attains the minimum source length $4n+2$ and the minimum
written workspace $32n+17+b(n)$ bits, where $b$ is bit length. The
constant prefixes the two-character printer with $n$ copies of READ
(the four-character read-and-delay fragment).

To bound a nonconstant program, follow a path from the root to a leaf
in the emitted tree, following a bound promise to its supplied body
when necessary. Each nonconstant level has its own OPEN containing the
three atoms @, d and k. Each unread level in a collapsed leaf has a
separate SKIP containing k, @ and i. Binding a share stores its body
once; following it advances to a deeper level, so these charges are
to distinct source occurrences. The terminal output contributes at
least one further atom. With $a\ge3n+1$ atoms, the binary application
tree requires $a-1$ backticks, so its length exceeds the constant's.

Every source atom initially charges eight bits in the task. A nonconstant
root applies its read node to a share or v. On the descent to the first
@, the continuation holds both the outer argument and the read's
argument, together containing every source atom except @. Task and
continuation peaks thus total at least $8(2a-1)$ bits. All runs also
write the character, halt flag and input cursor, costing $9+b(n)$.

For a constant the initial task holds $2n+1$ atoms and the first
argument frame holds $2n$. At each read the evaluator replaces the
promise by its suffix applied to the one-atom success flag. Descending
to the next read removes two source atoms and leaves one flag pending.
Thus neither peak grows on the descent. Unwinding applies the printer
and the identity flags, charging at most one atom per pending argument.
The two initial peaks and the common character, halt and cursor costs
give the stated workspace.

Best-case execution is $\min(14n+2,13n+165)$ steps. Each constant READ
takes ten transitions to enter its suffix and four to apply the returned
function to the pending flag. Evaluating the printer and halting take
two more.

In a nonconstant node, OPEN takes ten transitions to enter the delayed
body and three more to enter k's operand. A collapsed-leaf SKIP takes
fourteen transitions to enter its suffix. These charges finish before
the next read. On normal return each OPEN also handles the returned
operand in its pending function frame for k, a separate transition.
Printing and halting thus give the $14n+2$ floor on every normal run.

Only the terminal complement contains the exit combinator e. An exiting
run has already paid at least $13n$ for the reads and one transition
to descend from the root application. After the last OPEN enters k's
operand, evaluating the complement fragment on character zero takes 32
transitions to return its partially applied s. The six transitions that
follow apply k to that value, evaluate the pending success flag and
apply the resulting constant function to the flag. Applying the returned
s to its argument costs another 22 transitions through exit. These last
22 can be counted with an opaque value as argument: the inner s prints
one and e receives the argument before it can be applied. Character one
discards that inner s and cannot take its exit. Thus the exiting path
costs at least $13n+61$ before charging any earlier branch selection.

If all levels before the complement have equal halves, the table is the
complement of the last input. Each level has just one distinct child, so
no share qualifies. All $n$ OPENs return through k and their pending
success flags before the root applies the result to v. The six return
transitions per OPEN alone cover the extra transition per read needed
for the constant floor.

Otherwise the path enters an unequal-half split before the last read.
After its OPEN has entered k's operand, evaluating the two tests and
returning the partially applied s takes at least 35 steps. In the
interpreter each application of two atoms takes six steps to return;
the query applied to i takes seven because the query also applies i to
its flag. Counting the application nodes in the split gives 35 steps
with one bound arm and 37 with two promised arms. A promise takes
three steps to return regardless of its body; a bound arm is the atom i.
The two flags and their order leave these counts unchanged.

Returning the split through k and the pending flag takes six steps,
ending with a returned value. At least one more transition handles
that return before the machine can apply the split's s. The same
return-to-application transition after the terminal complement is
separate from its 22 application steps, raising the exit floor to
$13n+62$ before charging splits.

From application of the split's s to entry into a child body, the
dispatch costs depend on the selected arm:

| Selected arm | Steps to enter body |
| --- | ---: |
| Promised left | 9 |
| Promised right | 16 |
| Bound left | 18 |

Expanding s builds the application of two arms to the share. The
machine descends the outer and left applications and evaluates both
operands before applying the left arm. A selected promise then opens
its body applied to the share. A selected right promise first waits
for the left v to return. A selected bound arm is always placed first:
i returns the share, the right v returns v, then the share opens on v.
Counting until evaluation enters the promise body gives the table;
its contents do not affect dispatch.

Two promised arms therefore cost at least $37+6+1+9=53$ extra steps.
With a bound arm the selected promise can only be on the right, so
the cost is at least $35+6+1+16=58$. Each charge ends before the
next read. An exit with $r$ visited splits costs at least
$13n+62+53r$. One split gives the exact constant minimum through
113 inputs. Two splits already cost $13n+168$, above the following
witness. Thus any run beating the constant and attaining the minimum
must visit exactly one unequal-half split before the complement.

Consider a path with one split. Before it, the equal-half nodes have
one distinct descendant per depth. After selecting its arm, the path
to the complement is again an equal-half chain, this time the entire
selected subtable. Binding a share requires two distinct occurrences
at the same depth (the generator counts equal children once). Thus
neither immediate arm can be a share supplied above or at this split.
Both arms are promises.

A nonroot equal-half node never needs to introduce a binding. Its
child occurs once, and any repeated candidate lies strictly below
that child and is eligible in the child's own sharing window. Moving
the binding into the child has the same length: the application and
delay move past one OPEN. If the child independently chose another
binding, the outer binding is redundant. The generator breaks ties
in favor of the node without a new binding. This argument also holds
with an inherited share: making a share available never lengthens
the unbound alternative. A direct bound arm replaces a promised tree
by i, forcing a bound equal child replaces its tree by the shorter
force fragment, and every independent binding remains available.
Induction on height covers the other arms.

If there is no binding application on the visited path except the
root application, every OPEN returns through its k frame. Indeed,
each equal-half chain evaluates its child as k's operand, and each
split, force fragment or complement must return its s through all
those frames before receiving its argument. The application entering
a promised child supplies its argument outside that chain. The six
return steps per OPEN put these runs above the constant floor.

Otherwise the split itself introduces a nonroot binding. Its chosen
share must occur in the selected arm. If it occurred only in the
other arm, moving the binding into that arm would again tie or
shorten the source: the arm is already promised, the shared subtree
is strictly below it, and its own window includes both occurrences.
The competing split without a new binding wins that tie. Hence an
equal-half node in the selected arm uses the force fragment to enter
the bound subtree. This subtree is itself a projection ending in the
complement, so it introduces no further binding.

In addition to $13n$ read steps, this path pays at least the following
disjoint costs. Each returned s first passes through its OPEN and then
receives the argument supplied by the enclosing application. Intervening
equal-half OPENs can only add returns.

| Stage | Extra steps |
| --- | ---: |
| Descend the root and the split's binding applications | 2 |
| Split: evaluate two promised arms, return through OPEN, receive the delayed share, dispatch | $37+6+5+9=57$ |
| Force: evaluate s i (k v), return through OPEN, receive the share value, enter its body | $16+6+3+18=43$ |
| Complement: evaluate, return through OPEN, receive v, apply through exit | $32+6+3+22=63$ |

Receiving a delayed argument takes five steps from the return to the
application, versus three for an evaluated value. In the force row
the left i returns the share, the right k v returns v, and applying
the share enters its body with v. These costs total 165. Together
with the zero- and multiple-split cases this proves the lower bound.

For $n\ge7$, repeat the word
`10100010` to fill the table and run row zero. At seven inputs the
generator repeats the word sixteen times. Native execution reads seven
zeros, prints one and exits on transition 256. From transition one to
exit, the root argument frame stays on the stack and never receives a
returned value.

Each further input duplicates the whole table. The new root has equal
halves. Its four-level sharing window lies entirely in the equal-half
prefix, where the generator counts each child once. No share qualifies,
so the source inserts exactly one OPEN inside the outer application.
Entering its operand costs thirteen transitions. The remaining run
sees the same seven-input body and unread suffix; its first read
overwrites the current character. Only the pending outer frames differ,
and exit discards them before inspecting them. Induction gives
$256+13(n-7)=13n+165$ steps. The witnesses tie
at 163 inputs; the repeated word wins thereafter.
