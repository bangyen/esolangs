"""The walk: a small machine's moves stand once, and every input scans them."""

import random

from esolangs.generation.machine import Machine
from esolangs.languages.refractran.interpreter import run
from esolangs.languages.refractran.walk import walked
from esolangs.runtime.io import ScriptedIO


def test_walks_any_machine_in_any_order() -> None:
    """Merges, stays and unread inputs, up to twenty states."""
    rng = random.Random(1847)
    for states in range(2, 21):
        zero, one = (
            tuple(rng.randrange(states) for _ in range(states)) for _ in range(2)
        )
        answers = tuple(rng.random() < 0.5 for _ in range(states))
        found = Machine((zero, one), answers, rng.randrange(states))
        n = rng.randint(3, 9)
        order = rng.sample(range(n), rng.randint(2, n))
        layout = walked(found, order, n)
        for _ in range(8):
            bits = [rng.randrange(2) for _ in range(n)]
            state = found.start
            for i in order:
                state = (zero, one)[bits[i]][state]
            source = layout.source
            for (start, end), bit in reversed(
                list(zip(layout.spans, bits, strict=True))
            ):
                source = f"{source[:start]}{bit}{source[end:]}"
            io = ScriptedIO("")
            run(source, io)
            assert io.getvalue()[-1] == str(int(answers[state])), (states, bits)
