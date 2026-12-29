# Every order of a generated Thue program's rewrites gives the same answer

Thue draws its next rewrite among all that are possible. The generator's programs may
offer several at once, at any arity and for any table.

**Theorem.** From the state a program starts in, with its `n` input lines, every order
of rewrites halts after the same number of them, in the same state, with the same output.

## No two rewrites overlap

The left sides of the table's rules are

- `Ma` `Mb` `Sa` `Sb` `La` `Lb` `0a` `0b` `1a` `1b` `0N` `1N`, and
- the single characters `I` and the symbols, among them `c` to `f`.

Take two occurrences that share a character. Those of two characters cannot start at the
same place unless they are the same, since each left side has one rule. If one starts a
place after the other, the last character of the first, one of `a` `b` `N`, is the first
of the second, one of `M` `S` `L` `0` `1`: impossible. A single character that is a left
side is in none of the pairs. So in any string at all, two different occurrences share no
character. The rules depend on the table only in which symbols there are, and a symbol is
never a letter above, so this holds for every table and arity.

A layout for a narrow width adds one rule a chunk, whose left side is a name in letters no
other rule has. The start is the first name, and a name's rule leaves the next at its end,
so there is one name at a time, and it occurs once.

A walk's left sides are `MS` `MT` `I` `K0` `K1`, and `q0` `q1` `qME` for a state `q`. Only
`qME` and `MS` or `MT` end and start alike, on `M`, and there the next character would be
both `E` and `S` or `T`. A constant's are `SR` `LR` `0` `1` and a narrow one's names.
`SR` and `LR` end alike and start with no `R`.

## One line at most waits to be read

A rewrite that reads is the one thing whose result depends on when it happens. In the
table's programs `I` reads. The markers `M` and `S` stand together behind `L`, since none
is ever written and nothing is written between two. Only the last of them can stand beside
a letter, and its rewrite puts an `I` there. The next marker then has this `I` beside it,
later a digit, or an `N`, and a letter only after the `I` is gone. So there is one `I` at a
time, and the `k`-th read is of the `k`-th line in every order. In a walk and a constant
there is one marker, so one rewrite is possible at a time.

One rewrite at most prints: it takes the only `L`.

## So the order does not matter

Let `p` and `q` be two rewrites possible in one state. They share no character, and each
replaces only its own occurrence. So `q` is possible after `p` and `p` after `q`, and both
orders lead to the same state; at most one of them reads and at most one prints, so the
input left and the output are the same too. Hence if one order halts after `m` rewrites,
all do, in the same state: by induction on `m`, let that order start with `p` and another
with `q`. After `p`, `m - 1` are left in every order, `q` is one that may come first, and
after `p` and `q`, `m - 2` are left. That is also the state after `q` and `p`, so `m - 1`
are left after `q`, in every order by the induction. ∎

## The answer

By the theorem one order is enough. Expand every symbol and name first. Then let each
digit go to the end before the next line is read. A `0` before `x y` leaves `x` and stands
as a `0` behind `y`, by way of `1`; a `1` before `x y` leaves `y` and stands as a `1`. So a
read keeps the first or the second of each pair, and `2^k` rows become `2^(k-1)`. An ignored
input's digit meets its `N` and both go. After `m` reads that count one of the table's `2^m`
rows is left beside `L`: the one whose index is the bits read, since rows stand
bit-reversed. The last symbol may have brought up to seven letters more; they stand behind
the table's, and so do what is left of them. `L` and its letter print the answer, and with
no `L`, `M` or `S` every digit only walks to the end.

## A count read in any order

A table whose answer depends only on how many inputs are 1 is not a table program: its
reads land in any order, and its rewrites overlap. The theorem's claim still holds.

The state starts `L`, `n` markers `S`, then `E`, or `t` tokens `z` and `F`. One digit,
`e`, is deleted wherever it is (`e::=`); the other, `d`, is counted. `S::=:::` is the only
reading rule, so the `k`-th read, whichever `S` it rewrites, takes the `k`-th line: every
line is read once, in order, and since the answer does not depend on which input is
which, it does not matter where it lands. No rule writes `S`, `L`, `E` or `F`, and none
but the printing rule removes `L`.

*Classes.* Let the answer by count repeat with period `p` from `s` on, `s + p` the
fewest classes. Where `s + p <= n` the rule `d^(s+p)::=d^s` takes `p` away from a count
of at least `s + p`, which keeps the count's class; the printing rules `L d^c E::=~f(c)`
are for `c < s + p` only, where the class is `c`. `L` and `E` stand together only with
nothing but `d` between them: every `S` read, every `e` gone. The run of `d` left has
the class of the count read, and while it is `s + p` or longer the collapse can fire and
no printing rule can, so it ends with exactly one print of the right answer.

*A step at `t`.* The `z` and `F` never move, and every digit stands left of them. `d z`
deletes a token and a digit, and `d F::=F` deletes a digit only once no `z` is left.
`L z` meets only with every `S` read and every digit gone, so with fewer than `t`
tokens deleted: the count is under `t`. `L F` meets only with no token left: the count
is `t` or more. One of the two meets at the end, and both remove `L`.

In both, every rewrite but the reads and the print deletes a character, the number of
each kind is fixed by the count (reads `n`, deletions of `e` `n - c`, collapses or token
and sweeper deletions by `c`), so every order halts after the same number of rewrites,
with the same output, printed after the last read.

`src/esolangs/languages/thue/tests/test_boolean_thue.py` checks the first section on the
rules of programs of every kind, and on every state of a run for every table to three
inputs and sampled larger ones; it also tries every order on every table to two inputs.
Any program whose rewrites overlap, whatever built it, is checked in every order instead:
every order of every row to four inputs, where a print must follow the last read, and past
four every rewrite possible at every state of a seeded run, each finished.
