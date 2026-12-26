"""Every block count and tally answers, with entries of one answer and of four."""

import random

import pytest

import esolangs
from esolangs.languages.nybbleist import generator


@pytest.mark.parametrize("ignored", [(), (0,), (3,), (7,), (0, 4, 6)])
@pytest.mark.parametrize("answers", [1, 4])
def test_every_jump_width_answers(ignored: tuple[int, ...], answers: int) -> None:
    n, packed = 8, answers == 4
    rng = random.Random(n)
    used = [i for i in range(n) if i not in ignored]
    core = "0001" + "".join(rng.choice("01") for _ in range((1 << len(used)) - 4))
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    rows = {0, (1 << n) - 1, *rng.sample(range(1 << n), 24)}
    for jump in generator._JUMPS:
        if jump + 2 * packed > len(used):
            continue
        for tallied in range(len(used) - jump - 2 * packed + 1):
            source = generator._lookup(core, used, n, jump, tallied, packed=packed)
            program = esolangs.prepare("Nybbleist", source)
            for row in rows:
                output = program.run(stdin=f"{row:0{n}b}").unwrap().output
                assert output == table[row], (jump, tallied, row)
