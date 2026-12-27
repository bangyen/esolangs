"""Names for the runs of answers that a table repeats."""

from collections import Counter


def named_runs(
    table: str, run: int, names: str, least: int
) -> tuple[dict[str, str], str]:
    """Return a definition a name, and the names that spell ``table``.

    A run of ``run`` answers used ``least`` times has a name, defined by its
    two halves; the others are spelled by their halves in place, and so on down.
    """
    defined, (spelled,) = named_runs_apart((table,), run, names, least)
    return defined, spelled


def named_runs_apart(
    parts: tuple[str, ...], run: int, names: str, least: int
) -> tuple[dict[str, str], list[str]]:
    """As :func:`named_runs`, one spelling a part: no run crosses a part's end."""
    by_part = [
        [part[at : at + run] for at in range(0, len(part), run)] for part in parts
    ]
    uses = Counter(row for runs in by_part for row in runs)
    often: list[str] = []
    for size in range(run, 1, -1):
        for row in [row for row in uses if len(row) == size]:
            named = uses[row] >= least
            often += [row] * named
            for half in (row[: size // 2], row[size // 2 :]):
                uses[half] += 1 if named else uses[row]
    # The short runs first, as the names may run out.
    given = dict(zip(reversed(often), names, strict=False))

    def halves(row: str) -> str:
        return spelled(row[: len(row) // 2]) + spelled(row[len(row) // 2 :])

    def spelled(row: str) -> str:
        return row if len(row) == 1 else given.get(row) or halves(row)

    defined = {name: halves(row) for row, name in given.items()}
    return defined, ["".join(map(spelled, runs)) for runs in by_part]
