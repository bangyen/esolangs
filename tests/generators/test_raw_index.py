"""Every form :func:`add` and brainfuck's input reader race, run directly.

``add`` has up to 126 outcomes and the reader 4, a function of n alone; forcing
each through whole programs took the brainfuck and oBrainfuck race tests past
their 30-minute ceiling (2026-12-20), so the race test leaves both sites here.
"""

from itertools import product

import pytest

from esolangs.generation.raw_index import add_forms
from esolangs.languages.brainfuck.generator import bits_forms


def _run(code: str, tape: list[int], head: int, data: bytes = b"") -> int:
    """Run ``+-<>[],`` on 8-bit wrapping cells; return the head."""
    jumps: dict[int, int] = {}
    stack = []
    for at, op in enumerate(code):
        if op == "[":
            stack.append(at)
        elif op == "]":
            start = stack.pop()
            jumps[start], jumps[at] = at, start
    at = 0
    while at < len(code):
        op = code[at]
        if op in "+-":
            tape[head] = (tape[head] + (1 if op == "+" else -1)) % 256
        elif op in "<>":
            head += 1 if op == ">" else -1
        elif op == ",":
            tape[head], data = data[0], data[1:]
        elif (op == "[" and not tape[head]) or (op == "]" and tape[head]):
            at = jumps[at]
        at += 1
    return head


@pytest.mark.parametrize("gap", [1, 2, pytest.param(5, marks=pytest.mark.medium)])
def test_every_add_form_adds(gap: int) -> None:
    for amount in range(-128, 128):
        for form in add_forms(amount, gap):
            for value in (0, 127, 128, 255):
                tape = [value] + [0] * gap
                assert _run(form, tape, 0) == 0, (amount, gap, form)
                assert tape == [(value + amount) % 256] + [0] * gap, (amount, form)


def test_every_bits_form_reads_bits() -> None:
    for n in range(1, 9):
        for form in bits_forms(n):
            for row in product((0, 1), repeat=n):
                tape = [0] * (2 * n + 1)
                head = _run(form, tape, 0, bytes(48 + bit for bit in row))
                assert head == 2 * n - 2, (n, form)
                assert tape[::2][:n] == list(row), (n, form, row)
                assert not any(tape[1::2]), (n, form, row)
                assert not tape[2 * n], (n, form, row)
