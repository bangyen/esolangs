# Backstroke workspace

The tape stores instruction IDs assigned in source order. Permutations
reorder the tape without copying entries. The pointer stays within
the original tape, and the workspace model also charges the halt
and output flags.

From seven inputs, a positional table with more than $n+1$ entries
starts with the answer identities. They get IDs 1 and 2, and the
interpreter steps past them because a non-identity router lies ahead.
The original routers and answer tape then run at a uniform offset
of two cells. The $3n+2$ prefix and router cells cost
$O(n\log(n+1))$ bits. Each of at most $T=2^n$ answer cells costs at
most two bits. Smaller positional and counted tables have at most
$4n+1$ cells total.

A shared diagram has one pair of router cells per distinct subtable.
At remaining height $h$, there are at most
$\min(T/2^h,2^{2^h})$ distinct subtables. Let
$k=\lfloor\log_2 n\rfloor$. The sum over $h\ge k$ is bounded by
$2T/2^k=O(T/n)$ by the geometric series. For $h<k$, each level
has at most $2^{n/2}$ subtables, giving another
$O(\log(n+1)\sqrt T)=O(T/n)$. The diagram therefore has
$O(T/n+n)$ cells with IDs of at most $O(n)$ bits each.

All layouts use $O(T)$ workspace, including the pointer and flags.
The two added identities cost 18 source characters and two steps
when the large positional route wins.
