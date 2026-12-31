"""The walk: one loop over a state machine, forced on tables it need not win."""

import random

import pytest

from esolangs.generation.machine import Machine
from esolangs.languages.slow_acv_mammalian._walk import walk
from esolangs.languages.slow_acv_mammalian.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _machine(states: int, rng: random.Random) -> Machine:
    zero, one = (tuple(rng.randrange(states) for _ in range(states)) for _ in range(2))
    answers = (True, False, *(rng.random() < 0.5 for _ in range(states - 2)))
    return Machine((zero, one), answers, rng.randrange(states))


@pytest.mark.medium
@pytest.mark.parametrize("resume", ["at", "after"])
def test_walks_any_small_machine(resume: str) -> None:
    """Every state count that fits, with ignored inputs before and after.

    One program answers under both readings of LEAPFROG.
    """
    rng = random.Random(1847)
    for states in range(2, 11):
        found = _machine(states, rng)
        for n, early, late in ((3, 2, 1), (7, 0, 0), (12, 0, 2)):
            source = walk(found, n, early, late)
            assert source is not None
            for _ in range(4):
                bits = [rng.randrange(2) for _ in range(early + n + late)]
                state = found.start
                for bit in bits[early : early + n]:
                    state = found.moves[bit][state]  # type: ignore[assignment]
                io = ScriptedIO("".join(map(str, bits)))
                run(source, io, resume_after=resume == "after")
                assert io.getvalue() == str(int(bool(found.answers[state])))
                assert io.reads == len(bits)


def test_walk_declines_what_does_not_fit() -> None:
    """Eleven states overrun a slot, and one answer needs no loop."""
    assert walk(_machine(11, random.Random(1)), 8, 0, 0) is None
    one = Machine(((0, 0), (1, 1)), (True, True), 0)
    assert walk(one, 8, 0, 0) is None
