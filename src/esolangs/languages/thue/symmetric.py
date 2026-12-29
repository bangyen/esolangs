"""Count a symmetric table's ones in any order (docs/proofs/thue-order.md).

A table that depends only on how many inputs are 1 is read into a run of ``S``, each
rewritten to its line in whatever order Thue draws: the stream is still read in
order, and where each line lands does not matter.  One digit is deleted and the
other counted, ``d`` say, with ``c`` of them, and the answer is printed once ``L`` and
the end marker meet, so after the last read.

* A count's classes: ``d`` repeated ``s + p`` times becomes ``s`` of them, where the
  answer by count repeats with period ``p`` from ``s`` on, and ``L d^c E`` prints the
  answer for each class ``c`` left.
* A threshold, one answer below ``t`` and the other from ``t`` on: ``t`` tokens ``z``
  stand before ``F``, a ``d`` deletes one, a ``d`` beside ``F`` is deleted, and ``L``
  meets a ``z`` below ``t`` and ``F`` from ``t`` on.

Both are built for each digit; the shortest is taken.
"""

from __future__ import annotations


def symmetric(table: str, n: int) -> str | None:
    """Return the shortest count program for ``table``, or ``None`` if it is not one."""
    by_count: dict[int, str] = {}
    for row, bit in enumerate(table):
        if by_count.setdefault(row.bit_count(), bit) != bit:
            return None
    answers = [by_count[c] for c in range(n + 1)]
    programs = []
    for digit, other in ("10", "01"):
        counted = answers if digit == "1" else answers[::-1]
        programs.append(_classes(counted, n, digit, other))
        if (step := _threshold(counted)) is not None:
            programs.append(_tokens(*step, n, digit, other))
    return min(programs, key=len)


def _period(answers: list[str]) -> tuple[int, int]:
    """Return ``s`` and ``p``: the fewest classes ``s + p``, then the least ``s``."""
    last = len(answers)
    # ``s + p`` = ``last`` always holds, at ``s`` = ``last - 1``.
    return next(
        (start, classes - start)
        for classes in range(1, last + 1)
        for start in range(classes)
        if all(answers[c] == answers[c - classes + start] for c in range(classes, last))
    )


def _classes(answers: list[str], n: int, digit: str, other: str) -> str:
    start, period = _period(answers)
    rules = ["S::=:::", f"{other}::="]
    if start + period <= n:
        rules.append(f"{digit * (start + period)}::={digit * start}")
    rules += [
        f"L{digit * c}E::=~{answers[c]}" for c in range(min(n + 1, start + period))
    ]
    return "\n".join([*rules, "::=", f"L{'S' * n}E"])


def _threshold(answers: list[str]) -> tuple[int, str, str] | None:
    """Return ``t`` and the answers below and from it, if the answers step once."""
    steps = [c for c in range(1, len(answers)) if answers[c] != answers[c - 1]]
    if len(steps) != 1:
        return None
    return steps[0], answers[0], answers[-1]


def _tokens(at: int, below: str, above: str, n: int, digit: str, other: str) -> str:
    rules = ["S::=:::", f"{other}::=", f"{digit}z::=", f"{digit}F::=F"]
    rules += [f"LF::=~{above}", f"Lz::=~{below}"]
    return "\n".join([*rules, "::=", f"L{'S' * n}{'z' * at}F"])
