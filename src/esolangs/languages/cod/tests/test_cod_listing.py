"""Programs that halt iff they read a run: docs/proofs/cod-emptiness-undecidable.md."""

from __future__ import annotations

import pytest

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.cod.interpreter import _Machine
from esolangs.languages.cod.tests.cod_listing import checker, listing
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import Machine


def _ends(machine: _Machine, limit: int) -> str:
    try:
        for _ in range(limit):
            if machine.halted:
                return "halt"
            machine.step()
    except (EOFError, HaltError):
        return "failed"
    except ProgramError as error:
        return "met" if "two cods meet" in str(error) else "unsettled"
    return "limit"


#: What every number of a run is a multiple of, large enough for both machines.
SCALE = 331


@pytest.mark.medium
@pytest.mark.parametrize(
    "machine",
    [
        # Up, then down; the second counter's test is of 0.
        [("inc", 0, 1), ("dec", 0, 2, 0)],
        [("dec", 1, 1, 1), ("inc", 0, 2)],
    ],
)
def test_only_a_listed_run_halts(machine: Machine) -> None:
    layout = checker(machine)
    numbers = listing(layout.edges, 1, 20)
    assert len(numbers) > 2
    run = [SCALE * number for number in numbers]
    limit = 110 * sum(run)

    def end(tokens: list[int]) -> str:
        io = ScriptedIO(" ".join(map(str, tokens)))
        return _ends(_Machine(layout.text, io), limit)

    assert end(run) == "halt"
    assert end(run[:-1]) == "failed"
    for at in range(1, len(run)):
        for off in (-2, 2):
            # Two is the least change that leaves a number odd.
            assert end([*run[:at], run[at] + off, *run[at + 1 :]]) == "met"


@pytest.mark.medium
@pytest.mark.parametrize("change", ["none", "cut", "negative", "even", "off"])
def test_only_a_listed_run_runs_forever(change: str) -> None:
    """A run that goes on keeps the cods of the first read alone, which count up."""
    layout = checker([("inc", 0, 1), ("dec", 0, 2, 0)], endless=True)
    run = [SCALE * number for number in listing(layout.edges, 1, 20)]
    tokens = {
        "none": run,
        "cut": run[:-1],
        "negative": [-run[0], *run[1:]],
        "even": [run[0] + 1, *run[1:]],
        "off": [*run[:2], run[2] + 2, *run[3:]],
    }[change]
    machine = _Machine(layout.text, ScriptedIO(" ".join(map(str, tokens))))
    end = _ends(machine, 110 * sum(run))
    if change == "none":
        # Each is in a U three columns wide.
        kept = {layout.marks["kept", n, 0][1] + k for n in (0, 1) for k in range(3)}
        assert end == "limit"
        assert len(machine.state) == 2
        assert all(col in kept and value > 0 for _, col, _, value in machine.state)
    else:
        assert end == {"cut": "failed"}.get(change, "met")
