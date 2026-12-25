"""Emit straight-line code that moves the data pointer over known cells."""

from __future__ import annotations

from .isa import _SOURCE_BYTES, _known_write


class _Planner:
    """Emit known D transitions and track words written through D."""

    def __init__(self, start: int, d: int, mem: list[int | None]) -> None:
        self.code: dict[int, str] = {}
        self.c, self.d = start, d
        self.a: int | None = 0
        self.mem = mem

    def raw(self, op: str) -> None:
        """Emit an instruction and update the tracked data word and A."""
        self.code[self.c] = op
        self.c += 1
        cell, self.d = self.d, self.d + 1
        if op == "/":
            self.a = None
        elif op in "p*":
            self.a = self.mem[cell] = _known_write(op, self.a, self.mem[cell])

    def _hop(self, start: int, target: int) -> str | None:
        """Return the shortest walk to target with at most one jump."""
        routes = ["o" * (target - start)] if start <= target else []
        for source in range(start, len(self.mem)):
            value = self.mem[source]
            if value is not None and _SOURCE_BYTES.start <= value < target:
                routes.append("o" * (source - start) + "j" + "o" * (target - value - 1))
        return min(routes, key=len, default=None)

    def _route(self, target: int) -> str:
        """Return the walk to target, by way of a lower cell if no jump reaches it."""
        if (direct := self._hop(self.d, target)) is not None:
            return direct
        routes = []
        for source in range(self.d, len(self.mem)):
            value = self.mem[source]
            if value is not None and _SOURCE_BYTES.start <= value < self.d:
                rest = self._hop(value + 1, target)
                if rest is not None:
                    routes.append("o" * (source - self.d) + "j" + rest)
        return min(routes, key=len)

    def goto(self, target: int) -> None:
        """Move D to target."""
        for op in self._route(target):
            self.raw(op)
        self.d = target

    def op(self, op: str, target: int) -> None:
        """Move D to target and emit the operation."""
        self.goto(target)
        self.raw(op)
