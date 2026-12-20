"""Execution and workspace of the generated tree and list."""

from collections import defaultdict

from esolangs.generation.reachable import worst_run
from esolangs.languages.bruijndejx.interpreter import (
    _PRIM,
    _advance,
    _Machine,
    _parse,
)
from esolangs.runtime.io import ScriptedIO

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
        # Each read's first two choices are feasible; the third is for EOF.
        # Arguments past the primitive's own stay for its continuation.
        taken, rest = [], args
        for _ in range(3 if operation == "?" else 1):
            next_term, next_env, rest = cells[rest]
            taken.append((next_term, next_env))
        for next_term, next_env in taken[:2]:
            pending.append(((next_term, next_env, rest), peak))
    return {"P": maximum}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: a listed program's most transitions over every row, else zero.

    Rows that reach the same machine state at a read run alike from there.
    """
    if "[[0]]" not in program:
        return {"K": 0}
    steps, _ = worst_run(
        lambda bits: _Machine(program, ScriptedIO("".join(map(str, bits)))),
        lambda machine: machine.io.progress(),
        lambda _: 0,
        n,
    )
    return {"K": steps}
