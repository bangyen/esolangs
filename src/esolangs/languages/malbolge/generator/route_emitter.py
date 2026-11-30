"""Emit packed decoder instructions while tracking the data pointer."""

from __future__ import annotations

from collections.abc import Callable

from .isa import _char_for, _g
from .packed_layout import _LONG_HUB, _POINTERS, _SHORT_HUB

type _Return = Callable[[_RouteEmitter, int], None]


class _RouteEmitter:
    """Emit forward walks and jumps through known return operands."""

    def __init__(self, pointer: int, return_to: _Return | None = None) -> None:
        self.pointer = pointer
        self.return_to = return_to
        self.ops: list[str] = []

    def _emit(self, op: str, target: int | None) -> None:
        if target is None:
            target = self.pointer
        if self.return_to is not None:
            self.return_to(self, target)
        self.walk(target)
        self.ops.append(op)
        self.pointer += 1

    def rotate(self, target: int | None = None) -> None:
        self._emit("*", target)

    def crazy(self, target: int | None = None) -> None:
        self._emit("p", target)

    def read(self, target: int | None = None) -> None:
        self._emit("/", target)

    def jump_code(self, target: int | None = None) -> None:
        self._emit("i", target)

    def walk(self, target: int) -> None:
        assert target >= self.pointer
        self.ops.append("o" * (target - self.pointer))
        self.pointer = target

    def jump(self, operand: int | None = None, landing: int | None = None) -> None:
        """Jump through ``operand``; a fixed pointer cell supplies its landing."""
        if operand is None:
            operand = self.pointer
        self.walk(operand)
        self.ops.append("j")
        self.pointer = _POINTERS[operand] if landing is None else landing

    def jump_walked(self, operand: int | None = None) -> None:
        """Jump through the NOP glyph encrypted on the initial forward walk."""
        if operand is None:
            operand = self.pointer
        self.jump(operand, _g(operand) + 1)

    def mix(self, operand: int, target: int) -> None:
        self.rotate(operand)
        self.crazy(target)

    def short(self, operand: int) -> None:
        self.jump(operand, _SHORT_HUB)
        self.jump(_SHORT_HUB + 1)

    def long(self, operand: int) -> None:
        self.jump(operand, _LONG_HUB)
        self.jump(_LONG_HUB + 1)

    def reset(self) -> None:
        self.jump_walked(39)
        self.jump_walked(72)

    def return_to_all_twos(self) -> None:
        """Return through the low operands to D112, the all-twos operand."""
        self.jump_walked(106)
        self.jump_walked(45)

    def return_to_readout(self) -> None:
        """Return through the low operands to D157, the readout register."""
        self.jump(52, 127)
        self.jump(134, 157)

    def return_to_rotation_seed(self) -> None:
        """Return through the low operands to D126, the rotation seed."""
        self.jump_walked(65)
        self.jump_walked(48)

    def return_to_staged_word(self) -> None:
        """Return from the staging cells to D126."""
        self.jump_walked(204)
        self.jump(74, 48)
        self.jump_walked(48)

    def rotate_selector(self, count: int) -> None:
        for _ in range(count):
            self.jump_walked(93)
            self.jump_walked(113)
            self.rotate(88)

    def dispatch(self) -> None:
        self.rotate(167)
        self.mix(128, 167)
        self.jump_code(167)

    def write(self, source: bytearray, start: int, end: int) -> None:
        body = "".join(self.ops)
        assert start + len(body) == end
        for address, op in enumerate(body, start):
            source[address] = _char_for(op, address)
