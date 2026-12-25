"""Emit straight-line code that moves the data pointer over known cells."""

from __future__ import annotations

from .isa import _known_write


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

    def _route(self, target: int) -> str:
        """Return the shortest walk to target, jumping where a word is known."""
        routes = {self.d: ""}
        # The cells grow as they are read: a breadth-first pass.
        for cell in (cells := [self.d]):
            if cell == target:
                break
            word = self.mem[cell] if cell < len(self.mem) else None
            steps = {cell + 1: "o"}
            if word is not None:
                steps.setdefault(word + 1, "j")
            for after, op in steps.items():
                if after not in routes and after <= len(self.mem):
                    routes[after] = routes[cell] + op
                    cells.append(after)
        return routes[target]

    def goto(self, target: int) -> None:
        """Move D to target."""
        for op in self._route(target):
            self.raw(op)
        self.d = target

    def op(self, op: str, target: int) -> None:
        """Move D to target and emit the operation."""
        self.goto(target)
        self.raw(op)
