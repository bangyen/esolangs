"""Thue Boolean program generator: a marker an input halves one table.

The state is ``L``, a marker an input, and the table, ``a`` or ``b`` a row, or a
symbol that stands for ``k`` rows and expands.  The last marker reads a line once a
letter stands beside it.  The digit read walks right: a ``0`` keeps the first of each
pair and a ``1`` the second, each turning into the other a letter on, and leaves the
kept ones behind for the next marker.  Rows stand bit-reversed, since pairs differ in
the *least* significant index bit and inputs arrive most significant first.  A letter
beside ``L`` is the answer.

Thue draws which rewrite to make, and several digits and symbols may move at once.
No two left sides can share a character and one line at most waits to be read, so
every order gives the same answer (docs/proofs/thue-order.md).

A table few states answer is walked instead, two rules a state
(:mod:`esolangs.languages.thue.walk`, [ablations.state_machine]), and one that
depends only on how many inputs are 1 is counted, read in any order
(:mod:`esolangs.languages.thue.symmetric`, [ablations.symmetric_20261229]).

Size:
    O(T/k) symbols and a rule a distinct one, O(n) more; n=4 random 1847: 95 chars,
    n=10 random 1847: 481 chars, n=10 and: 53 chars, n=8 parity: 50 chars, n=8 and:
    51 chars.  Constants use n+35 chars, 2n+1 rewrites and 8(n+2)+bl(2n) written bits.
"""

from __future__ import annotations

from math import isqrt
from string import ascii_letters
from typing import NamedTuple

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.thue.symmetric import symmetric
from esolangs.languages.thue.walk import walked
from esolangs.runtime._program import Program

#: Rows are ``a``/``b``, never an input line's ``0``/``1``.
_RULES = (
    # ``M`` waits for a letter, so the marker before it has read and passed.
    "Ma::=Ia",
    "Mb::=Ib",
    "I::=:::",
    "0a::=a1",
    "0b::=b1",
    "1a::=0",
    "1b::=0",
    "La::=~0",
    "Lb::=~1",
)
#: An ignored input's marker ``S`` puts an ``N`` behind its digit, which drops both.
_SKIPS = ("Sa::=INa", "Sb::=INb", "0N::=", "1N::=")
_PAIRS = {"aa": "c", "ab": "d", "ba": "e", "bb": "f"}

#: Rows a symbol may stand for.
_SIZES = range(1, 9)
#: Symbols past the pairs': no table, control, chunk-name or syntax character.
_SYMBOLS = "23456789!\"#$%&'()*+,-./;<>?@[\\]^_`{|}"
#: Chunk-name symbols: no table or control symbol.
_NAMES = "".join(c for c in ascii_letters if c not in "abcdefLMISN")


class _Layout(NamedTuple):
    rules: tuple[str, ...]
    state: str


def _pairs(rows: str) -> str:
    """Return ``rows`` with every two as one letter."""
    return "".join(
        _PAIRS.get(two := rows[at : at + 2], two) for at in range(0, len(rows), 2)
    )


def _packed(rows: str, size: int) -> _Layout:
    """Return ``rows`` at ``size`` a symbol, and the rules that expand them.

    The rows past the last that fill its symbol are read by no input.
    """
    if size == 1:
        return _Layout((), rows)
    rows += "a" * (-len(rows) % size)
    blocks = [rows[at : at + size] for at in range(0, len(rows), size)]
    names = {
        block: _SYMBOLS[k] if k < len(_SYMBOLS) else chr(0x100 + k - len(_SYMBOLS))
        for k, block in enumerate(dict.fromkeys(blocks))
    }
    rules = [f"{name}::={_pairs(block)}" for block, name in names.items()]
    if size == 2:
        names, rules = _PAIRS, []
    text = "".join(names[block] for block in blocks)
    held = text if size == 2 else "".join(map(_pairs, names))
    rules += [f"{name}::={two}" for two, name in _PAIRS.items() if name in held]
    return _Layout(tuple(rules), text)


def _layouts(truth_table: str) -> list[_Layout]:
    """Return a layout a symbol size, of every input and of the essential ones."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    kinds: list[tuple[tuple[str, ...], str, str]] = [(_RULES, "M" * n, truth_table)]
    if len(essential) < n:
        markers = "".join("SM"[i in essential] for i in reversed(range(n)))
        table = read_at(truth_table, essential, n)
        kinds.append((_RULES + _SKIPS, markers, table))
    return [
        _Layout(rules + packed.rules, f"L{markers}{packed.state}")
        for rules, markers, table in kinds
        for packed in (_packed(_thue_entries(table), size) for size in _SIZES)
    ]


def _chunk_marker(index: int, digits: int, alphabet: str) -> str:
    """Return a fixed-width name containing no table or control symbol."""
    name = []
    for _ in range(digits):
        index, digit = divmod(index, len(alphabet))
        name.append(alphabet[digit])
    return "".join(reversed(name))


def _width_limit(width: int | None) -> int | None:
    """Return ``width`` when it constrains the layout, else ``None``."""
    return width if width and width > 0 else None


def _constant(inputs: int, bit: str, width: int | None) -> str:
    """Read a queue, restoring its marker after each input, then print."""
    rules = ["SR::=:::", "0::=R", "1::=R", f"LR::=~{bit}"]
    state = "L" + "S" * inputs + "R"
    if width is not None and len(state) > max(8, width):
        alphabet = "".join(c for c in ascii_letters if c not in "LSR")
        digits = _marker_digits(inputs, len(alphabet))
        payload = max(1, max(8, width) - 2 * digits - 3)
        for index, offset in enumerate(range(0, inputs, payload)):
            name = _chunk_marker(index, digits, alphabet)
            following = (
                _chunk_marker(index + 1, digits, alphabet)
                if offset + payload < inputs
                else "R"
            )
            rules.append(f"{name}::=" + "S" * min(payload, inputs - offset) + following)
        # R appears only after the unique expansion marker has finished.
        state = "L" + _chunk_marker(0, digits, alphabet)
    return "\n".join([*rules, "::=", state])


def thue(truth_table: str, width: int | None = None) -> str:
    """Return a Thue program computing ``truth_table``.

    Reads ``n`` lines, one ``0``/``1`` per input in table order, and prints
    the answer digit.  The layout nearest the width is taken, then the shortest;
    narrow ones expand named chunks of the state.
    """
    return _render(truth_table, width)


def _render(
    truth_table: str, width: int | None, *, layouts: list[_Layout] | None = None
) -> str:
    """Render the best fit, reusing the balanced request's layouts."""
    n = _validate_truth_table(truth_table)
    limit = _width_limit(width)
    constant = None
    if (bit := constant_output(truth_table)) is not None:
        constant = _constant(n, bit, limit)
        if limit is None or n > 3 or grid_width(constant) <= limit:
            return constant
    if layouts is None:
        layouts = _layouts(truth_table)
    programs = [_written(layout, limit) for layout in layouts]
    walk = walked(truth_table, n, essential_inputs(truth_table, n))
    programs += filter(None, (walk, constant, symmetric(truth_table, n)))

    def overshoot(program: str) -> int:
        return 0 if limit is None else max(0, grid_width(program) - limit)

    return min(programs, key=lambda program: (overshoot(program), len(program)))


def _written(layout: _Layout, limit: int | None) -> str:
    """Return the program, its state in named chunks where it is over ``limit``.

    A chunk's name turns into the chunk and the next name.
    """
    rules, state = layout
    if limit is None or len(state) <= limit:
        return "\n".join([*rules, "::=", state])
    digits = _marker_digits(len(state), len(_NAMES))
    # Payload covers its names' overhead, keeping even the narrowest source O(T).
    payload = max(digits, limit - 2 * digits - 3)
    chunks = [state[at : at + payload] for at in range(0, len(state), payload)]
    names = [_chunk_marker(k, digits, _NAMES) for k in range(len(chunks))]
    lines = [
        f"{name}::={chunk}{after}"
        for name, chunk, after in zip(names, chunks, [*names[1:], ""], strict=True)
    ]
    return "\n".join([*rules, *lines, "::=", names[0]])


def _thue_entries(truth_table: str) -> str:
    """Return the table as ``a``/``b`` entries in bit-reversed row order."""
    length = len(truth_table)
    # Increment the row counter in bit-reversed order.
    entries = []
    row = 0
    for _ in range(length):
        entries.append("ab"[truth_table[row] == "1"])
        carry = length >> 1
        while row & carry:
            row ^= carry
            carry >>= 1
        row |= carry
    return "".join(entries)


def _marker_digits(length: int, base: int) -> int:
    """Return the name length, in ``base``-letter symbols, covering the table."""
    digits, capacity = 1, base
    while capacity < length:
        digits += 1
        capacity *= base
    return digits


def balance_thue(truth_table: str, default: str | None = None) -> str:
    """Balance each layout's chunks at their quadratic crossing.

    H = R + ceil(S/p) for R fixed lines and S characters of state, and above the
    rule floor W = p+2d+3.  W = CELL_ASPECT*H is quadratic in p.
    """
    layouts = _layouts(truth_table)
    if default is None:
        default = _render(truth_table, None, layouts=layouts)
    candidates = [default, _render(truth_table, 1, layouts=layouts)]
    for layout in layouts:
        size = len(layout.state)
        overhead = 2 * _marker_digits(size, len(_NAMES)) + 3
        offset = CELL_ASPECT * (len(layout.rules) + 2) - overhead
        root = (isqrt(offset * offset + 4 * CELL_ASPECT * size) + offset) // 2
        candidates += [_written(layout, None), _written(layout, root + overhead)]
    return min(candidates, key=balance_score)


def thue_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_thue(request.table)
    return thue(request.table, request.width)


def thue_balance_request(request: BalanceRequest) -> Program:
    """Balance source emitted by a replacement entrypoint."""
    return balance_thue(request.table, request.text_source())
