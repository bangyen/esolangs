"""Every block count answers, and the shipped one is the shortest."""

import random

import pytest

import esolangs
from esolangs.languages.nybbleist import generator


@pytest.mark.parametrize("ignored", [(), (0,), (3,), (9,), (0, 4, 8)])
def test_every_jump_width_answers(
    monkeypatch: pytest.MonkeyPatch, ignored: tuple[int, ...]
) -> None:
    """Jumps of up to eight inputs, one and two label digits, agree with the table."""
    n = 10
    rng = random.Random(n)
    used = [i for i in range(n) if i not in ignored]
    core = "0001" + "".join(rng.choice("01") for _ in range((1 << len(used)) - 4))
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    best = generator.lookup_length(len(used))
    rows = {0, (1 << n) - 1, *rng.sample(range(1 << n), 24)}
    for jump in range(len(used) - 1):
        monkeypatch.setattr(generator, "jump_width", lambda _, jump=jump: jump)
        source = generator._lookup(core, used, n)
        size = len(source) - 4 * len(ignored)
        assert size == generator._length(len(used), jump) >= best
        program = esolangs.prepare("Nybbleist", source)
        for row in rows:
            assert program.run(stdin=f"{row:0{n}b}").unwrap().output == table[row]
