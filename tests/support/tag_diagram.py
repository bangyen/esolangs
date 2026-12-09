"""Run bounds of a ``TagDiagram``, read back from its productions."""


def diagram_shape(rules: list[str]) -> tuple[int, int] | None:
    """Return ``(m, P)`` when ``rules`` are a ``TagDiagram``'s productions.

    By phase (productions rotate by 0 or 3), the root region at 3m + 1 has
    its only ``1`` at 3m + 2 and length P; the copy before it carries its
    ``1`` at 3(m - 1).
    """
    period = len(rules)
    for start in (0, 3):
        by_phase = rules[period - start :] + rules[: period - start]
        if by_phase[:4] != ["", "", "", "0"]:
            continue
        for m in range(2, (period - 2) // 3 + 1):
            root, copy = by_phase[3 * m + 1], by_phase[3 * m]
            if (
                len(root) == period == len(copy)
                and root.find("1") == 3 * m + 2 == root.rfind("1")
                and copy.find("1") == 3 * m - 3
            ):
                return m, period
    return None


def worst_steps(rules: list[str], queue_bits: int) -> int:
    """Tag steps of the all-ones row, L0 + 2 + mP + Pm(m-1)/2, else 0.

    Round r >= 1 deletes the shifter, P per later set input and the region
    P - x_{r-2}; shifters and region shortfalls telescope to x_{m-1}, so the
    all-ones row is the maximum.
    """
    if (shape := diagram_shape(rules)) is None:
        return 0
    m, period = shape
    return queue_bits + 2 + m * period + period * m * (m - 1) // 2


def peak_bits(rules: list[str], queue_bits: int) -> int:
    """Queue bound, else 0.

    A round holds at most max(L0, mP + 1) bits, and the piece being read
    appends at most P + 1 before it is gone.
    """
    if (shape := diagram_shape(rules)) is None:
        return 0
    m, period = shape
    return max(queue_bits, m * period + 1) + period + 1
