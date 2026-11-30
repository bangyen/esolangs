"""Hub setup and initial dispatch for the packed Malbolge decoder."""

from collections.abc import Callable

from esolangs.languages.malbolge.descriptor import _PACKED_PREFIX

from .isa import _ASCII_BIT_TRITS, _ENCODING_PERIOD, _SOURCE_BYTES, _char_for
from .packed_layout import (
    _COLUMN_DISPATCH_CELL,
    _LONG_HUB,
    _LOOKUP_REJOIN_CELL,
    _MARKER_SEED_CELL,
    _ONE_HUB,
    _ONES_CELL,
    _PREFIX_NEIGHBOR,
    _PREFIX_RETURN,
    _PREFIX_SHADOW,
    _READOUT_REGISTER,
    _ROTATION_SEED_CELL,
    _SHORT_HUB,
    _SPILL_DISPATCH_CELL,
    _SPILL_WORD,
    _STAGED_MASK,
    _TWOS_CELL,
    _ZERO_CELL,
    _long_hub_cell,
    _one_hub_cell,
    _short_hub_cell,
)
from .route_emitter import _StartupEmitter
from .startup_input import _fold_input

_FIRST_INPUT_LANDING = 86


def _save_suffix_and_readout(code: _StartupEmitter) -> None:
    code.crazy()
    code.crazy(146)
    code.jump()
    code.jump(_PREFIX_RETURN)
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
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.rotate()
    code.rotate()
    code.jump()
    code.jump(_PREFIX_NEIGHBOR)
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
    code.crazy(_SPILL_WORD)
    code.walk(151)


def _seed_address_rotations(code: _StartupEmitter) -> None:
    """Set the rotation seed before the paired rotations at C1959."""
    code.jump()
    code.jump_walked(48)
    code.crazy(133)
    code.crazy(148)
    code.rotate(165)
    code.mix(180, 184)
    code.mix(185, _LOOKUP_REJOIN_CELL)
    code.rotate(194)
    code.rotate(197)
    code.rotate(201)
    code.return_to_staged_word()
    code.rotate()
    code.walk(133)


def _rotate_address_pair(code: _StartupEmitter) -> None:
    for _ in range(3):
        code.rotate(133)
        code.jump()
        code.return_to_rotation_seed()
        code.rotate()


def _apply_residue_mask(code: _StartupEmitter) -> None:
    """Stage the accumulator, negate through all-twos, then reload all-ones."""

    def stage() -> None:
        code.jump()
        code.crazy(_STAGED_MASK)

    stage()
    code.return_to_staged_word()
    code.rotate(_TWOS_CELL)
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


def _fill_hub(code: _StartupEmitter, stop: int, belongs: Callable[[int], bool]) -> None:
    for cell in range(code.pointer, stop):
        if belongs(cell):
            code.crazy(cell)
    code.walk(stop)


def _fill_one_hub(code: _StartupEmitter) -> None:
    """Skip the gaps via reset operands and the primed all-ones cell."""
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump_walked()
    _fill_hub(code, 55, _one_hub_cell)
    code.jump_to(_PREFIX_RETURN)
    code.jump()
    _fill_hub(code, 108, _one_hub_cell)
    code.jump_walked()
    code.jump_walked(93)
    _fill_hub(code, 128, _one_hub_cell)


def _stage_residue_word(code: _StartupEmitter) -> None:
    """Stage the accumulator in D203 and return to the address registers."""
    code.jump_walked(78)
    code.jump()
    code.jump_walked()
    code.jump(83)
    code.crazy(_STAGED_MASK)
    code.return_to_staged_word()
    code.jump()


def _finish_address_rotations(code: _StartupEmitter) -> None:
    """Continue at C1992 after the paired rotations."""
    code.jump(131)
    code.jump_walked()
    code.jump_walked(48)
    code.rotate()
    code.mix(_TWOS_CELL, 132)
    code.crazy(146)
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.rotate(165)
    code.rotate(180)
    code.mix(185, _LOOKUP_REJOIN_CELL)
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
    code.return_walked(45, advance=1)
    code.jump_walked()
    code.rotate()
    code.jump_walked()
    code.return_walked(76, advance=1)
    code.crazy()
    code.jump(82)
    code.return_walked(108, advance=1)
    code.jump_walked()
    code.return_walked(76, advance=1)
    code.rotate()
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


def _stage_address_residues(code: _StartupEmitter) -> None:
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


def _reload_residue_mask(code: _StartupEmitter) -> None:
    """Reload the mask between the passes at C2293 and C2325."""
    mask = 35
    code.crazy(mask)
    code.jump()
    code.jump_walked()
    code.jump()
    code.walk(83)


def _prime_pointer(
    code: _StartupEmitter, *returns: int | tuple[int, int], at: int | None = None
) -> None:
    """Apply the mask twice with the intervening pointer return."""
    cell = code.pointer if at is None else at

    def approach(target: int) -> None:
        while code.pointer > target:
            previous = code.pointer
            code.jump()
            assert code.pointer < previous

    code.crazy(cell)
    for step in returns:
        operand = step if isinstance(step, int) else step[0]
        approach(operand)
        if isinstance(step, int):
            code.jump(step)
        else:
            code.jump_to(step[1], via=operand)
    approach(cell)
    code.crazy(cell)


def _prime_hub_operands(code: _StartupEmitter) -> None:
    """Prime the low pointer cells before the three hub fills."""
    _prime_pointer(code, 38)
    code.jump()
    code.jump_walked()
    _prime_pointer(code, 49)
    code.jump(49)
    _prime_pointer(code, 74, 49)
    code.jump_walked()
    _prime_pointer(code, 49, 110)
    code.jump_walked(81)
    for cell in range(56, 58):
        _prime_pointer(code, 58, at=cell)
    code.return_walked(119, advance=1)
    code.jump_walked()
    _prime_pointer(code)
    _prime_pointer(code, at=40)
    for cell in range(42, 44):
        _prime_pointer(code, 44, 111, at=cell)
    code.jump()
    code.jump_walked(110)
    # D74 through D76 all return through D77.
    for cell in range(74, 77):
        _prime_pointer(code, 77, at=cell)
    _prime_pointer(code, 62, 100)
    _prime_pointer(code, 55, at=80)
    code.jump(82)
    code.jump()
    _prime_pointer(code, 44)
    _prime_pointer(code, 114, 125, 107)
    _prime_pointer(code, 117, at=116)
    _prime_pointer(code, 120)
    for cell in range(120, 123):
        _prime_pointer(code, 123, at=cell)
    _prime_pointer(code)
    _prime_pointer(code, 105, 93, 114)
    code.jump()
    _prime_pointer(code, 93, 114, 125)
    code.jump()
    _prime_pointer(code, 87, at=94)
    code.jump_walked()
    _prime_pointer(code, 91, at=87)
    for cell in range(89, 92):
        _prime_pointer(code, 93, at=cell)
    for cell in range(96, 98):
        _prime_pointer(code, 100, 79, at=cell)
    code.jump_walked()
    _prime_pointer(code, 83, 206)
    _prime_pointer(code, (87, _PREFIX_RETURN), 62, at=84)
    code.jump_walked()
    _prime_pointer(code, 69, 100, 78, at=67)
    code.jump_walked(69)
    code.jump_walked()
    _prime_pointer(code, 48, 126)
    _prime_pointer(code, 50, 69, at=49)
    _prime_pointer(code, 54, 41, 36)
    code.jump(52)
    _prime_pointer(code, 131, 48)
    code.jump()
    code.jump(_PREFIX_RETURN)
    _prime_pointer(code, 63, (87, _PREFIX_RETURN))
    _prime_pointer(code, 63, (87, _PREFIX_RETURN), at=62)
    for _ in range(2):
        _prime_pointer(code, 65, 47)
    _prime_pointer(code, 70, (116, _PREFIX_RETURN), at=69)
    code.crazy()
    code.jump_walked()
    code.jump()
    code.jump(112)
    code.jump_walked()
    code.jump(36)
    code.crazy(70)
    code.jump_walked()
    _prime_pointer(code, 93, 114, 125)
    code.jump_walked()
    _prime_pointer(code, 103, at=100)
    _prime_pointer(code, at=102)
    _prime_pointer(code, 106, 48, 126)
    code.jump(105)
    code.jump_walked(93)
    _prime_pointer(code, (116, _PREFIX_RETURN), _PREFIX_SHADOW, 58, 93, at=114)
    code.jump_to(_PREFIX_RETURN, via=116)
    code.jump(_PREFIX_RETURN)
    code.jump_walked(65)
    _prime_pointer(code, 41, 36, at=53)
    code.crazy()
    code.jump()
    code.jump_walked(78)
    code.walk(65)


def _prepare_short_hub(code: _StartupEmitter) -> None:
    code.jump_walked()
    code.crazy(54)
    code.crazy()
    code.jump_walked(58)
    code.jump_walked(92)
    code.jump_walked(81)
    code.crazy()
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.mix(180, 184)
    code.rotate()
    code.rotate()
    code.rotate(_ZERO_CELL)
    code.jump_walked(200)
    code.jump_walked(48)
    code.crazy(_COLUMN_DISPATCH_CELL)
    code.mix(174, 190)
    code.jump_walked(196)
    code.jump()
    code.mix(_TWOS_CELL, _COLUMN_DISPATCH_CELL)
    code.jump_walked()
    code.rotate(112)
    code.jump_to(_PREFIX_RETURN, via=114)
    code.jump(_PREFIX_RETURN)
    code.return_to_rotation_seed()
    code.jump()
    code.crazy(190)
    code.crazy(194)
    code.crazy(197)
    code.jump_walked(200)
    code.jump_walked(48)
    code.rotate(_MARKER_SEED_CELL)
    code.jump_walked(142)
    code.crazy(134)
    code.rotate(_MARKER_SEED_CELL)
    code.jump_walked(142)
    code.rotate(_MARKER_SEED_CELL)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.jump_walked(166)
    code.crazy(_READOUT_REGISTER)
    code.mix(_COLUMN_DISPATCH_CELL, 165)
    code.jump_walked()
    code.rotate(_MARKER_SEED_CELL)
    code.rotate(_COLUMN_DISPATCH_CELL)
    code.return_walked(59, advance=1)
    code.jump_walked()
    code.jump_walked(119)
    code.walk(37)


def _prepare_one_hub(code: _StartupEmitter) -> None:
    """Continue after the short-hub fill and prepare the fill at C3627."""
    code.jump_to(_PREFIX_RETURN, via=127)
    code.jump(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.jump_walked(119)
    code.mix(42, 43)
    code.jump_to(_SHORT_HUB)
    code.jump_cold("v", via=_SHORT_HUB + 2)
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
    code.jump(_ROTATION_SEED_CELL)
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
    code.mix(186, _LOOKUP_REJOIN_CELL)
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
    code.jump_to(_PREFIX_RETURN)
    code.jump(_PREFIX_NEIGHBOR)
    code.jump_walked()
    code.jump_walked(119)
    code.walk(40)


def _prepare_long_hub(code: _StartupEmitter) -> None:
    """Continue after the one-hub fill and prepare the fill at C3949."""
    code.jump(_TWOS_CELL)
    code.jump_walked()
    code.rotate(35)
    code.jump()
    code.jump_walked()
    code.crazy()
    code.mix(49, 54)
    code.rotate()
    code.jump()
    code.jump(_PREFIX_RETURN)
    code.jump_to(_ONE_HUB)
    code.jump_cold("o", via=_ONE_HUB)
    code.crazy(67)
    code.mix(69, 74)
    code.rotate(76)
    code.jump_walked(79)
    code.jump_walked()
    code.crazy(87)
    code.mix(96, 100)
    code.rotate(103)
    code.jump(105)
    code.return_walked(114, advance=1)
    code.crazy()
    code.mix(118, 121)
    code.crazy(_READOUT_REGISTER)
    code.crazy(182)
    code.rotate(184)
    code.rotate()
    code.mix(186, 197)
    code.rotate()
    code.jump_walked(200)
    code.jump_walked(48)
    code.jump()
    code.crazy(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.rotate(_TWOS_CELL)
    code.jump(131)
    code.jump_walked()
    code.jump_walked(48)
    code.jump()
    code.crazy(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.crazy(164)
    code.crazy()
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.crazy(_READOUT_REGISTER)
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump()
    code.rotate(_SPILL_DISPATCH_CELL)
    code.jump_walked()
    code.jump_walked()
    code.jump_to(_ONE_HUB, via=127)
    code.jump_cold("*", via=_ONE_HUB + 2)
    code.walk(35)


def _enter_dispatch(code: _StartupEmitter) -> None:
    """Continue after the long-hub fill and emit the jump at C4242."""
    ones = _ONES_CELL
    dispatch = _MARKER_SEED_CELL
    code.rotate(dispatch)
    code.rotate(_READOUT_REGISTER)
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
    code.jump_to(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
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
    code.jump_to(_LONG_HUB)
    code.jump_cold("i", via=_LONG_HUB + 1)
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
    code.jump_to(_SHORT_HUB)
    code.jump_cold("i", via=_SHORT_HUB + 1)
    code.jump_walked(48)
    code.jump_code(dispatch)


def _write_reset_seed(source: bytearray) -> int:
    """Build the reset constants and return the PC after the first pointer jump."""
    pc = 0

    def place(op: str, glyph: int) -> None:
        nonlocal pc
        # The same printable operand decodes every 94 cells.
        pc += (_char_for(op, pc) - glyph) % _ENCODING_PERIOD
        source[pc] = glyph
        pc += 1

    # The first operand sets the high trit. The second fills the lower trits
    # with twos. Applying that same mask to itself gives the all-ones word.
    high_place = 3 ** (_ASCII_BIT_TRITS - 1)
    place("p", 2 * high_place + 1)
    place("p", 2 * high_place - 1)
    pc = _ONES_CELL
    place("p", 3 * high_place - 1)
    # Both seeds rotate to the same low quotient with opposite high trits.
    place("*", ord("0") + 2)
    place("*", ord("0"))
    # The remaining crazy chain restores zero for the first pointer jump.
    place("p", _SOURCE_BYTES[-1])
    place("p", 116)
    place("p", _char_for("p", pc))
    place("p", 111)
    place("j", _FIRST_INPUT_LANDING - 1)
    return pc


def _write_startup(source: bytearray) -> int:
    """Write startup and return the lookup rejoin address it leaves in memory."""
    start = _write_reset_seed(source)
    code = _StartupEmitter(source, start, _FIRST_INPUT_LANDING)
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
    code.write(source, start, _PACKED_PREFIX)

    # Printable operands descend cyclically twice for the suffix dispatch.
    for address in range(4255, 4255 + 2 * _ENCODING_PERIOD):
        source[address] = _char_for("v", address)

    # Cold operands shared with the palette and the dispatch entries.
    source[4252] = _char_for("p", 4252)
    source[5564] = _char_for("j", 5564)
    rejoin = code.memory[_LOOKUP_REJOIN_CELL]
    assert rejoin is not None
    return rejoin + 1
