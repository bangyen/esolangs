"""Number constants for the Collatz Multiverse generators."""

from collections.abc import Iterable


def _cm_plan(m: int) -> tuple[int, int]:
    """Return ``(b, c)`` with ``m = 2 b + c``, ``b`` odd and ``0 <= c <= 3``.

    ``v = a x + b`` applies the Collatz rule to ``v``: odd or zero becomes
    ``v * a + b``, even halves.  A fresh register copies ``b`` with
    ``v = z x + b``; ``b`` odd then makes ``b * k2 + c``.  Since
    ``2 b`` is 2 mod 4, ``c = (m - 2) mod 4`` forces ``b`` odd, so a constant
    needs its halving chain plus k3: O(log m) lines, within ~2 lines of the
    minimal exhaustive plan (test oracle).  Needs ``m >= 3``.
    """
    c = (m - 2) % 4
    return (m - c) // 2, c


def _cm_chain(
    need: Iterable[int], *, pending: set[int] | None = None
) -> dict[int, tuple[int, int]]:
    """Map missing constants above 2 to their odd-halving ``(b, c)`` plan."""
    plan: dict[int, tuple[int, int]] = {}
    todo = [n for n in need if n > 2]
    while todo:
        m = todo.pop()
        if m not in plan and (pending is None or m in pending):
            plan[m] = _cm_plan(m)
            todo += [v for v in plan[m] if v > 2]
    return plan


def _cm_constants(
    needed: Iterable[int], *, pending: set[int] | None = None
) -> list[str]:
    """Lines building Collatz Multiverse constants for the values in ``needed``.

    Without ``pending``, start at line 1 with captures of k1/k2. Otherwise
    consume only its uninitialized members using :func:`_cm_plan`.
    """
    plan = _cm_chain(needed, pending=pending)
    lines = (
        [
            "k1=z x+lineNumber,NOT PRINT.",
            "k2=z x+lineNumber,NOT PRINT.",
        ]
        if pending is None
        else []
    )
    for n, (b, c) in sorted(plan.items()):
        lines.append(f"k{n}=z x+k{b},NOT PRINT.")
        addend = f"k{c}" if c else "zero"
        lines.append(f"k{n}=k2 x+{addend},NOT PRINT.")
    if pending is not None:
        pending.difference_update(plan)
    return lines
