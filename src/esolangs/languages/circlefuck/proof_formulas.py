"""Written-state and size terms."""

from esolangs.languages.circlefuck.generator import _plan, _splits
from esolangs.languages.circlefuck.interpreter import parse


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Measure the initial tape and its extent."""
    cells = parse(program)
    return {
        "B": sum(max(1, cell.bit_length()) for cell in cells),
        "R": len(cells),
    }


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return D, a full packed program's characters past T/4.

    An entry is a character, or two for a backslash.  Complementing the table
    turns a backslash into an ``a``, so at most half the entries are doubled;
    a block's last entry holds under six rows and is neither.
    """
    if n < 7:
        return {"D": 0}
    total = 1 << n
    plan = min(
        (
            _plan(n, [], list(range(n)), "0" * total, low, count, None)
            for low, count in _splits(n, quarter=False)
        ),
        key=lambda plan: plan.size,
    )
    doubled = total // plan.block * (plan.block // 6) // 2
    return {"D": plan.size + doubled - total // 4}
