"""1-866-025-4037 Boolean program generator.

A bare 0 or 1 prints and halts. Above the leaves, ? reads and chooses a
half. On equal halves, ? k k k X reads once and continues with X.
From five inputs, a nonconstant symmetric table stores its outputs in
set-count order. Each one takes the tail, then the selected head prints.
Every table also races :func:`_shared`, which spells each distinct
subtable once.

Size:
    Worst 4T-3 chars. n=4 parity: 61 chars, n=10 parity: 111 chars.
    A profile costs 8n+31 chars.  The shared route pays per distinct
    subtable: on a narrow mod-3 counter 381 chars at n=8 (1,021 as a tree),
    629 at n=12 (16,381) and 877 at n=16 (262,141).
"""

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_I = "`kk"  # k k x = x
_FIRST = "``rkr"  # r k r x y = x
_SKIP = "````?kkk"  # ? k k k X -> k k X -> X on either bit.


def _profile_list(outputs: str) -> str:
    """Apply one tail per input one, then select the output head."""
    # r b (r d) s = s b d. Only the head of the last cell is reachable.
    data = "".join(f"``r{bit}`r" for bit in outputs[:-1]) + f"`{_FIRST}{outputs[-1]}"
    # H1 f = f data, and (o H) f = f (H f).
    reader = "`o" * (len(outputs) - 2) + f"``r{data}{_I}"
    tail = f"``rk{_I}"  # tail x = x k, and k b d = d
    step = f"``?{tail}{_I}"
    return f"``{reader}{step}{_FIRST}"


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    best = _unshared(truth_table, n)
    return _shared(truth_table, len(best)) or best


def _unshared(truth_table: str, n: int) -> str:
    """Return the profile list or the tree."""
    if n >= 5 and (outputs := counted_outputs(truth_table, n)) is not None:
        return _profile_list(outputs)
    ids = subtree_ids(truth_table)
    parts: list[str] = []
    work = [(0, 0)]
    while work:
        depth, k = work.pop()
        if depth == n:
            parts.append(truth_table[k])
            continue
        lo, hi = 2 * k, 2 * k + 1
        # A skip ties at child height one (5 chars), then saves space.
        if depth + 1 < n and ids[depth + 1][lo] == ids[depth + 1][hi]:
            parts.append(_SKIP)
            work.append((depth + 1, lo))
        else:
            parts.append("``?")
            work += [(depth + 1, lo), (depth + 1, hi)]
    return "".join(parts)


_K = "``rkr"  # r k r x y = r x k y = k y x = x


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
