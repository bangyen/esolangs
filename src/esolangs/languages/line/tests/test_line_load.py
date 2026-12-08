"""Line loading: the scale check and loop-back linking against brute-force oracles."""

import hashlib
import json
import random
from itertools import pairwise

import pytest

import esolangs
from esolangs.languages.line.interpreter import simulate
from esolangs.languages.line.interpreter.extract import (
    OpCall,
    _blocks_uniform,
    normalize_scale,
)
from esolangs.languages.line.interpreter.lattice import Vertex
from esolangs.languages.line.interpreter.mask import Mask
from scripts import benchmark
from scripts.source_units import source_units


def _uniform_oracle(rows: list[int], k: int) -> bool:
    """Every k x k block, partial ones included, is all ink or all blank."""
    width = max(rows, default=0).bit_length()
    for y0 in range(0, len(rows), k):
        for x0 in range(0, width, k):
            cells = {
                rows[y] >> x & 1 if y < len(rows) else 0
                for y in range(y0, y0 + k)
                for x in range(x0, x0 + k)
            }
            if len(cells) > 1:
                return False
    return True


def _upscaled(rng: random.Random, k: int) -> list[int]:
    """A nearest-neighbour k-times enlargement, so most cases are uniform."""
    rows = []
    for _ in range(rng.randint(0, 3)):
        small = rng.getrandbits(rng.randint(1, 4))
        wide = sum(((1 << k) - 1) << (x * k) for x in range(4) if small >> x & 1)
        rows += [wide] * k
    return rows


def _check_blocks_uniform() -> None:
    rng = random.Random(1847)
    uniform = 0
    for _ in range(3000):
        k = rng.randint(1, 4)
        rows = _upscaled(rng, k)
        if rng.random() < 0.5:
            rows = [
                rng.getrandbits(rng.randint(1, 10)) for _ in range(rng.randint(0, 7))
            ]
        elif rows and rng.random() < 0.5:
            rows[rng.randrange(len(rows))] ^= 1 << rng.randrange(18)
        expected = _uniform_oracle(rows, k)
        assert _blocks_uniform(rows, k) == expected, (rows, k)
        uniform += expected
    assert 600 < uniform < 2400  # both answers are exercised


def _merge_oracle(
    strokes: list[tuple[simulate._Compiled, list[Vertex], list[OpCall]]],
    point: tuple[int, int],
    exclude: simulate._Compiled,
) -> tuple[simulate._Compiled, int] | None:
    """Scan every stroke in order: its final vertex, then its legs' interiors."""
    py, px = point
    for target, vertices, ops in strokes:
        if target is exclude:
            continue
        if (vertices[-1].y, vertices[-1].x) == point:
            return target, len(ops)
        for i, (v0, v1) in enumerate(pairwise(vertices)):
            dy, dx, oy, ox = v1.y - v0.y, v1.x - v0.x, py - v0.y, px - v0.x
            if dy * ox == dx * oy and 0 < oy * dy + ox * dx < dy * dy + dx * dx:
                return target, next(
                    (at for at, call in enumerate(ops) if call.index > i), len(ops)
                )
    return None


def _check_find_merge() -> None:
    """First match in stroke order, final vertex before legs, interiors only."""
    rng = random.Random(1847)
    steps = [(0, 1), (1, 0), (1, 1), (1, -1), (0, -1), (-1, 0), (-1, -1), (-1, 1)]
    found = 0
    for _ in range(300):
        compiler = simulate._TreeCompiler(1)
        for _ in range(rng.randint(1, 6)):
            y, x = rng.randint(-4, 4), rng.randint(-4, 4)
            vertices = [Vertex(y, x, None)]
            for _ in range(rng.randint(1, 4)):
                dy, dx = rng.choice(steps)
                length = rng.randint(0, 3)
                y, x = y + dy * length, x + dx * length
                vertices.append(Vertex(y, x, None))
            ops = [OpCall("+", 1, rng.randrange(len(vertices)))]
            compiled = simulate._Compiled(ops, (y, x), None, None, positions=((y, x),))
            compiler.strokes.append((compiled, vertices, ops))
        targets = [stroke[0] for stroke in compiler.strokes]
        for _ in range(20):
            # Near a drawn vertex, so vertex, interior and miss cases all occur.
            near = rng.choice(rng.choice(compiler.strokes)[1])
            dy, dx = rng.choice(steps)
            reach = rng.randint(0, 2)
            point = near.y + dy * reach, near.x + dx * reach
            exclude = rng.choice(targets)
            expected = _merge_oracle(compiler.strokes, point, exclude)
            got = compiler.find_merge(point, exclude=exclude)
            same = (got is None and expected is None) or (
                got is not None
                and expected is not None
                and got[0] is expected[0]
                and got[1] == expected[1]
            )
            assert same, (point, got, expected)
            found += expected is not None
    assert 600 < found < 5400, found  # matches and misses both occur


def _check_grey_measures() -> None:
    """The benchmark skips the RGB view without changing digest or units."""
    image = esolangs.generate("Line", "0110").source
    assert isinstance(image, esolangs.Raster)
    assert image._grey_rows() is not None
    assert source_units(image) == sum(map(len, image.rows))
    rgb = json.dumps(image.rows, separators=(",", ":")).encode()
    assert benchmark.artifact_hash(image) == hashlib.sha256(b"rgb\0" + rgb).hexdigest()


@pytest.mark.medium
def test_line_loading_matches_its_oracles_within_its_band() -> None:
    """Brute-force oracles agree, and loading tracks the image area.

    The n=9 row took 9.9 s before the whole-row scale check and the merge
    index (a per-block scale check and a leaves x legs merge scan), past the
    5 s medium band; it now takes about 1 s.
    """
    _check_blocks_uniform()
    with pytest.raises(ValueError, match="uniform"):
        normalize_scale(Mask(3, 2, [3, 3, 3]), 2)
    blank = Mask(3, 3)
    assert normalize_scale(blank, 2) is blank
    # A partly blank group is still uniform; a scale past the height needs
    # no block masks, however large.
    assert normalize_scale(Mask(3, 2, [3, 3, 0]), 2).rows == [1, 0]
    assert not _blocks_uniform([1], 10**5000)
    _check_find_merge()
    _check_grey_measures()
    rng = random.Random(1847)
    table = "".join(rng.choice("01") for _ in range(512))
    invocation = esolangs.generate("Line", table).bind([1] * 9)
    outcome = esolangs.run("Line", invocation.program, stdin=invocation.stdin)
    assert outcome.unwrap().output == table[-1]
