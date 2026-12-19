"""Route the data pointer by fixed landing intervals."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from typing import NamedTuple

from .isa import _ACTIVE, _ENCODING_PERIOD, _SOURCE_BYTES, _char_for, _known_write

# Holding a source byte fixed, the legal addresses repeat every 94
# cells. The largest cyclic gap bounds the cost of walking to a legal
# encoding and taking its jump (at most gap - 1 walks and one jump).
_ENCODING_OFFSETS = sorted(_char_for(op, 0) - _SOURCE_BYTES.start for op in _ACTIVE)
_ENCODING_GAP = max(
    right - left
    for left, right in zip(
        _ENCODING_OFFSETS,
        [*_ENCODING_OFFSETS[1:], _ENCODING_OFFSETS[0] + _ENCODING_PERIOD],
        strict=True,
    )
)
_RESET_OFFSET = _ENCODING_OFFSETS[0]
# Halve the walk budget, rounding up, until it fits within the reset's
# alignment walk. At that scale, go straight to the exact-landing tier.
_NARROWINGS = ((_ENCODING_GAP - 1) // _RESET_OFFSET).bit_length()
_LANDING_WIDTHS = (
    *(1 + ((_ENCODING_GAP - 1) >> shift) for shift in range(_NARROWINGS + 1)),
    0,
)


_READ = "/"
_DISPATCH = "jjji"


class _Landings:
    """Index each upper landing bound by a bit per known source cell."""

    def __init__(self, mem: dict[int, int | None], ceiling: int) -> None:
        self.masks = [0] * ceiling
        for address, value in mem.items():
            self.update(address, None, value)

    def update(self, address: int, old: int | None, new: int | None) -> None:
        """Toggle the source bit wherever its eligibility changed."""
        ceiling = len(self.masks)
        if address >= ceiling or old == new:
            return
        before = ceiling if old is None else old + 1
        after = ceiling if new is None else new + 1
        bit = 1 << address
        for bound in range(min(before, after), min(max(before, after), ceiling)):
            self.masks[bound] ^= bit

    def first(
        self, start: int, floor: int, cap: int, exclude: int | None
    ) -> int | None:
        """Get the first source at or above start in the landing interval."""
        mask = self.masks[cap] ^ self.masks[floor - 1]
        if exclude is not None:
            mask &= ~(1 << exclude)
        remaining = mask >> start
        if not remaining:
            return None
        return start + (remaining & -remaining).bit_length() - 1


class _Page(NamedTuple):
    pointer: int
    start: int
    limit: int


class _Route(NamedTuple):
    ops: str
    data: dict[int, int]


def _valid_chars(address: int) -> list[int]:
    return [_char_for(op, address) for op in _ACTIVE]


class _Planner:
    """Emit known D transitions and track words written through D."""

    def __init__(
        self,
        start: int,
        d: int,
        mem: dict[int, int | None],
        data: dict[int, int],
        *,
        ceiling: int,
        a: int | None = None,
    ) -> None:
        self.code: dict[int, str] = {}
        self.c, self.d, self.a = start, d, a
        self.mem, self.data, self.ceiling = mem, data, ceiling
        self._landings = _Landings(mem, ceiling)
        self._pages: deque[_Page] = deque()
        self._limit: int | None = None

    def paginate(self, limit: int, pages: Iterable[_Page]) -> None:
        """Enable continuation pages in their fixed emission order."""
        self._limit = limit
        self._pages.extend(pages)

    def _emit(self, ops: str) -> None:
        end = self.c + len(ops)
        if self._limit is not None and end > self._limit:
            raise AssertionError(f"code crosses page boundary at {self._limit}")
        self.code.update(enumerate(ops, self.c))
        self.c = end

    def raw(self, op: str) -> None:
        """Emit an instruction and update the tracked data word and A."""
        cell = self.d
        self._emit(op)
        self.d += 1
        if op == "/":
            self.a = None
        elif op in "p*":
            old = self.mem.get(cell)
            self.a = _known_write(op, self.a, old)
            self.mem[cell] = self.a
            self._landings.update(cell, old, self.a)

    def _route(
        self,
        start: int,
        target: int,
        pending: dict[int, int],
        *,
        exclude: int | None = None,
    ) -> _Route:
        """Construct one route by successively narrowing its landing interval."""
        pos = start
        ops: list[str] = []
        data: dict[int, int] = {}

        def data_jump(address: int, default: int) -> int:
            value = pending.get(address, self.data.get(address, default))
            data[address] = value
            ops.append("j")
            return value + 1

        if pos >= self.ceiling:
            pos = data_jump(pos, min(_valid_chars(pos)))

        def tier(width: int, cap: int) -> None:
            nonlocal pos
            floor = max(
                cap - width, pos + 2 if pos <= target else _SOURCE_BYTES.start + 1
            )
            if floor > cap:
                return
            source = self._landings.first(pos, floor, cap, exclude)
            if source is None:
                return
            value = self.mem[source]
            assert value is not None
            if pos > target or source < value:
                ops.append("o" * (source - pos) + "j")
                pos = value + 1

        if target > _SOURCE_BYTES.stop:
            tier(_ENCODING_GAP, target)
        for width in _LANDING_WIDTHS:
            tier(width, min(_SOURCE_BYTES.stop, target))

        if pos > target and pos < self.ceiling:
            # No landing reaches the target; hop to any lower landing and
            # route from there when that beats the reset's walk and data word.
            hop = self._landings.first(pos, _SOURCE_BYTES.start + 1, pos - 1, exclude)
            if hop is not None:
                value = self.mem[hop]
                assert value is not None
                rest = self._route(value + 1, target, pending, exclude=exclude)
                walk = self.ceiling + _RESET_OFFSET - pos + 1
                if not rest.data and hop - pos + 1 + len(rest.ops) <= walk + len(ops):
                    ops.append("o" * (hop - pos) + "j")
                    return _Route("".join(ops) + rest.ops, data)
        if pos > target:
            # The walked region ends on an encoding-period boundary.
            # The first legal site for byte 33 jumps back to 34.
            reset = self.ceiling + _RESET_OFFSET
            ops.append("o" * (reset - pos))
            pos = data_jump(reset, _SOURCE_BYTES.start)
            assert pos == _SOURCE_BYTES.start + 1
        ops.append("o" * (target - pos))
        return _Route("".join(ops), data)

    def _take(self, route: _Route, target: int) -> None:
        self._emit(route.ops)
        self.data.update(route.data)
        self.d = target

    def goto(self, target: int, *, after_hub: int | None = None) -> None:
        """Emit the fixed route, entering the next page when space runs low."""
        while True:
            route = self._route(self.d, target, {})
            if self._limit is None:
                self._take(route, target)
                return
            reserve = 0
            if self._pages:
                # A gadget read can follow the operation. Reserve the
                # transfer from every position through that read.
                after = target + 1 if after_hub is None else after_hub
                offsets = range(len(_READ) + 1) if after_hub is None else (0,)
                branch = self._pages[0].pointer
                reserve = 1 + max(
                    len(
                        self._route(
                            after + offset, branch, route.data, exclude=target
                        ).ops
                    )
                    for offset in offsets
                )
            if self.c + len(route.ops) + reserve + len(_DISPATCH) <= self._limit:
                self._take(route, target)
                return
            if not self._pages:
                raise AssertionError(f"no continuation page for {target} at {self.c}")
            page = self._pages.popleft()
            self._take(self._route(self.d, page.pointer, {}), page.pointer)
            self.raw("i")
            self.c, self._limit = page.start, page.limit

    def op(self, op: str, target: int) -> None:
        """Route D to target and emit the operation."""
        self.goto(target)
        self.raw(op)

    def read(self) -> None:
        """Read a gadget input."""
        self.raw(_READ)

    def dispatch(self, readout: int) -> None:
        """Jump through the table, pointer and hub to the answer stub."""
        self.op(_DISPATCH[0], readout)
        for op in _DISPATCH[1:]:
            self.raw(op)

    def hub(self, pointer: int, value: int) -> None:
        """Jump through a pointer holding value to the hub at value + 1."""
        self.goto(pointer, after_hub=value + 2)
        self.raw("j")
        self.d = value + 1
