"""Size and workspace of the generated decision tree."""

from collections import defaultdict
from itertools import pairwise

from esolangs.languages.bruijndejx.generator import _name_length
from esolangs.languages.bruijndejx.interpreter import _PRIM, _advance, _parse

type _Triple = tuple[int, int, int]


def _dominates(left: _Triple, right: _Triple) -> bool:
    return all(a >= b for a, b in zip(left, right, strict=True))


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Sum component peaks along the most expensive reachable path."""
    image = _parse(program)
    cells: list[_Triple] = [(0, 0, 0)]
    interned: dict[_Triple, int] = {}
    widths = [0]

    def intern(cell: int | _Triple) -> int:
        if isinstance(cell, int):
            return cell
        index = interned.get(cell)
        if index is None:
            index = interned[cell] = len(cells)
            cells.append(cell)
            term, env, rest = cell
            widths.append(max(1, term.bit_length()) + widths[env] + widths[rest])
        return index

    pending: list[tuple[_Triple, _Triple]] = [((image.entry, 0, 0), (0, 0, 0))]
    reached: dict[_Triple, list[_Triple]] = defaultdict(list)
    maximum = 0
    while pending:
        state, (term_peak, env_peak, args_peak) = pending.pop()
        term, env, args = state
        peak = (
            max(term_peak, max(1, term.bit_length()) + 1),
            max(env_peak, widths[env]),
            max(args_peak, widths[args]),
        )
        # Equal continuations have the same futures. Keep only peaks that
        # can improve a future sum along at least one path.
        labels = reached[state]
        if any(_dominates(old, peak) for old in labels):
            continue
        labels[:] = [old for old in labels if not _dominates(peak, old)]
        labels.append(peak)
        if image.kind[term] != _PRIM:
            next_term, next_env, next_args = _advance(state, image, cells.__getitem__)
            pending.append(((next_term, intern(next_env), intern(next_args)), peak))
            continue
        operation = image.left[term]
        if operation == "*":
            maximum = max(maximum, sum(peak))
            continue
        # The generator reads once per level. Each choice is feasible,
        # and the third argument to ? is used only at EOF.
        for _ in range(2 if operation == "?" else 1):
            next_term, next_env, args = cells[args]
            pending.append(((next_term, next_env, 0), peak))
    return {"P": maximum}


def size_terms(n: int, _: str) -> dict[str, int]:
    """Price shared declarations against the number of distinct child edges."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        positions = 1 << (n - height)
        caps.append(min(positions, masks))
        masks = min(positions, masks * masks)
    issued = 0
    widths = []
    for children, parents in pairwise(caps):
        issued += min(children, parents)
        widths.append(_name_length(issued - 1))

    # With c children, p parents and s shared names, named edges number
    # at most 2p-c+s. Each costs w+1, each declaration w+2. Substituting
    # s <= p-|p-c| leaves (4w+5)p-(w+1)c-(2w+3)|p-c|.
    # Sum this over count thresholds: p, c become bits and |p-c| counts
    # thresholds where the bits differ. Maximize at each threshold.
    total = 46  # Both headers and six three-char leaves across all two-row bodies.
    previous = 0
    for threshold in sorted(set(caps)):
        absent = 0
        present = 2 if caps[0] >= threshold else None
        for cap, width in zip(caps[1:], widths, strict=True):
            same = 3 * width + 4
            take = absent + 2 * (width + 1)
            if present is not None:
                take = max(take, present + same)
                absent = max(absent, present - same)
            present = take + 2 if cap >= threshold else None
        best = absent if present is None else max(absent, present)
        total += (threshold - previous) * best
        previous = threshold
    return {"S": min(total, 5 * (1 << n) + 23)}
