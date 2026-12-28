"""Packed and looped lookup selection and ignored inputs."""

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.bleh.generator import bleh
from esolangs.languages.bleh.interpreter import _Machine, _prepare_source
from esolangs.languages.bleh.packed import block_bits, looped, packed
from esolangs.languages.bleh.tests.witnesses import workspace_witness
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import measure_run


@pytest.mark.parametrize("n", [5, 6, 10, 12])
def test_packed_rows(n: int) -> None:
    table = workspace_witness(n)
    source = bleh(table)
    per = 7 if "[1,1," in source else 6
    lookup = packed(table, n, per=per)
    assert source in (lookup, looped(table, n, per=per))
    assert lookup is not None
    image = _prepare_source(lookup)
    k = block_bits(n)
    # A seventh answer's character is two bytes, its lead dropped.
    joined = (16 if per == 6 else 24) * -(-(1 << k) // per) + 6
    for row in range(1 << n) if n <= 6 else (0, 1, len(table) // 3, len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        steps, _written = measure_run(
            _Machine(image, io), limit=16 * n + (2 << k) + joined
        )
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
    if per == 6:
        assert steps == 12 * n + (2 << k) + joined
    else:
        assert steps <= 12 * n + (2 << k) + joined


@pytest.mark.parametrize("per", [6, 7])
@pytest.mark.parametrize("n", [5, 6, 10])
def test_looped_rows(n: int, per: int) -> None:
    """One pass an input: linear in n plus the literal's bits."""
    table = workspace_witness(n)
    source = looped(table, n, per=per)
    assert source is not None
    image = _prepare_source(source)
    k = block_bits(n)
    joined = (16 if per == 6 else 24) * -(-(1 << k) // per) + 6
    for row in range(1 << n) if n <= 6 else (0, 1, len(table) // 3, len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        measure_run(_Machine(image, io), limit=30 * n + (10 << k) + joined)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")


@pytest.mark.slow
def test_every_seven_answer_character_is_read_back() -> None:
    """The 128 values include the backslash, escaped, DEL, written ``?``, and ``ÿ``."""
    table = "".join(f"{value:07b}" for value in range(128)).ljust(1024, "0")
    source = packed(table, 10, per=7)
    assert source is not None
    assert "\\\\" in source
    assert "\x7f" not in source
    assert "ÿ" in source
    image = _prepare_source(source)
    for row in range(1024):
        io = ReadFirstIO(f"{row:010b}", expected=10)
        measure_run(_Machine(image, io), limit=9999)
        assert io.getvalue() == table[row]


@pytest.mark.medium
def test_every_byte_of_a_literal_is_read_back() -> None:
    """The 64 values include the backslash, escaped, and DEL, written ``?``."""
    table = "".join(f"{value:06b}" for value in range(64)).ljust(512, "0")
    source = packed(table, 9)
    assert source is not None
    assert "\\\\" in source
    assert "\x7f" not in source
    image = _prepare_source(source)
    for row in range(512):
        io = ReadFirstIO(f"{row:09b}", expected=9)
        measure_run(_Machine(image, io), limit=9999)
        assert io.getvalue() == table[row]


def test_packed_validates_every_input() -> None:
    n = 6
    table = workspace_witness(n)
    for source in (bleh(table), looped(table, n)):
        assert source is not None
        _halts_on_bad_inputs(source, n)


def _halts_on_bad_inputs(source: str, n: int) -> None:
    image = _prepare_source(source)
    for d in range(n):
        for bad in ("", "x"):
            io = ReadFirstIO("1" * d + bad, expected=n)
            with pytest.raises(HaltError, match="no branch of Bleh function u matches"):
                count_steps(_Machine(image, io), 999)
            assert io.getvalue() == ""


@pytest.mark.parametrize("ignored", [(0,), (3,), (7,), (6,), (0, 1, 7), (4, 5, 6)])
def test_ignored_inputs_are_read_in_order(ignored: tuple[int, ...]) -> None:
    n = 8
    keep = [d for d in range(n) if d not in ignored]
    inner = workspace_witness(len(keep))
    rows = [f"{row:08b}" for row in range(1 << n)]
    table = "".join(inner[int("".join(bits[d] for d in keep), 2)] for bits in rows)
    # Inside the literal's span an ignored input leaves the loop out.
    loop = looped(table, n)
    assert (loop is None) == (ignored in {(3,), (6,), (4, 5, 6)})
    for source in filter(None, (packed(table, n), loop, bleh(table))):
        image = _prepare_source(source)
        for row in (0, 85, 170, 255):
            io = ReadFirstIO(f"{row:08b}!", expected=n)
            _steps, _written = measure_run(_Machine(image, io), limit=1000)
            assert io.getvalue() == table[row]
            assert io.input_char() == ord("!")
        for d in ignored:
            for bad in ("", "x"):
                io = ReadFirstIO("0" * d + bad, expected=n)
                with pytest.raises(HaltError, match="no branch of Bleh function u"):
                    count_steps(_Machine(image, io), 1000)
                assert io.getvalue() == ""
