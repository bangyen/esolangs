"""Tests for the COD Boolean generator's drawing."""

import itertools

import esolangs


def test_water_has_square_corners() -> None:
    """Every cell touching a cod's water, diagonally too, is water or a wave."""
    for table in ("0001", "0110", "01101001", "11010011"):
        rows = esolangs.generate("COD", table).source.split("\n")
        width = max(map(len, rows))
        grid = {
            (r, c): x
            for r, row in enumerate(rows)
            for c, x in enumerate(row.ljust(width))
        }
        water = {at for at, x in grid.items() if x not in " ~"}
        ahead = list(water)
        while ahead:
            r, c = ahead.pop()
            for at in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if grid.get(at, "~") != "~" and at not in water:
                    water.add(at)
                    ahead.append(at)
        for r, c in water:
            for dr, dc in itertools.product((-1, 0, 1), repeat=2):
                at = (r + dr, c + dc)
                assert at in water or grid.get(at, "~") == "~", (table, at)
