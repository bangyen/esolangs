"""Machine checks backing the A Painter Ant uniform-in-n correctness proof."""

from __future__ import annotations

import random
import sys
from pathlib import Path

# Run as a script (not under pytest), the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[5]))

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.projection import SignedSum, input_weights
from esolangs.generation.template import layout_fragments
from esolangs.languages.a_painter_ant.generator import _corridor, a_painter_ant
from esolangs.languages.a_painter_ant.tests.a_painter_ant_trace import run
from esolangs.languages.a_painter_ant.tests.test_boolean_a_painter_ant import (
    _instantiate_apa,
)
from tests.support.witness_tables import row_bits

#: Cost band; see ``__main__.py``.  L4's ladder to n=10 is most of it.
BAND = "by-hand"
COST = 15.0


def bits_of(idx: int, n: int) -> list[int]:
    """Input vector for table index ``idx``, most-significant bit first."""
    return row_bits(idx, n)


def corridor_source(table: str) -> str:
    """The binary-weighted corridor, whose cap on paints starts at six inputs."""
    n = len(table).bit_length() - 1
    weights, kept = input_weights(table, n)
    if len(kept) == 1:
        return a_painter_ant(table)
    parts = _corridor(SignedSum(weights, 0, kept), 1)
    assert parts is not None
    return layout_fragments(parts).source


def expected_grid(table: str) -> dict[tuple[int, int], int]:
    """The white cells the head is meant to paint: walls, corridor, one-answers."""
    table = input_weights(table, len(table).bit_length() - 1)[1]
    if len(table) == 1:
        return {(0, 0): 1}
    # From Q: walls at (0,1) and (0,-2), the corridor westward from (-1,-1).
    end = len(table) - 1
    grid = {(0, 1): 1, (0, -2): 1}
    grid.update({(x - end - 1, -1): 1 for x in range(end + 1)})
    grid.update({(x - end - 1, 0): 1 for x in range(end + 1) if table[x] == "1"})
    return grid


def ladder(n: int, rng: random.Random, extra: int = 6) -> list[str]:
    """Shaped tables at arity ``n`` plus ``extra`` random ones."""
    size = 1 << n
    tables = [
        "0" * size,
        "1" * size,
        "1" + "0" * (size - 1),
        "0" * (size - 1) + "1",
        "".join(str((i).bit_count() % 2) for i in range(size)),
        "01" * (size // 2),
        "10" * (size // 2),
    ]
    tables.extend("".join(rng.choice("01") for _ in range(size)) for _ in range(extra))
    return tables


def check_l1(max_n: int = 64) -> list[str]:
    """Partial indices stay in the table."""
    for n in range(1, max_n + 1):
        top = (1 << n) - 1
        partial = 0
        for i in range(n):
            partial += 1 << (n - 1 - i)
            assert 0 <= partial <= top, (n, i)
        assert partial == top, n
    return [f"  n=1..{max_n}: every partial index stays within the table"]


def check_l2(max_n: int = 10) -> list[str]:
    """The head paints exactly the walls, corridor and answers, then rests west."""
    rng = random.Random(7)
    lines = []
    for n in range(1, max_n + 1):
        tables = (
            [format(v, f"0{1 << n}b") for v in range(1 << (1 << n))]
            if n <= 3
            else ladder(n, rng)
        )
        for table in tables:
            template = corridor_source(table)
            head = template[: template.index(TEMPLATE_CHAR)]
            outcome = run(head, 1)
            white = {cell for cell, colour in outcome.grid.items() if colour == 1}
            assert white == set(expected_grid(table)), (n, table)
            kept = len(input_weights(table, n)[1])
            origin = (0, 0) if kept == 1 else (-kept, -1)
            assert outcome.position == origin, (n, table)
        lines.append(f"  n={n}: {len(tables)} tables, head exact")
    return lines


def check_l3(max_w: int = 10) -> list[str]:
    """A zero's walk collapses to nothing; a one's is its exact length."""
    size = 1 << max_w
    template = corridor_source("1" * (size - 1) + "0")
    head = template[: template.index(TEMPLATE_CHAR)]
    # The build ends at the corridor's west end, the origin of every walk.
    base, row = run(head, 1).position
    for w in (1 << k for k in range(max_w)):
        for bit, spelled in ((0, "n"), (1, "N")):
            outcome = run(head + spelled + "E" * w + "SN", 1)
            assert outcome.position == (base + (w if bit else 0), row), (w, bit)
    return [f"  w=1..{size // 2}: zero walks collapse, one walks measure exactly"]


def phases(template: str) -> list[str]:
    """Name each template position: ``head``, ``run``, ``walk``, ``ret``, ``read``."""
    if template.startswith("PnS"):
        n = template.count(TEMPLATE_CHAR)
        suffix = template[3 + 2 * n :]
        assert suffix in ("", "p")
        assert template[3 : 3 + 2 * n] == (TEMPLATE_CHAR + "S") * n
        return [
            *["head"] * 3,
            *(name for _ in range(n) for name in ("run", "ret")),
            *(["read"] if suffix else []),
        ]
    out: list[str] = []
    first = template.index(TEMPLATE_CHAR)
    out.extend(["head"] * first)
    rest = template[first:]
    i = 0
    while i < len(rest):
        if rest[i] == TEMPLATE_CHAR:
            out.append("run")
            i += 1
        elif rest[i] == "E":
            out.append("walk")
            i += 1
        elif rest[i : i + 2] == "SN":
            out.extend(["ret", "ret"])
            i += 2
        else:
            # Drop a one onto its answer, part the two, walk to the walls, gather.
            tail = rest[i:]
            assert tail.startswith("Sns"), tail
            assert tail.endswith("SEnEPss"), tail
            assert set(tail[3:-7]) <= {"e"}, tail
            out.extend(["read"] * len(tail))
            i = len(rest)
    assert len(out) == len(template)
    return out


Motif = tuple[int, str, str, int | None, str]


def motifs_of(table: str, idx: int, n: int) -> tuple[set[Motif], bool, bool]:
    """Every motif of passes 1 and 2, the fixed-point verdict, and the answer."""
    template = corridor_source(table)
    names = phases(template)
    program = _instantiate_apa(template, bits_of(idx, n))
    first = run(program, 1)
    second = run(program, 2)
    span = len(program)
    grid: dict[tuple[int, int], int] = {}
    seen: set[Motif] = set()
    for position, step in enumerate(second.steps):
        cycle = position // span + 1
        ahead = grid.get(step.target, 0) if step.target is not None else None
        seen.add((cycle, names[step.index], step.command, ahead, step.action))
        if step.action == "paint_white":
            grid[step.position] = 1
        elif step.action == "paint_black":
            grid[step.position] = 0
    stable = second.grid == first.grid and second.position == first.position
    correct = second.landing_colour() == int(table[idx])
    return seen, stable, correct


def main() -> int:
    rng = random.Random(41)
    print("L1  partial index bounded by the corridor (arithmetic, all n)")
    print("\n".join(check_l1()))
    print("\nL2  head paints exactly the corridor and the answers")
    print("\n".join(check_l2()))
    print("\nL3  magnitude collapse: a blocked walk is a no-op at any length")
    print("\n".join(check_l3()))

    print("\nL4  motif table learned at n<=5, replayed at n=6..10; fixed point; answer")
    learned: set[Motif] = set()
    for n in range(1, 6):
        tables = (
            [format(v, f"0{1 << n}b") for v in range(1 << (1 << n))]
            if n <= 3
            else ladder(n, rng)
        )
        for table in tables:
            for idx in range(1 << n):
                seen, stable, correct = motifs_of(table, idx, n)
                assert stable, (n, table, idx)
                assert correct, (n, table, idx)
                learned |= seen
        print(
            f"  n={n}: {len(tables)} tables x {1 << n} rows, "
            f"motifs so far {len(learned)}"
        )

    for n in range(6, 11):
        size = 1 << n
        tables = ladder(n, rng)
        step = max(1, size // 16)
        unseen: set[Motif] = set()
        total = 0
        for table in tables:
            for idx in [*range(0, size, step), size - 1]:
                total += 1
                seen, stable, correct = motifs_of(table, idx, n)
                assert stable, (n, table, idx)
                assert correct, (n, table, idx)
                unseen |= seen - learned
        print(
            f"  n={n}: {total} programs over {len(tables)} tables, "
            f"unseen motifs {len(unseen)}"
        )
        assert not unseen, sorted(unseen)
    print("\nOK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
