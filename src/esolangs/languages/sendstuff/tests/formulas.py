"""Size bounds for the ranked-name diagram and the one-constant program."""

from esolangs.languages.sendstuff._constant import constant_table
from esolangs.languages.sendstuff.generator import _MACROS


def _chars(n: int, _: str) -> int:
    """The shorter layout's worst case, both raced from seven inputs.

    The constant is the program's only part that depends on the table: five
    digits per 16 rows, all there when the last word is 10000 or more.
    """
    if n < 7:
        return _diagram_chars(n)
    blank = len(constant_table("0" * (1 << n), n, list(range(n)))) - 1
    return min(_diagram_chars(n), blank + (5 << n) // 16)


def _diagram_chars(n: int) -> int:
    """Bound the diagram by its widest layers and its ranked name widths.

    Depth d holds at most min(2^d, 2^(2^(n-d))) nodes (I in all, the root
    anonymous), each at most 9 characters besides its names: ``|``, ``(``,
    ``!y `` or ``Input>``, ``!z `` and ``)``.  The two leaves add
    ``Constant 4x>(Output)`` and framing, 23 each.  A name occurs once at
    its definition and once a reference, two a node above less one a skip
    node: a depth holding all of its functions holds those skipping the next
    input.  The 64 most-referenced names take one character, the next 64^2
    two; the N - 64 least-referenced occur most often when every depth
    spreads its references evenly.  A node fewer saves 12 characters and
    its spilled name, more than it can shift to the other names, so the
    widest layers are the worst.  Constant and last-input readers are at
    most 8n+30.  n = 1 is 38 by exhaustion.
    """
    if n == 1:
        return 38
    widths = [min(1 << d, 1 << (1 << (n - d))) for d in range(n)]
    uses: list[int] = []
    for d, (width, below) in enumerate(zip(widths, [*widths[1:], 2], strict=True)):
        # A depth holding every function of its n - d inputs holds the
        # 2^(2^(n-d-1)) that skip the next input, ``Input>`` with one reference.
        skips = 1 << (1 << (n - d - 1)) if (1 << (n - d)) <= d else 0
        each, more = divmod(2 * width - skips, below)
        uses += [1 + each] * (below - more) + [2 + each] * more
    uses.sort()
    spilled = sum(
        sum(uses[: max(0, len(uses) - cut)])
        for cut in (0, 64, 64 + 64**2, 64 + 64**2 + 64**3)
    )
    return len(_MACROS) + 46 + 9 * sum(widths) + spilled
