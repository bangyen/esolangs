"""Each Retrograde opcode in both directions and at both tape signs."""

import pytest

from esolangs.languages.retrograde import interpreter as native
from esolangs.languages.retrograde.interpreter import _advance, _Machine, _parse, _State
from esolangs.runtime.io import ScriptedIO
from tests.support.prepared_support import check_image_reuse
from tests.support.vm_support import assert_rejected_output_retry


def check_instruction_semantics(monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs.languages.retrograde.tests.oracle_checks import check_raw_retrograde

    check_raw_retrograde()
    for pointer in (-1, 0, 1):
        for direction in (-1, 1):
            for bit in (0, 1):
                left = bit if pointer == -1 else 0
                right = bit << pointer if pointer >= 0 else 0
                for c in "*<>/\\":
                    state = _State(0, pointer, direction, left, right)
                    after = _advance(state, c, (0,))
                    if c in "<>":
                        assert after.pointer == pointer + direction * (
                            1 if c == ">" else -1
                        )
                        assert after.left == left
                        assert after.right == right
                    else:
                        toggle = (
                            c == "*"
                            or (c == "/" and direction == 1)
                            or (c == "\\" and direction == -1)
                        )
                        mask = after.left if pointer < 0 else after.right >> pointer
                        assert mask & 1 == bit ^ toggle
                    assert after.cursor == direction
                    assert after.direction == direction
    code, pairs, _ = _parse("{*}")
    for cursor in (0, 2):
        for direction in (-1, 1):
            for bit in (0, 1):
                after = _advance(_State(cursor, 0, direction, 0, bit), code, pairs)
                expected_direction = -direction if bit else direction
                assert (
                    after.cursor == (2 - cursor if bit else cursor) + expected_direction
                )
                assert after.direction == expected_direction
                assert after.right == bit
    for source in ("?", "{", "}", "{*}{"):
        with pytest.raises(ValueError, match=r"command|brace"):
            _Machine(source, ScriptedIO())
    vm = _Machine("< * > /", ScriptedIO())
    for _ in range(5):
        vm.step()
    assert vm.halted
    assert vm.memory == [1, 1]
    assert vm.ptr == 0
    assert vm.io.getvalue() == "Tape: 1 [1]\nDirection: forward"

    assert_rejected_output_retry(
        "Retrograde",
        "*",
        "Tape: [1]\nDirection: forward",
        "Tape: [1]\nDirection: forward",
        prefix=1,
        monkeypatch=monkeypatch,
        unchanged_if_unwritten=True,
        following_writes=(),
    )
    check_image_reuse(
        "Retrograde",
        "< * > /",
        native,
        "_parse",
        monkeypatch,
        cases=(("", "Tape: 1 [1]\nDirection: forward"),) * 3,
    )


def test_the_wikis_program_structures() -> None:
    """Each structure entered forward and backward on a 0 and a 1 bit.

    ``A`` toggles the cell to the right, ``B`` the one after; a result is the
    pointer, whether the direction is kept, and the three cells.
    """
    a, b = ">*<", ">>*<<"

    def ends(source: str, way: int, bit: int) -> tuple[int, bool, str]:
        code, pairs, _ = _parse(source)
        state = _State(0 if way > 0 else len(code) - 1, 0, way, 0, bit)
        for _ in range(200):
            if not 0 <= state.cursor < len(code):
                cells = "".join(str(state.right >> k & 1) for k in range(3))
                return state.pointer * way, state.direction == way, cells
            state = _advance(state, code, pairs)
        return 0, True, "loops"

    both_ways = {
        "{*}": [(0, False, "100"), (0, False, "000")],
        "{*{*>*}*}": [(-1, True, "000"), (-1, True, "100")],
        f"*{{{{*{a}}}{{*}}}}": [(0, True, "000"), (0, True, "110")],
        "*{{*>}{*}}": [(0, True, "000"), (0, True, "loops")],
        f"*{{{{*{a}}}{{*{b}}}}}": [(0, True, "001"), (0, True, "110")],
        # A is undone, B stays; the clutch records a reversal in its bit.
        f"{{{a}{{{b}*}}}}*": [(0, True, "001"), (0, True, "101")],
        f"{{/{a}/}}": [(0, True, "010"), (0, True, "110")],
        "{/>{*}</}": [(0, True, "110"), (0, True, "010")],
        "/{*}/": [(0, False, "000"), (0, False, "100")],
    }
    for source, expected in both_ways.items():
        for way in (1, -1):
            assert [ends(source, way, bit) for bit in (0, 1)] == expected, source
    for source, runs in (
        (f"\\{{{{\\}}{{\\{a}}}{{\\}}}}", 1),
        (f"/{{{{/}}{{/{a}}}{{/}}}}", -1),
    ):
        for way in (1, -1):
            cell = int(way == runs)
            expected = [(0, True, f"{bit}{cell}0") for bit in (0, 1)]
            assert [ends(source, way, bit) for bit in (0, 1)] == expected, source
