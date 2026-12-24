"""Tests for the Combientièm interpreter: one test per stated rule."""

from random import Random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.combientiem import generator
from esolangs.languages.combientiem.interpreter import run
from esolangs.languages.combientiem.lookup import lookup
from esolangs.runtime.io import ScriptedIO


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_n_defines_and_d_ends_the_definition() -> None:
    # Undefined characters do nothing in Interp mode and are appended in Comp.
    assert _out("zNxhiD") == "hi"


def test_a_defined_character_prepends_its_string() -> None:
    # x expands to "NyQD", which then defines y.
    assert _out("NxNyQLDDx") == "Q"


def test_n_empties_the_entry_it_points_at() -> None:
    assert _out("NxabDNxcD") == "c"


def test_l_appends_the_next_character_literally() -> None:
    assert _out("NxLDLLD") == "DL"


def test_r_resumes_compiling_the_current_definition() -> None:
    assert _out("NxabDRcD") == "abc"


def test_m_defines_compilation_semantics() -> None:
    # (y, Comp) = "Z": inside a definition y sets Interp, prepends R then Z.
    # Z does nothing in Interp mode, R resumes compiling, and D ends it.
    assert _out("MyZDNxpyqD") == "pq"


def test_whitespace_is_appended_like_any_character() -> None:
    assert _out("Nx a\nD") == " a\n"


def test_the_initial_pointer_is_an_empty_entry() -> None:
    assert _out("abc") == ""


@pytest.mark.parametrize("code", ["N", "NxL", "M"])
def test_removing_from_an_empty_continuation_halts(code: str) -> None:
    with pytest.raises(HaltError):
        run(code, ScriptedIO())


@pytest.mark.parametrize("k", [1, 2, 3])
@pytest.mark.parametrize("width", [0, 17])
def test_stored_table_answers_every_row(k: int, width: int) -> None:
    """Idle inputs, constant blocks and line breaks inside the table."""
    rng = Random(1847)
    idle = "".join(rng.choice("01") for _ in range(64))
    tables = [idle * 2, "0" * 60 + "0110" + idle, "01" * 64]
    tables.append("".join(idle[r & 31] for r in range(128)))
    for table in tables:
        names = iter(generator._names(generator._TABLE_NAMES))
        units = lookup(table, k, generator._INPUT, names)
        template = generator._layout(units, table=True, width=width).source
        assert template.count("$") == 7
        if width:
            assert max(map(len, template.split("\n"))) <= width
        got = ""
        for row in range(128):
            source = template
            for bit in f"{row:07b}":
                source = source.replace("$", "ab"[int(bit)], 1)
            got += _out(source)
        assert got == table


def test_stored_table_takes_over_by_length(monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs.languages.combientiem.tests.resource_witnesses import every_block

    # At n=6 a machine of 63 states is shorter still.
    monkeypatch.setattr(generator, "_walked", lambda *_, **__: None)
    for n, size in ((6, 32), (8, 128), (9, 128), (12, 1024), (15, 4096)):
        k = 1 if n <= 8 else 2 if n <= 14 else 3
        units, stored = generator._units(every_block(n, max(k, 2)))
        assert stored
        fixed = {1: 75, 2: 203, 3: 2923}[k]
        assert generator._size(units) == size + 19 * n + fixed
