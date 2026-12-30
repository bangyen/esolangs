"""Inputs are separated, not terminated (docs/limitations.md I/O rules).

A contract writes a byte after the last input only where the page's reader
needs it, and records why in ``language.toml`` ``[stdin_framing] terminator``.
A record is required exactly where a contract has a terminator, so a stale one
fails too. Each language's own tests pin the forced case.
"""

import tomllib
from pathlib import Path

import pytest

import esolangs
from esolangs.registry import LANGUAGES

PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"


def _record(name: str) -> str | None:
    path = PACKAGES / LANGUAGES[name].id / "language.toml"
    if not path.exists():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    value = data.get("stdin_framing", {}).get("terminator")
    assert value is None or (isinstance(value, str) and value.strip()), name
    return value


@pytest.mark.parametrize("name", esolangs.list_languages())
def test_a_terminator_is_recorded_exactly_where_a_contract_writes_one(name) -> None:
    contract = LANGUAGES[name].contract
    terminator = getattr(contract, "terminator", "") if contract else ""
    assert bool(terminator) == bool(_record(name)), name


def test_a_terminator_lands_after_the_last_input_only() -> None:
    """Positive control: some language has one, and it ends the stdin once."""
    framed = [n for n in esolangs.list_languages() if _record(n)]
    assert framed
    for name in framed:
        terminator = LANGUAGES[name].contract.terminator
        stdin = esolangs.encode_inputs(name, [1, 0, 1])
        assert stdin.endswith(terminator), name
        assert not stdin[: -len(terminator)].endswith(terminator), name
