"""Hub setup and initial dispatch for the packed Malbolge decoder."""

from collections.abc import Callable

from esolangs.languages.malbolge.interpreter import _advance

from .isa import _ENCODING_PERIOD, _WORDS, _char_for, _known_write
from .packed_layout import (
    _LONG_HUB,
    _ONE_HUB,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _PREFIX_SHADOW,
    _SHORT_HUB,
    _long_hub_cell,
    _one_hub_cell,
    _short_hub_cell,
)
from .route_emitter import _RouteEmitter
from .startup_input import _fold_input

_FIRST_INPUT_LANDING = 86


def _save_suffix_and_readout(code: _RouteEmitter) -> None:
    code.crazy()
    code.crazy(146)
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    code.return_to_rotation_seed()
    code.crazy(132)
    code.jump(134)
    code.jump_walked(65)
    code.jump()
    code.jump()
    code.crazy(231)
    code.jump_walked(236)
    code.crazy(132)
    code.crazy(141)
    code.crazy(146)
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    code.return_to_rotation_seed()
    code.rotate()
    code.rotate()
    code.jump()
    code.jump(_PREFIX_NEIGHBOR, 59)
    code.jump_walked()
    code.jump(120)
    code.crazy()
    code.jump(117)
    code.jump()
    code.rotate()
    code.jump(117)
    code.crazy(130)
    code.jump()
    code.jump_walked()
    code.jump(47)
    code.jump()
    code.crazy()
    code.crazy()
    code.return_to_staged_word()
    code.crazy(201)
    code.return_to_staged_word()
    code.crazy(149)
    code.walk(151)


def _seed_address_rotations(code: _RouteEmitter) -> None:
    """Set the rotation seed before the paired rotations at C1959."""
    code.jump()
    code.jump_walked(48)
    code.crazy(133)
    code.crazy(148)
    code.rotate(165)
    code.mix(180, 184)
    code.mix(185, 187)
    code.rotate(194)
    code.rotate(197)
    code.rotate(201)
    code.return_to_staged_word()
    code.rotate()
    code.walk(133)


def _rotate_address_pair(code: _RouteEmitter) -> None:
    for _ in range(3):
        code.rotate(133)
        code.jump()
        code.return_to_rotation_seed()
        code.rotate()


def _apply_residue_mask(code: _RouteEmitter) -> None:
    """Stage the accumulator, negate through all-twos, then reload all-ones."""

    def stage() -> None:
        code.jump()
        code.crazy(203)

    stage()
    code.return_to_staged_word()
    code.rotate(129)
    code.jump(131)
    code.jump_walked()
    code.jump(47)
    stage()
    code.jump(205)
    code.jump_walked()
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.jump_walked(38)


def _fill_hub(code: _RouteEmitter, stop: int, belongs: Callable[[int], bool]) -> None:
    for cell in range(code.pointer, stop):
        if belongs(cell):
            code.crazy(cell)
    code.walk(stop)


def _fill_one_hub(code: _RouteEmitter) -> None:
    """Skip the gaps via reset operands and the primed all-ones cell."""
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump_walked()
    _fill_hub(code, 55, _one_hub_cell)
    code.jump(landing=_PREFIX_RETURN)
    code.jump(landing=60)
    _fill_hub(code, 108, _one_hub_cell)
    code.jump_walked()
    code.jump_walked(93)
    _fill_hub(code, 128, _one_hub_cell)


def _stage_residue_word(code: _RouteEmitter) -> None:
    """Stage the accumulator in D203 and return to the address registers."""
    code.jump_walked(78)
    code.jump()
    code.jump_walked()
    code.jump(83)
    code.crazy(203)
    code.return_to_staged_word()
    code.jump()


def _finish_address_rotations(code: _RouteEmitter) -> None:
    """Continue at C1992 after the paired rotations."""
    code.jump(131)
    code.jump_walked()
    code.jump_walked(48)
    code.rotate()
    code.mix(129, 132)
    code.crazy(146)
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    code.return_to_rotation_seed()
    code.jump()
    code.rotate(165)
    code.rotate(180)
    code.mix(185, 187)
    code.rotate(194)
    code.rotate(197)
    code.rotate()
    code.jump_walked()
    code.jump_walked()
    code.crazy(76)
    code.jump_walked()
    code.rotate(76)
    code.jump_walked(78)
    code.jump()
    code.jump_walked(99)
    code.jump_walked(45)
    code.rotate()
    code.jump_walked()
    code.jump_walked(92)
    code.crazy(76)
    code.jump(82)
    code.jump_walked(71)
    code.jump_walked(108)
    code.jump_walked(92)
    code.rotate(76)
    code.jump_walked()
    code.rotate(76)
    code.jump_walked()
    code.rotate(76)
    _stage_residue_word(code)
    code.rotate(165)
    code.mix(180, 186)
    code.crazy(194)
    code.rotate(197)
    code.rotate()
    code.jump_walked()
    code.jump_walked()
    code.crazy(76)
    code.jump_walked(78)
    code.jump()
    code.jump_walked()
    code.walk(83)


def _stage_address_residues(code: _RouteEmitter) -> None:
    """Stage the next residue mask between the passes at C2177 and C2293."""
    code.jump()
    code.jump(55)
    code.crazy()
    _stage_residue_word(code)
    code.rotate(180)
    code.rotate(185)
    code.mix(186, 197)
    code.rotate()
    code.jump_walked()
    code.jump(94)
    code.crazy(35)
    code.jump_walked(38)
    code.rotate()
    code.jump()
    code.jump(67)
    code.rotate(112)
    code.jump(114)
    code.jump(125)
    code.jump()
    code.jump_walked()
    code.crazy()
    code.jump_walked(38)
    code.rotate()
    code.jump_walked(38)
    code.rotate()
    code.jump()
    code.jump_walked()
    code.jump()
    code.walk(83)


def _reload_residue_mask(code: _RouteEmitter) -> None:
    """Reload the mask between the passes at C2293 and C2325."""
    mask = 35
    code.crazy(mask)
    code.jump()
    code.jump_walked()
    code.jump()
    code.walk(83)


def _prime_pointer(code: _RouteEmitter, cell: int, *returns: tuple[int, int]) -> None:
    """Apply the mask twice with the intervening pointer return."""
    code.crazy(cell)
    for operand, landing in returns:
        code.jump(operand, landing)
    code.crazy(cell)


def _prime_hub_operands(code: _RouteEmitter) -> None:
    """Prime the low pointer cells before the three hub fills."""
    _prime_pointer(code, 35, (38, 35))
    code.jump()
    code.jump_walked()
    _prime_pointer(code, 47, (49, 109), (109, 46))
    code.jump(49)
    _prime_pointer(code, 109, (110, 73), (74, 48), (49, 109))
    code.jump_walked()
    _prime_pointer(code, 73, (74, 48), (49, 109), (110, 73))
    code.jump_walked(81)
    for cell in range(56, 58):
        _prime_pointer(code, cell, (58, 90), (90, 56))
    code.jump_walked(59)
    code.jump_walked(119)
    _prime_pointer(code, 37, (38, 35))
    _prime_pointer(code, 40, (41, 36))
    for cell in range(42, 44):
        _prime_pointer(code, cell, (44, 108), (111, 42))
    code.jump()
    code.jump_walked(110)
    # D74 through D76 all return through D77.
    for cell in range(74, 77):
        _prime_pointer(code, cell, (77, 74))
    _prime_pointer(code, 77, (78, 62), (62, 98), (100, 77))
    _prime_pointer(code, 80, (81, 55), (55, 76))
    code.jump(82)
    code.jump()
    _prime_pointer(code, 110, (111, 42), (44, 108))
    _prime_pointer(code, 111, (114, 124), (125, 104), (107, 111))
    _prime_pointer(code, 116, (117, 120), (120, 115))
    _prime_pointer(code, 117, (120, 115))
    for cell in range(120, 123):
        _prime_pointer(code, cell, (123, 117))
    _prime_pointer(code, 123, (124, 114))
    _prime_pointer(code, 124, (125, 104), (105, 92), (93, 113), (114, 124))
    code.jump()
    _prime_pointer(code, 104, (105, 92), (93, 113), (114, 124), (125, 104))
    code.jump()
    _prime_pointer(code, 94, (95, 86), (87, 105), (105, 92))
    code.jump_walked()
    _prime_pointer(code, 87, (91, 84))
    for cell in range(89, 92):
        _prime_pointer(code, cell, (93, 113), (113, 88))
    for cell in range(96, 98):
        _prime_pointer(code, cell, (100, 77), (79, 95))
    code.jump_walked()
    _prime_pointer(code, 82, (83, 202), (206, 81))
    _prime_pointer(
        code, 84, (87, _PREFIX_RETURN), (_PREFIX_RETURN, 60), (62, 98), (98, 82)
    )
    code.jump_walked()
    _prime_pointer(code, 67, (69, 99), (100, 77), (78, 62))
    code.jump_walked(69)
    code.jump_walked()
    _prime_pointer(code, 44, (48, 126), (126, 163), (163, 99), (99, 44))
    _prime_pointer(code, 49, (50, 69), (69, 99), (99, 44))
    _prime_pointer(code, 50, (54, 40), (41, 36), (36, 65), (65, 47))
    code.jump(52)
    _prime_pointer(code, 127, (131, 106), (106, 45), (48, 126))
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    _prime_pointer(code, 60, (63, 87), (87, _PREFIX_RETURN), (_PREFIX_RETURN, 60))
    _prime_pointer(code, 62, (63, 87), (87, _PREFIX_RETURN), (_PREFIX_RETURN, 60))
    for cell in range(63, 65):
        _prime_pointer(code, cell, (65, 47), (47, _PREFIX_RETURN), (_PREFIX_RETURN, 60))
    _prime_pointer(code, 69, (70, 116), (116, _PREFIX_RETURN), (_PREFIX_RETURN, 60))
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump(112)
    code.jump_walked()
    code.jump(36)
    code.crazy(70)
    code.jump_walked()
    _prime_pointer(code, 107, (108, 91), (93, 113), (114, 124), (125, 104))
    code.jump_walked()
    _prime_pointer(code, 100, (103, 93))
    _prime_pointer(code, 102, (103, 93))
    _prime_pointer(code, 103, (106, 45), (48, 126), (126, 163), (163, 99))
    code.jump(105)
    code.jump_walked(93)
    _prime_pointer(
        code, 114, (116, _PREFIX_RETURN), (_PREFIX_SHADOW, 58), (58, 90), (93, 113)
    )
    code.jump(116, _PREFIX_RETURN)
    code.jump(_PREFIX_RETURN, 60)
    code.jump_walked(65)
    _prime_pointer(code, 53, (54, 40), (41, 36), (36, 65), (65, 47))
    code.crazy()
    code.jump()
    code.jump_walked(78)
    code.walk(65)


def _prepare_short_hub(code: _RouteEmitter) -> None:
    code.jump_walked()
    code.crazy(54)
    code.crazy()
    code.jump_walked(58)
    code.jump_walked(92)
    code.jump_walked(81)
    code.crazy()
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    code.return_to_rotation_seed()
    code.jump()
    code.mix(180, 184)
    code.rotate()
    code.rotate()
    code.rotate(198)
    code.jump_walked(200)
    code.jump_walked(48)
    code.crazy(160)
    code.mix(174, 190)
    code.jump_walked(196)
    code.jump()
    code.mix(129, 160)
    code.jump_walked()
    code.rotate(112)
    code.jump(114, _PREFIX_RETURN)
    code.jump(_PREFIX_RETURN, 60)
    code.return_to_rotation_seed()
    code.jump()
    code.crazy(190)
    code.crazy(194)
    code.crazy(197)
    code.jump_walked(200)
    code.jump_walked(48)
    code.rotate(136)
    code.jump_walked(142)
    code.crazy(134)
    code.rotate(136)
    code.jump_walked(142)
    code.rotate(136)
    code.rotate(160)
    code.jump_walked(166)
    code.crazy(157)
    code.mix(160, 165)
    code.jump_walked()
    code.rotate(136)
    code.rotate(160)
    code.jump_walked(162)
    code.jump_walked(59)
    code.jump_walked(119)
    code.walk(37)


def _prepare_one_hub(code: _RouteEmitter) -> None:
    """Continue after the short-hub fill and prepare the fill at C3627."""
    code.jump(127, _PREFIX_RETURN)
    code.jump(_PREFIX_NEIGHBOR, 59)
    code.jump_walked()
    code.jump_walked(119)
    code.mix(42, 43)
    code.jump(landing=_SHORT_HUB)
    code.jump(_SHORT_HUB + 2)
    code.rotate(123)
    code.jump(125)
    code.crazy()
    code.mix(109, 111)
    code.jump()
    code.jump_walked(4)
    code.mix(82, 84)
    code.jump_walked()
    code.mix(69, 70)
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.crazy()
    code.jump_walked()
    code.jump_walked(78)
    code.mix(62, 63)
    code.jump_walked(65)
    code.mix(49, 50)
    code.jump()
    code.mix(123, 124)
    code.jump(126)
    code.crazy(164)
    code.crazy(180)
    code.rotate(184)
    code.rotate()
    code.rotate()
    code.jump_walked(188)
    code.jump(36)
    code.return_to_rotation_seed()
    code.jump()
    code.mix(164, 182)
    code.rotate(185)
    code.mix(186, 187)
    code.rotate(190)
    code.mix(194, 197)
    code.jump_walked(200)
    code.jump_walked(48)
    code.jump()
    code.mix(164, 180)
    code.crazy(186)
    code.rotate()
    code.rotate(190)
    code.jump_walked(193)
    code.jump_walked(48)
    code.jump()
    code.crazy(180)
    code.crazy(184)
    code.rotate()
    code.rotate()
    code.rotate()
    code.rotate(190)
    code.jump_walked()
    code.jump(landing=_PREFIX_RETURN)
    code.jump(_PREFIX_NEIGHBOR, 59)
    code.jump_walked()
    code.jump_walked(119)
    code.walk(40)


def _prepare_long_hub(code: _RouteEmitter) -> None:
    """Continue after the one-hub fill and prepare the fill at C3949."""
    code.jump(129)
    code.jump_walked()
    code.rotate(35)
    code.jump()
    code.jump_walked()
    code.crazy()
    code.mix(49, 54)
    code.rotate()
    code.jump()
    code.jump(_PREFIX_RETURN, 60)
    code.jump(landing=_ONE_HUB)
    code.jump(_ONE_HUB, 66)
    code.crazy(67)
    code.mix(69, 74)
    code.rotate(76)
    code.jump_walked(79)
    code.jump_walked()
    code.crazy(87)
    code.mix(96, 100)
    code.rotate(103)
    code.jump(105)
    code.jump_walked(93)
    code.crazy(114)
    code.mix(118, 121)
    code.crazy(157)
    code.crazy(182)
    code.rotate(184)
    code.rotate()
    code.mix(186, 197)
    code.rotate()
    code.jump_walked(200)
    code.jump_walked(48)
    code.jump()
    code.crazy(167)
    code.jump_walked()
    code.jump_walked()
    code.rotate(129)
    code.jump(131)
    code.jump_walked()
    code.jump_walked(48)
    code.jump()
    code.crazy(167)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.crazy(164)
    code.crazy()
    code.rotate(167)
    code.jump_walked()
    code.jump_walked()
    code.crazy(157)
    code.rotate(167)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.rotate(167)
    code.jump_walked()
    code.jump_walked()
    code.jump(127, _ONE_HUB)
    code.jump(_ONE_HUB + 2)
    code.walk(35)


def _enter_dispatch(code: _RouteEmitter) -> None:
    """Continue after the long-hub fill and emit the jump at C4242."""
    ones = 128
    dispatch = 136
    code.rotate(dispatch)
    code.rotate(157)
    code.rotate(173)
    code.jump_walked(175)
    code.crazy()
    code.jump_walked(59)
    code.rotate()
    code.jump_walked()
    code.crazy(42)
    code.jump_walked(48)
    code.rotate(ones)
    code.jump(131)
    code.jump_walked(108)
    code.crazy(96)
    code.jump()
    code.jump(_SHORT_HUB + 1)
    code.jump_walked(48)
    code.rotate(ones)
    code.jump()
    code.jump_walked(3)
    code.crazy(62)
    code.return_to_rotation_seed()
    code.rotate(ones)
    code.jump(131)
    code.return_to_all_twos()
    code.crazy(116)
    code.rotate(118)
    code.jump_walked()
    code.jump_walked(39)
    code.crazy(75)
    code.jump(landing=_LONG_HUB)
    code.jump(_LONG_HUB + 1)
    code.reset()
    code.rotate(ones)
    code.jump(131)
    code.jump_walked()
    code.jump_walked(48)
    code.jump()
    code.jump_walked()
    code.crazy(103)
    code.jump(105)
    code.jump_walked(93)
    code.mix(118, 123)
    code.rotate(dispatch)
    code.jump_walked(138)
    code.jump_walked()
    code.jump(landing=_SHORT_HUB)
    code.jump(_SHORT_HUB + 1)
    code.jump_walked(48)
    code.jump_code(dispatch)


class _StartupEmitter(_RouteEmitter):
    """Track known words through the straight-line startup; input makes A unknown."""

    def __init__(self, source: bytearray, start: int) -> None:
        reset_memory = list(source[:start])
        state = (0, 0, 0, False)
        for pc in range(start):
            assert state[1] == state[2] == pc
            assert not state[3]
            state, writes, _ = _advance(state, reset_memory)
            for address, value in writes:
                reset_memory[address] = value
        self.accumulator: int | None = state[0]
        self.memory: list[int | None] = list(reset_memory)
        assert state[1:] == (start, _FIRST_INPUT_LANDING, False)
        super().__init__(state[2])

    def _emit(self, op: str, target: int | None) -> None:
        operand = self.pointer if target is None else target
        if op == "/":
            self.accumulator = None
        elif op in ("*", "p"):
            value = self.memory[operand] if operand < len(self.memory) else None
            self.accumulator = _known_write(op, self.accumulator, value)
            if operand < len(self.memory):
                self.memory[operand] = self.accumulator
        super()._emit(op, target)

    def jump(self, operand: int | None = None, landing: int | None = None) -> None:
        operand = self.pointer if operand is None else operand
        if landing is None and operand < len(self.memory):
            value = self.memory[operand]
            if value is not None:
                landing = (value + 1) % _WORDS
        super().jump(operand, landing)


def _write_reset_seed(source: bytearray) -> int:
    """Build the reset constants and return the PC after the first pointer jump."""
    pc = 0

    def place(op: str, glyph: int) -> None:
        nonlocal pc
        # The same printable operand decodes every 94 cells.
        pc += (_char_for(op, pc) - glyph) % _ENCODING_PERIOD
        source[pc] = glyph
        pc += 1

    # Two crazy operations on the cold accumulator leave 80.
    place("p", 55)
    place("p", 53)
    # Preserve the low pointer window; crazy(80, 80) gives all-ones.
    pc = 128
    place("p", 80)
    place("*", 50)
    place("*", 48)
    # The remaining crazy chain restores zero for the first pointer jump.
    for glyph in (126, 116, 115, 111):
        place("p", glyph)
    place("j", _FIRST_INPUT_LANDING - 1)
    return pc


def _write_startup(source: bytearray) -> None:
    """Build the reset, input fold and initial dispatch in execution order."""
    start = _write_reset_seed(source)
    code = _StartupEmitter(source, start)
    _fold_input(code)
    _save_suffix_and_readout(code)
    _seed_address_rotations(code)
    _rotate_address_pair(code)
    _finish_address_rotations(code)
    _apply_residue_mask(code)
    _stage_address_residues(code)
    _apply_residue_mask(code)
    _reload_residue_mask(code)
    _apply_residue_mask(code)
    _prime_hub_operands(code)
    _prepare_short_hub(code)
    _fill_hub(code, 125, _short_hub_cell)
    _prepare_one_hub(code)
    _fill_one_hub(code)
    _prepare_long_hub(code)
    _fill_hub(code, 124, _long_hub_cell)
    _enter_dispatch(code)
    code.write(source, start, 4243)

    # Printable operands descend cyclically twice for the suffix dispatch.
    for address in range(4255, 4255 + 2 * _ENCODING_PERIOD):
        source[address] = _char_for("v", address)

    # Cold operands shared with the palette and the dispatch entries.
    source[4252] = _char_for("p", 4252)
    source[5047] = _char_for("j", 5047)
    source[5564] = _char_for("j", 5564)
    # Complete the cold printer seed before the layout stamps its active stubs.
    for address, op in enumerate("joo*ppopp<v", 4607):
        source[address] = _char_for(op, address)
    source[4690] = _char_for("*", 4690)
