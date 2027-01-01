"""Emit straight-line code that moves the data pointer over known cells."""

from __future__ import annotations

from typing import NamedTuple

from .isa import _known_write


class _UnplacedError(Exception):
    """A walk leaves the cells the planner knows: that layout has no program."""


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
        if op in "p*" and cell >= len(self.mem):
            raise _UnplacedError
        if op == "/":
            self.a = None
        elif op in "p*":
            self.a = self.mem[cell] = _known_write(op, self.a, self.mem[cell])

    def route(self, target: int) -> str:
        """Return the shortest walk to target, jumping where a word is known."""
        mem, size = self.mem, len(self.mem)
        came: dict[int, tuple[int, str] | None] = {self.d: None}
        # The cells grow as they are read: a breadth-first pass.
        # ``o`` before ``j``, each cell once: the walk is the first shortest.
        for cell in (cells := [self.d]):
            if cell == target:
                break
            after = cell + 1
            if after <= size and after not in came:
                came[after] = cell, "o"
                cells.append(after)
            if cell < size and (word := mem[cell]) is not None:
                after = word + 1
                if after <= size and after not in came:
                    came[after] = cell, "j"
                    cells.append(after)
        walk = []
        at = came[target]
        while at is not None:
            walk.append(at[1])
            at = came[at[0]]
        return "".join(reversed(walk))

    def goto(self, target: int) -> None:
        """Move D to target."""
        for op in self.route(target):
            self.raw(op)
        self.d = target

    def op(self, op: str, target: int) -> None:
        """Move D to target and emit the operation."""
        self.goto(target)
        self.raw(op)


class _Jump(NamedTuple):
    """A cell whose word, rotated ``turns`` times, leads to a piece up to ``end``."""

    cell: int
    turns: int
    end: int


#: Commands before a piece's end from which each place to leave is tried.
_NEAR = 300


class _Pieces(_Planner):
    """Emit code in pieces: ``i`` leaves each for the next while ``A`` is not needed.

    That is before a rotation or a read, so a piece ends at the last of those whose
    jump still fits, and what was emitted past it goes into the next piece.  There a
    walk over the jump's cell rotates it for nothing.
    """

    def __init__(
        self, start: int, d: int, mem: list[int | None], end: int, jumps: list[_Jump]
    ) -> None:
        super().__init__(start, d, mem)
        self.end, self.jumps = end, jumps
        self.turns = jumps[0].turns if jumps else 0
        self.mark: tuple[int, int, list[int | None], int] | None = None
        self.since: list[tuple[str, int | None]] = []

    def step(self, op: str, target: int | None = None) -> None:
        """Emit ``op``, over ``target`` if it names one, leaving the piece before."""
        if op in "*/" and self.c + _NEAR > self.end and self.jumps:
            if self._leaves_by() > self.end:
                self._move()
            self.mark, self.since = (self.c, self.d, self.mem.copy(), self.turns), []
        self.since.append((op, target))
        self._plain(op, target)

    def close(self) -> bool:
        """End the program; return whether every piece ends in time."""
        while self.c > self.end and self.jumps:
            self._move()
        return self.c <= self.end

    def _plain(self, op: str, target: int | None) -> None:
        for walked in "" if target is None else self.route(target):
            word = self.mem[self.d]
            if self.turns and op == "*" and walked == "o" and self._at_jump():
                # The walk crosses the jump's word: turn it on the way.
                self.turns -= 1
                self.raw("*")
            else:
                self.raw(walked)
            if walked == "j":
                assert word is not None
                self.d = word + 1
        self.raw(op)

    def _at_jump(self) -> bool:
        return self.d == self.jumps[0].cell

    def _leaves_by(self) -> int:
        """Return the cell past the jump, were it made here."""
        trial = _Planner(self.c, self.d, self.mem.copy())
        self._jump(trial)
        return trial.c

    def _jump(self, main: _Planner) -> None:
        cell = self.jumps[0].cell
        for _ in range(self.turns):
            _Planner.op(main, "*", cell)
        main.goto(cell)
        main.raw("i")

    def _move(self) -> None:
        """Go back to the last place to leave and emit the rest in the next piece."""
        if self.mark is None:
            # The piece is too short to leave: no program.
            self.end, self.jumps, self.turns = 0, [], 0
            return
        c, self.d, self.mem, self.turns = self.mark
        self.code = {cell: op for cell, op in self.code.items() if cell < c}
        self.c = c
        self._jump(self)
        cell, _, self.end = self.jumps.pop(0)
        word = self.mem[cell]
        assert word is not None
        self.c, self.turns = word + 1, self.jumps[0].turns if self.jumps else 0
        self.mark = self.c, self.d, self.mem.copy(), self.turns
        for op, target in self.since:
            self._plain(op, target)
