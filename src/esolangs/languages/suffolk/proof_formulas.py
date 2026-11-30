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


def _split_sweep(program: str, n: int) -> tuple[str, list[str], str]:
    """Find the rounds between the counter reset and the two output folds."""
    after = _read(5) + _write(4) + _read(3) + _write(3) + _read(2)
    first = _read(3) + _write(2)
    end = max(program.rfind(first + extra + after) for extra in ("", _write(4)))
    if program[:end].endswith("!" + _write(2)):
        end -= len(_write(2))
    reset = (
        _read(6) + _write(7)
        if n < 11
        else "".join(_read(i) + _read(1) + _write(i) for i in (3, 4, 5))
    )
    start = program.rindex(reset, 0, end) + len(reset)
    return (
        program[:start],
        program[start:end].split(_read(1) + _write(0)),
        program[end:],
    )


class _Op(NamedTuple):
    cell: int
    command: str
    repeat: int = 1


def _ops(source: str) -> list[_Op]:
    """Collapse long countdown builds into repeated read-and-write pairs."""
    tokens = []
    pointer = 0
    for match in re.finditer(r">*[<!,.]", source):
        pointer += len(match[0]) - 1
        command = match[0][-1]
        tokens.append((pointer, command))
        if command in "<!":
            pointer = 0
    ops = []
    i = 0
    while i < len(tokens):
        cell, command = tokens[i]
        i += 1
        if command == "<" and cell and i < len(tokens) and tokens[i] == (0, "!"):
            after = i + 1
            while tokens[after : after + 2] == [(cell, "<"), (0, "!")]:
                after += 2
            ops.append(_Op(cell, "pair", 1 + (after - i) // 2))
            i = after
        else:
            ops.append(_Op(cell, command))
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
            if command == "pair":
                delta = 1 - self.tape[cell]
                first = max(0, self.tape[0] + delta - self.acc)
                final = max(0, first + (repeat - 1) * delta)
                # After the first pair, the read value is fixed; every
                # later write moves monotonically toward the endpoint.
                other = _tape_bits(self.tape) - _bits(self.tape[0])
                self.tape_peak = max(self.tape_peak, other + _bits(max(first, final)))
                self.acc_peak = max(self.acc_peak, _bits(self.acc + self.tape[cell]))
                self.tape[0], self.acc = final, 0
            elif command == "<":
                self.acc += self.tape[cell]
            elif command == "!":
                self.tape[cell] = max(0, self.tape[cell] + 1 - self.acc)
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
        self.tape[2:6] = counts[countdown]
        # The initial tape covers the positive-countdown phase. After
        # zero, the four counters grow monotonically to this final tape.
        self.tape_peak = max(self.tape_peak, _tape_bits(self.tape))


def _sweep_peaks(n: int, program: str) -> int:
    reader, rounds, fold = _split_sweep(program, n)
    tallies = [0, 0, 0, 0]
    counts = [tuple(tallies)]
    for text in reversed(rounds):
        for update in re.finditer(r"<>{2,5}!", text):
            tallies[len(update[0]) - 4] += 1
        counts.append(tuple(tallies))
    counts.reverse()
    first_event = next((i for i, text in enumerate(rounds) if text), len(rounds))

    # The omitted reads clear scratch in either ASCII case. Their two
    # possible accumulator values have the same six-bit width.
    if n < 11:
        used = [
            reader.endswith("<" + "!" * 48 + ",", 0, m.end())
            for m in re.finditer(",", reader)
        ]
    else:
        used = [m[0] == ">>," for m in re.finditer(r">*,", reader)]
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
    return {"W": fixed + _sweep_peaks(n, program)}
