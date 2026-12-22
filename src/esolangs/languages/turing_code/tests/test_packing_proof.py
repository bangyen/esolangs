"""Block naming in the packed dictionary."""

from esolangs.languages.turing_code.generator import _Blocks, _program


def test_late_frequent_block_gets_a_one_digit_name() -> None:
    blocks = _Blocks()
    pairs = [blocks.join(a, b) for a in (0, 1) for b in (0, 1)]
    alphabet = [blocks.join(a, b) for a in pairs for b in pairs]
    cells = alphabet + [alphabet[-1]] * 16
    text, rules, encounter_size = _program(blocks, cells, 2, skips=False)
    names = [int(name) for name in text.rstrip(",").split(",")]
    assert names[-1] == names[15] == 2
    assert encounter_size - len(text) - len(rules) == 16
