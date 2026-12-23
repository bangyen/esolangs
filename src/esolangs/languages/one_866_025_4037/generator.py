"""1-866-025-4037 Boolean program generator.

A bare 0 or 1 prints and halts. Above the leaves, ? reads and chooses a
half. On equal halves, ? k k k X reads once and continues with X.
A run of r >= 3 such reads is one drain, ``o^r (K X)`` applied to the
skip: O x y = y (x y), so 2r + 14 chars against 8r (first input alone:
107 to 65 chars at n=8; a constant 3n + 2 steps against 2n).
A leaf may stand for 2 or 4 rows: the tree is then applied to shared
arguments, and the leaf is a short combinator that makes them read the last
one or two inputs and print (:data:`_CODES`).  Ignored last inputs are
not split on: each printing argument skips them first, as a leaf runs one
print once (n=8, one of them ignored: 443 to 249 chars on a random table).
A nonconstant table symmetric on its essential inputs races a list of its
outputs in set-count order: each one read takes the tail, an ignored input
is a skip, then the selected head prints.  Inputs the table cannot tell apart
otherwise share a weight, each one read taking that many tails over the
outputs by a count a class.  A negative weight takes them on a 0.
Every table also races :func:`_shared`, which spells each distinct
subtable once.

Size:
    Worst 4T-3 chars through n=2, then 2T+11. n=4 parity: 43 chars, n=10
    parity: 111 chars, n=10 random 1847: 1,651 chars.
    A profile costs 8n+31 chars.  The shared route pays per distinct
    subtable: on a narrow mod-3 counter 381 chars at n=8 (419 as a tree),
    629 at n=12 (6,175) and 877 at n=16 (98,337).
    A random table by count over two interleaved classes of six:
    6,127 -> 685 chars.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_I = "`kk"  # k k x = x
_FIRST = "``rkr"  # r k r x y = x
_SKIP = "````?kkk"  # ? k k k X -> k k X -> X on either bit.
_K = "``rkr"  # r k r x y = r x k y = k y x = x
#: A drain's fixed cost: its application, ``K`` and the skip.
_DRAIN = 1 + 1 + len(_K) + len(_SKIP) - 1


def _profile_list(outputs: str, weights: Sequence[int]) -> str:
    """Apply an input one's weight in tails, then select the output head.

    A run of read inputs of one weight applies the step by ``o``; an ignored input
    between runs is a skip.  The outermost term reads first, so the list is wrapped
    from the last input in.
    """
    # r b (r d) s = s b d. Only the head of the last cell is reachable.
    data = "".join(f"``r{bit}`r" for bit in outputs[:-1]) + f"`{_FIRST}{outputs[-1]}"
    # H1 f = f data, and (o H) f = f (H f).
    term, i = data, len(weights) - 1
    while i >= 0:
        if not (weight := weights[i]):
            term, i = _SKIP + term, i - 1
            continue
        run = 0
        while i >= 0 and weights[i] == weight:
            run, i = run + 1, i - 1
        # tail x = x k, k b d = d, and r k t x = t x k repeats it.
        taken = "``rk" * abs(weight) + _I
        step = f"``?{_I}{taken}" if weight < 0 else f"``?{taken}{_I}"
        term = "`" + "`o" * (run - 1) + f"``r{term}{_I}{step}"
    return f"`{term}{_FIRST}"


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    best = _unshared(truth_table, n)
    return _shared(truth_table, len(best)) or best


#: What a leaf for 2^h rows is applied to, and the leaf for each answer list,
#: by h.  Found by annealing the arguments for short leaves: a head combinator
#: only rearranges what follows it, so distinct leaves make the arguments read
#: the last h inputs and answer differently.  Each read comes before the print,
#: and no argument copied by o prints twice.
_CODES: dict[int, tuple[tuple[str, ...], dict[str, str]]] = {
    0: ((), {"0": "0", "1": "1"}),
    1: (
        ("q", "?", "k", "k", "`0r", "1"),
        {"00": "r", "01": "o", "10": "q", "11": "k"},
    ),
    2: (
        ("```?`kko``rr?", "`r`rk", "`ko", "k", "o", "`1r", "`0r"),
        {
            "0000": "`ok",
            "0001": "`ro",
            "0010": "`qr",
            "0011": "`q`rr",
            "0100": "r",
            "0101": "`rr",
            "0110": "`q`qr",
            "0111": "`q`oq",
            "1000": "`rk",
            "1001": "``qor",
            "1010": "q",
            "1011": "o",
            "1100": "`rq",
            "1101": "`r`oo",
            "1110": "`kk",
            "1111": "`qk",
        },
    ),
}


def _unshared(truth_table: str, n: int) -> str:
    """Return the profile list or the shortest tree."""
    ids = subtree_ids(truth_table)
    trees = [_tree(truth_table, ids, n - held, held) for held in _CODES if held <= n]
    used = essential_inputs(truth_table, n)
    # Ignored last inputs: the tree over the rest, its prints read them.
    late = n - 1 - used[-1] if used else 0
    rest = truth_table[:: 1 << late]
    ids = subtree_ids(rest)
    if late:
        trees += [
            _tree(rest, ids, n - late - held, held, late)
            for held in _CODES
            if held <= n - late
        ]
    # Ignored inputs above the leaves share one skip: a leaf code gives Q
    # the argument it needs after it.
    for held in (1, 2):
        depth = n - late - held
        if passed := frozenset(i for i in range(depth) if i not in used):
            trees.append(_tree(rest, ids, depth, held, late, passed))
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = projected if len(used) == 1 else counted_lookup(projected)
    if counted is not None:
        trees.append(_profile_list(counted.table, counted.weights))
    trees += [
        _profile_list(signed.table, signed.weights)
        for signed in signed_lookups(projected)
    ]
    return min(trees, key=len)


def _tree(
    truth_table: str,
    ids: Sequence[Sequence[int]],
    n: int,
    held: int,
    late: int = 0,
    passed: frozenset[int] = frozenset(),
) -> str:
    """Read ``n`` inputs down to leaves for ``2^held`` rows each.

    Each print first skips ``late`` more inputs: a leaf runs exactly one
    print once, so 8 chars an input per printing argument, not per leaf.
    The tree is first applied to one skip W per ``passed`` depth, in order,
    and a node there is ``` `qX ```: Q X W z = W (X z) reads, then X runs on
    the rest, 2 chars a node against a skip's 8 (n=8, input 5 ignored:
    437 to 311 chars on a random table).  Requires ``held`` >= 1.
    """
    arguments, codes = _CODES[held]
    if late:
        skip = _SKIP * late
        # The printing arguments are the ones holding a bit.
        arguments = tuple(skip + a if {"0", "1"} & set(a) else a for a in arguments)
        if not held:
            codes = {rows: skip + leaf for rows, leaf in codes.items()}
    parts = ["`" * (len(arguments) + len(passed))]
    work: list[tuple[int, int] | str] = [(0, 0)]
    while work:
        item = work.pop()
        if isinstance(item, str):
            parts.append(item)
            continue
        depth, k = item
        if depth == n:
            parts.append(codes[truth_table[k << held : k + 1 << held]])
            continue
        lo, hi = 2 * k, 2 * k + 1
        if depth in passed:
            parts.append("`q")
            work.append((depth + 1, lo))
            continue
        run = 0
        while (
            depth + run + 1 < n
            and depth + run not in passed
            and ids[depth + run + 1][lo << run] == ids[depth + run + 1][(lo << run) + 1]
        ):
            run += 1
        if run * 8 > _DRAIN + 2 * run:
            # O x y = y (x y): o^run (K X) applied to the skip is the skip
            # applied run times to X.
            parts.append("`" + "`o" * run + "`" + _K)
            work += [_SKIP[1:], (depth + run, k << run)]
        elif run:
            # A skip ties at child height one (5 chars), then saves space.
            parts.append(_SKIP)
            work.append((depth + 1, lo))
        else:
            parts.append("``?")
            work += [(depth + 1, lo), (depth + 1, hi)]
    return "".join((*parts, _SKIP[1:] * len(passed), *arguments))


def _wrap(term: str, times: int) -> str:
    """λa. term, ``times`` times: r term k a = k a term = term."""
    return "``r" * times + term + "k" * times


def _select(width: int, j: int) -> str:
    """λa_0 .. a_{width-1}. a_j; later arguments pass through to a_j.

    Built from k, q and r only: o would copy an argument.
    """
    rest = width - 1 - j
    if rest == 0:
        return _I if j == 0 else _wrap("k", j - 1)
    # Exhaustive search through 13 characters found the core for rest = 2;
    # q c K a = K (c a) drops one more after it.
    core = _K if rest == 1 else "``q" * (rest - 2) + "``qr`q``rkk" + _K * (rest - 2)
    return _wrap(core, j)


def _shared(truth_table: str, limit: int) -> str | None:
    """One read a distinct subtable, applied flat, if shorter than ``limit``.

    The program applies ``P_0`` to ``P_1 .. P_n``: ``P_d`` lists level d's
    distinct subtables, each ``? h l`` with h and l selectors over level
    d+1's list, and ``P_n`` the bare leaves.  A read keeps h or l, which
    keeps one term of the next list and passes the rest on; the selected
    leaf is left bare and prints.  The last level may hold its leaves
    directly instead.  Every path reads every input.  Building stops once
    the text reaches ``limit``.
    """
    levels, leaves = subtable_levels(truth_table)
    n = len(levels)
    best = None
    for direct in (False, True):
        parts, length = [], -1
        for depth, pairs in enumerate(levels):
            width = len(levels[depth + 1]) if depth + 1 < n else len(leaves)
            for zero, one in pairs:
                if direct and depth == n - 1:
                    low, high = str(leaves[zero]), str(leaves[one])
                else:
                    low, high = _select(width, zero), _select(width, one)
                part = "``?" + high + low
                if zero == one and len(high) > 5:
                    part = _SKIP + high
                parts.append(part)
                length += len(part) + 1
                if length >= limit:
                    break
            if length >= limit:
                break
        else:
            if not direct:
                parts += [str(bit) for bit in leaves]
                length += 2 * len(leaves)
            if length < limit:
                best = "`" * (len(parts) - 1) + "".join(parts)
                assert len(best) == length, (len(best), length)
                limit = length
    return best


def one_866_025_4037_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_866_025_4037(request.table)
