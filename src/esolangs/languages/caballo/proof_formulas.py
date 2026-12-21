"""Source terms: a program's exact worst, rows in lockstep; U the size ceiling."""

from esolangs.languages.caballo.generator import _PAIR
from esolangs.languages.caballo.shared import shared_bounds


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: the program's exact worst steps over every row."""
    return {"E": shared_bounds(program, n)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the program's exact peak written bits over every row."""
    return {"W": shared_bounds(program, n)[1]}


def size_terms(n: int, _: str) -> dict[str, int]:
    """U: floor(max (18 paired + lookup) / 19) over every all-essential table.

    The shipped program is at most min(paired, lookup) <= (18P + L)/19.  On
    such tables paired_lookup is its walk plus 16n - 9 and lookup its walk
    plus 16n - 7; both walks are sums over the table's pairs of rows, so a
    reverse DP over the pairs (state: the pair, and whether the last change
    and the last run are behind it, which price their ``d`` runs) maximizes
    the weighted sum exactly.  The weight 18/19 balances the paired cycle
    10011100 (27/8 a row paired, 26/8 lookup) against 100 (10/3 and 4):
    every cycle averages at most 64/19 a row, so U is 64T/19 + 16n - 13 to
    within a character (n <= 20), under 27T/8 + 16n - 14 from n = 8.
    """
    pairs = ((0, 0), (0, 1), (1, 0), (1, 1))
    front = {(pair, False, False): 0 for pair in pairs}
    for j in range((1 << (n - 1)) - 1, -1, -1):
        new: dict[tuple[tuple[int, int], bool, bool], int] = {}
        for (right, changed, ran), value in front.items():
            for left in ((0, 0),) if j == 0 else pairs:
                paired, last_change = 0, changed
                if left != right:
                    move = (right[0] - left[0], right[1] - left[1])
                    paired = len(_PAIR[move]) + 3
                    if not changed:
                        paired, last_change = paired + j, True
                runs, last_run = 0, ran
                for index, bit, before in (
                    (2 * j + 1, right[1], right[0]),
                    (2 * j, right[0], left[1]),
                ):
                    if bit != before:
                        runs += (1 if bit else 2) + 3
                        if not last_run:
                            runs, last_run = runs + index, True
                key = (left, last_change, last_run)
                new[key] = max(new.get(key, -1), value + 18 * paired + runs)
        front = new
    walks = max(value for (_, changed, ran), value in front.items() if changed and ran)
    # Each walk drops the last step's "(+)": paired 16n - 12, lookup 16n - 10.
    return {"U": (walks + 18 * (16 * n - 12) + 16 * n - 10) // 19}
