"""Tests for the Combientièm interpreter: one test per stated rule."""

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.combientiem.interpreter import run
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


@pytest.mark.parametrize("nodes", [5, 9, 32])
def test_name_limited_witness(nodes: int, monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs import Language
    from esolangs.languages.combientiem import proof_formulas
    from esolangs.languages.combientiem.interpreter import _Machine
    from esolangs.languages.combientiem.tests.resource_witnesses import resource_tables
    from scripts.benchmark import WrittenState

    # A reduced budget exercises partial layers and a path shorter than n.
    monkeypatch.setattr(proof_formulas, "_name_capacity", lambda: nodes)
    n = 8
    depth = min(n, nodes)
    stride = 1 << (n - depth)
    (table,) = resource_tables(n)
    row = next(
        i for i in range(0, len(table), 2 * stride) if table[i] != table[i + stride]
    )
    language = Language("Combientièm")
    template = language.generate(table)
    source = language.instantiate(template, list(map(int, f"{row:08b}"))).source
    io = ScriptedIO()
    machine = _Machine(source, io)
    written = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
        written.sample(machine.workspace_snapshot())
    assert io.getvalue() == table[row]
    assert len(source) == 8 * nodes + n + 39
    # Attained at 5 and 9 nodes; 32 takes a b input and falls two short.
    assert steps <= 7 * nodes + 12 * depth + 3 * n + 49
    assert (
        written.bits == 8 * (13 * nodes + n + 62) + (2 * (nodes + 15)).bit_length() + 2
    )
