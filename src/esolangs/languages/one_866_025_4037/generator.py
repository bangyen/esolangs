"""1-866-025-4037 Boolean program generator.

A bare 0 or 1 prints and halts. Above the leaves, ? reads and chooses a
half. On equal halves, ? k k k X reads once and continues with X.
From five inputs, a nonconstant symmetric table stores its outputs in
set-count order. Each one takes the tail, then the selected head prints.

Size:
    Worst 4T-3 chars. n=4 parity: 61 chars, n=10 parity: 111 chars.
    A profile costs 8n+31 chars.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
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


def one_866_025_4037_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_866_025_4037(request.table)
