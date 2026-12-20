"""Execution and workspace of the generated Suffolk layouts."""

import re
from collections.abc import Iterator
from itertools import product
from typing import NamedTuple


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count the prefix through the first read, where the next pass sees EOF."""
    return {"R": program.index(",") + 1}


def _read(cell: int) -> str:
    return ">" * cell + "<"


def _write(cell: int) -> str:
    return ">" * cell + "!"


def _split_sweep(program: str) -> tuple[str, list[str], str]:
    """Find the rounds between the counter reset and the two output folds."""
    cells: tuple[int, ...] = (3, 4, 5, 6)
    end = program.rfind(_write(3) * 6 + _read(2) + _read(6) + _write(3))
    if end < 0:
        cells = (3, 4, 5)
        after = _read(5) + _write(4) + _read(3) + _write(3) + _read(2)
        first = _read(3) + _write(2)
        end = max(program.rfind(first + extra + after) for extra in ("", _write(4)))
    reset = "".join(_read(i) + _read(1) + _write(i) for i in cells)
    start = program.rindex(reset, 0, end) + len(reset)
    rounds = program[start:end].split(_read(1) + _write(0))
    # Writes without a guard set row 0's counts after the last round.
    events = re.match(r"(?:<>{2,6}!)*", rounds[-1])
    assert events
    tail = rounds[-1][events.end() :]
    rounds[-1] = events[0]
    return program[:start], rounds, tail + program[end:]


class _Op(NamedTuple):
    cell: int
    command: str
    repeat: int = 1


def _ops(source: str) -> list[_Op]:
    """Collapse runs of one command on one cell."""
    ops: list[_Op] = []
    pointer = 0
    for match in re.finditer(r">*[<!,.]", source):
        pointer += len(match[0]) - 1
        command = match[0][-1]
        if ops and command in "<!" and ops[-1][:2] == (pointer, command):
            ops[-1] = _Op(pointer, command, ops[-1].repeat + 1)
        else:
            ops.append(_Op(pointer, command))
        if command in "<!":
            pointer = 0
    return ops


def _bits(value: int) -> int:
    return value.bit_length() or 1


def _tape_bits(tape: list[int]) -> int:
    return sum(map(_bits, tape))


class _SweepState:
    """Mutable tape and the two input-dependent peak widths."""

    def __init__(self) -> None:
        self.tape = [0]
        self.acc = 0
        self.tape_peak = self.acc_peak = 1

    def walk(self, ops: list[_Op], reads: Iterator[int]) -> None:
        for cell, command, repeat in ops:
            self.tape.extend([0] * (cell + 1 - len(self.tape)))
            self.tape_peak = max(self.tape_peak, _tape_bits(self.tape))
            if command == "<":
                self.acc += repeat * self.tape[cell]
            elif command == "!":
                # Only the first write of a run sees an accumulator.
                after = max(0, self.tape[cell] + 1 - self.acc)
                self.tape[cell] = after + repeat - 1
                self.acc = 0
                self.tape_peak = max(self.tape_peak, _tape_bits(self.tape))
            elif command == ",":
                value = next(reads, None)
                self.acc = 0 if value is None else self.acc + value
            self.acc_peak = max(self.acc_peak, _bits(self.acc))

    def sweep(
        self, height: int, first_event: int, counts: list[tuple[int, ...]]
    ) -> None:
        countdown = self.tape[0]
        # Only rounds at or after the countdown reaches zero add events.
        self.acc_peak = max(
            self.acc_peak, _bits(max(countdown - first_event, 2 * (height > 1)))
        )
        self.tape[0] = max(0, countdown + 1 - height)
        self.tape[2 : 2 + len(counts[0])] = counts[countdown]
        # The initial tape covers the positive-countdown phase. After
        # zero, the counters grow monotonically to this final tape.
        self.tape_peak = max(self.tape_peak, _tape_bits(self.tape))


def _sweep_peaks(program: str) -> int:
    reader, rounds, fold = _split_sweep(program)
    # Cell 6 is the quarter sweep's fifth counter, and else a top bit.
    tallies = [0] * (5 if reader.endswith(_write(6)) else 4)
    counts = [tuple(tallies)]
    for text in reversed(rounds):
        for update in re.finditer(r"<>{2,6}!", text):
            tallies[len(update[0]) - 4] += 1
        counts.append(tuple(tallies))
    counts.reverse()
    first_event = next((i for i, text in enumerate(rounds) if text), len(rounds))

    # The omitted reads clear scratch in either ASCII case. Their two
    # possible accumulator values have the same six-bit width.
    used = [
        reader.endswith("<" + "!" * 48 + ",", 0, m.end())
        for m in re.finditer(",", reader)
    ]
    prefix = _ops(reader)
    suffix = _ops(fold + reader[: reader.index(",") + 1])
    best = 0
    for row in product((48, 49), repeat=sum(used)):
        inputs = iter(row)
        state = _SweepState()
        state.walk(prefix, (next(inputs) if kept else 48 for kept in used))
        state.sweep(len(rounds), first_event, counts)
        state.walk(suffix, iter(()))
        best = max(best, state.tape_peak + state.acc_peak)
    return best


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Sum component peaks on each feasible row, including the EOF prefix."""
    pointer = max(len(match[0]) for match in re.finditer(r">+", program))
    fixed = _bits(len(program) - 1) + _bits(pointer) + _bits(n) + 1
    if program.startswith("!" + ",!" * (n - 1) + "<!<<!,!"):
        return {"W": fixed + 13}
    if program.startswith("!>>><"):
        checked = program[program.rindex(",") + 2] == ">"
        # At output setup cell 0 holds 48 alongside the full Boolean
        # tape. A checked final 1 can also leave 2 in the read temporary.
        return {"W": fixed + pointer + 1 + 5 + checked + 6}
    return {"W": fixed + _sweep_peaks(program)}
