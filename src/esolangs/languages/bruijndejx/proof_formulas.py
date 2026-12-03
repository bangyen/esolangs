"""Size and workspace of the generated decision tree."""

from collections import defaultdict
from fractions import Fraction
from itertools import pairwise

from esolangs.languages.bruijndejx.generator import _FIRST, _REST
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
    bands = []
    thresholds = set(caps)
    width, capacity = 1, len(_FIRST)
    end = capacity
    for children, parents in pairwise(caps):
        names = min(children, parents)
        short = 0
        cutoffs = []
        while issued + names > end:
            prefix = end - issued
            short += prefix
            # In all C² ordered pairs each name has 2C-1 distinct parents.
            # Omitting a pair removes at most two uses from the short prefix.
            # Beyond its two baseline uses per name, this saves another
            # max(0, 2p-cutoff). Pad the prefix with singleton or absent
            # children if fewer than prefix names are shared.
            cutoff = 2 * children**2 - prefix * (2 * children - 3)
            if cutoff < 2 * parents:
                cutoffs.append(cutoff)
                thresholds.update((cutoff // 2, (cutoff + 1) // 2))
            width += 1
            capacity *= len(_REST)
            end += capacity
        # Every shared name occurs at least twice plus its declaration.
        # The first s names save at least s times the average width deficit
        # over the entire band, even if earlier layers issued fewer names.
        discount = min(Fraction(3 * short, names), Fraction(2 * width + 3))
        limit = children * (children - 1)
        bands.append((width, discount, limit, cutoffs))
        thresholds.add(min(parents, limit))
        issued += names

    # With c children, p parents and s names, at most 2p-c+s edges use
    # names. Above the unequal-pair limit, each further parent loses one
    # edge. Substitute s <= p-|p-c|, then sum over count thresholds where
    # c and p become bits. Each body adds its two-character operator.
    total = Fraction(46)  # Both headers and six leaves in the two-row bodies.
    previous = 0
    for threshold in sorted(thresholds):
        absent = Fraction(0)
        present = Fraction(2) if caps[0] >= threshold else None
        for cap, (width, discount, limit, cutoffs) in zip(caps[1:], bands, strict=True):
            same = 3 * width + 4 - discount
            take = absent + 2 * (width + 1)
            if present is not None:
                take = max(take, present + same)
                absent = max(absent, present - same)
            fold = width + 1 if threshold > limit else 0
            repeated = sum(min(2, max(0, 2 * threshold - cutoff)) for cutoff in cutoffs)
            present = take + 2 - fold - repeated if cap >= threshold else None
        best = absent if present is None else max(absent, present)
        total += (threshold - previous) * best
        previous = threshold
    return {"S": min(int(total), 5 * (1 << n) + 23)}
