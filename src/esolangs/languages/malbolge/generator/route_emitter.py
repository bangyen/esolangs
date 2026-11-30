"""Emit packed decoder instructions while tracking the data pointer."""

from __future__ import annotations

from collections.abc import Callable

from esolangs.languages.malbolge.interpreter import _advance

from .isa import (
    _ALL1,
    _WORDS,
    _char_for,
    _g,
    _known_write,
    _progression,
    _walked_link,
)
from .packed_layout import (
    _ENCRYPTED_PREFIX_WORDS,
    _LONG_HUB,
    _ONES_CELL,
    _READOUT_POINTER_CELL,
    _READOUT_REGISTER,
    _ROTATION_SEED_CELL,
    _SELECTOR_POINTER_CELL,
    _SHORT_HUB,
    _SPILL_DISPATCH_CELL,
    _WALKED_TWOS_CELL,
)

type _Return = Callable[[_RouteEmitter, int], None]


class _RouteEmitter:
    """Emit forward walks and jumps through known return operands."""

    def __init__(
        self, pointer: int | None, hub_masks: dict[int, int] | None = None
    ) -> None:
        self._pointer = pointer
        self.return_to: _Return | None = None
        self._hub_masks = hub_masks
        self.ops: list[str] = []

    @property
    def pointer(self) -> int:
        assert self._pointer is not None, "absolute address needed on a relative route"
        return self._pointer

    def _emit(self, op: str, target: int | None) -> None:
        if self.return_to is not None:
            target = self.pointer if target is None else target
            self.return_to(self, target)
        if target is not None:
            self.walk(target)
        self.ops.append(op)
        if self._pointer is not None:
            self._pointer += 1

    def rotate(self, target: int | None = None) -> None:
        self._emit("*", target)

    def crazy(self, target: int | None = None) -> None:
        self._emit("p", target)

    def read(self, target: int | None = None) -> None:
        self._emit("/", target)

    def jump_code(self, target: int | None = None) -> None:
        self._emit("i", target)

    def skip(self, cells: int) -> None:
        assert cells >= 0
        self.ops.append("o" * cells)
        if self._pointer is not None:
            self._pointer += cells

    def walk(self, target: int) -> None:
        self.skip(target - self.pointer)

    def follow(self, via: int | None = None) -> None:
        """Follow a data-dependent pointer and continue at a relative offset."""
        if via is not None:
            self.walk(via)
        self.ops.append("j")
        self._pointer = None

    def jump_to(self, landing: int, *, via: int | None = None) -> None:
        """Walk to the operand, then jump to its known destination."""
        self.follow(via)
        self._pointer = landing

    def jump_cold(self, op: str, *, via: int | None = None) -> None:
        """Jump through the unencrypted source glyph for this instruction."""
        operand = self.pointer if via is None else via
        self.jump_to(_char_for(op, operand) + 1, via=via)

    def jump_walked(self, operand: int | None = None) -> None:
        """Jump through the NOP glyph encrypted on the initial forward walk."""
        if operand is None:
            operand = self.pointer
        self.jump_to(_g(operand) + 1, via=operand)

    def return_walked(self, target: int, *, advance: int = 0, links: int = 0) -> None:
        """Advance after the first jump, then follow walked links to target."""
        for _ in range(links):
            target = _walked_link(target)
        operand = _progression(target - advance - 1, self.pointer, _WORDS).start
        self.jump_walked(operand)
        self.skip(advance)
        for _ in range(links):
            self.jump_walked()

    def mix(self, operand: int, target: int) -> None:
        self.rotate(operand)
        self.crazy(target)

    def hub_operand(self, hub: int, *, second: bool = False) -> int:
        assert self._hub_masks is not None
        available = self._hub_masks[hub] >> self.pointer
        if second:
            available &= available - 1
        assert available
        return self.pointer + (available & -available).bit_length() - 1

    def jump_hub(self, hub: int, *, second: bool = False) -> None:
        self.jump_to(hub, via=self.hub_operand(hub, second=second))

    def short(self, *, second: bool = False) -> None:
        self.jump_hub(_SHORT_HUB, second=second)
        self.jump_cold("i", via=_SHORT_HUB + 1)

    def long(self, *, second: bool = False) -> None:
        self.jump_hub(_LONG_HUB, second=second)
        self.jump_cold("i", via=_LONG_HUB + 1)

    def reset(self) -> None:
        self.return_walked(_ROTATION_SEED_CELL - 1, links=1)

    def return_to_all_twos(self) -> None:
        """Return through the low operands to D112, the all-twos operand."""
        self.return_walked(_WALKED_TWOS_CELL, links=1)

    def return_to_readout(self) -> None:
        """Return through the low operands to D157, the readout register."""
        self.return_walked(_ONES_CELL - 1)
        self.jump_to(_READOUT_REGISTER, via=_READOUT_POINTER_CELL)

    def return_to_rotation_seed(self) -> None:
        """Return through the low operands to D126, the rotation seed."""
        self.return_walked(_ROTATION_SEED_CELL, advance=1, links=1)

    def return_to_staged_word(self) -> None:
        """Return from the staging cells to D126."""
        self.return_walked(_ROTATION_SEED_CELL, advance=1, links=2)

    def rotate_selector(self, count: int) -> None:
        for _ in range(count):
            self.return_walked(_SELECTOR_POINTER_CELL)
            self.jump_walked()
            self.rotate()

    def dispatch(self) -> None:
        self.rotate(_SPILL_DISPATCH_CELL)
        self.mix(_ONES_CELL, _SPILL_DISPATCH_CELL)
        self.jump_code(_SPILL_DISPATCH_CELL)

    @property
    def size(self) -> int:
        return sum(map(len, self.ops))

    def encoded(self, start: int) -> bytes:
        return bytes(
            _char_for(op, pc) for pc, op in enumerate("".join(self.ops), start)
        )

    def write(self, source: bytearray, start: int, end: int) -> None:
        body = self.encoded(start)
        assert 0 <= start <= end <= len(source)
        assert len(body) == end - start
        source[start:end] = body


class _KnownRoute(_RouteEmitter):
    """Track known operand writes along a straight-line route."""

    def __init__(
        self,
        pointer: int | None,
        hub_masks: dict[int, int] | None,
        memory: dict[int, int | None],
        accumulator: int | None,
    ) -> None:
        super().__init__(pointer, hub_masks)
        self.memory = memory
        self.accumulator = accumulator
        self._ones_operand: int | None = None

    @property
    def destination(self) -> int:
        """Return the entry reached by the final code jump."""
        return self.landing(self.pointer - 1)

    def write_dispatch(self, source: bytearray, start: int) -> None:
        """Place a complete jump-terminated route in unoccupied source cells."""
        assert self.ops[-1] == "i"
        end = start + self.size
        assert not any(source[start:end])
        self.write(source, start, end)

    def write_indirect(self, op: str, addresses: range) -> None:
        """Write through a relative pointer and invalidate every possible alias."""
        assert self._pointer is None
        assert op in ("*", "p")
        self.ops.append(op)
        self.accumulator = self._ones_operand = None
        for cell in self.memory:
            if cell in addresses:
                self.memory[cell] = None

    def branch(self, pointer: int | None) -> _KnownRoute:
        return _KnownRoute(
            pointer, self._hub_masks, self.memory.copy(), self.accumulator
        )

    def join(self, *others: _KnownRoute) -> _KnownRoute:
        """Keep register values shared by all incoming paths."""
        assert all(other.pointer == self.pointer for other in others)
        memory: dict[int, int | None] = {
            cell: value
            for cell, value in self.memory.items()
            if value is not None
            and all(other.memory.get(cell) == value for other in others)
        }
        acc = self.accumulator
        if any(other.accumulator != acc for other in others):
            acc = None
        return _KnownRoute(self.pointer, self._hub_masks, memory, acc)

    def _emit(self, op: str, target: int | None) -> None:
        if op == "/":
            self.accumulator = self._ones_operand = None
        elif op in ("*", "p"):
            operand = self.pointer if target is None else target
            value = self.memory.get(operand)
            # Crazy from all ones writes only zero and two trits. Combining
            # that word with itself restores ones even if the word was unknown.
            was_ones = self.accumulator == _ALL1
            if op == "p" and operand == self._ones_operand:
                self.accumulator = _ALL1
            else:
                self.accumulator = _known_write(op, self.accumulator, value)
            self._ones_operand = operand if op == "p" and was_ones else None
            self.memory[operand] = self.accumulator
        super()._emit(op, target)

    def jump(self, operand: int | None = None) -> None:
        """Jump through a known word in the completed reset region."""
        operand = self.pointer if operand is None else operand
        self.jump_to(self.landing(operand), via=operand)

    def landing(self, operand: int) -> int:
        value = self.memory[operand]
        assert value is not None
        return (value + 1) % _WORDS


class _StartupEmitter(_KnownRoute):
    """Track known words through the straight-line startup; input makes A unknown."""

    def __init__(self, source: bytearray, start: int, landing: int) -> None:
        reset_memory = list(source[:start])
        state = (0, 0, 0, False)
        for pc in range(start):
            assert state[1] == state[2] == pc
            assert not state[3]
            state, writes, _ = _advance(state, reset_memory)
            for address, value in writes:
                reset_memory[address] = value
        memory: dict[int, int | None] = dict(enumerate(reset_memory))
        # These return operands remain cold NOPs throughout startup.
        memory.update(
            (cell, _char_for("o", cell)) for cell in _ENCRYPTED_PREFIX_WORDS[1:]
        )
        assert state[1:] == (start, landing, False)
        super().__init__(state[2], None, memory, state[0])
