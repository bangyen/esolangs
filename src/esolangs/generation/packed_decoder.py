"""Shared packed subtract-and-branch decoder with constant folding."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from functools import cache
from typing import NamedTuple

from esolangs.generation.bit_lookup import bit_lookup, pair_lookup
from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.projection import input_weights


def _sbleq_constant(inputs: int, bit: str, *, direct: bool = False) -> str:
    """Read every input and print a literal from an unused third cell."""
    # The reader writes into executed cell 0; the variant discards the write to -2:
    # subtracting cell 0's -2 keeps each ASCII read positive, so it falls through.
    cells = [-1 if direct else -2, 0, 0] * inputs
    literal = 3 * inputs + 2
    output = (literal, -1) if direct else (-3, literal)
    if literal < 10:
        cells.extend((*output, _ASCII_ZERO + int(bit)))
    else:
        # Input never branches (direct), or its result stays positive (S*bleq).
        cells[2] = _ASCII_ZERO + int(bit)
        cells.extend((2, -1, 0) if direct else (-3, 2, 0))
    return " ".join(map(str, cells))


@cache
def _chunk_shift(m: int) -> int:
    """Return ``k``: a chunk packs ``2^k`` rows of a table over ``m`` inputs.

    The smallest power of two >= ``m``, doubled once or twice where the chunks
    saved outweigh the longer power table; more would not keep steps O(m).
    """
    least = (m - 1).bit_length() if m > 1 else 0

    def chars(k: int) -> int:
        # A literal is a minus sign, its digits and a separator.
        def literal(bits: int) -> int:
            return 2 + Decimal((1 << bits) - 1).adjusted() + 1

        powers = sum(literal(bits) for bits in range(1, (1 << k) + 1))
        return (1 << (m - k)) * literal(1 << k) + powers

    return min(range(least, min(least + 2, m) + 1), key=chars)


class _Loads(NamedTuple):
    """Instruction indices whose operands are patched once addresses are known."""

    chunk: int
    pow_load: int
    pow_inc: int


class _Assembler:
    """Subtract-and-branch instructions over named cells, with labels."""

    def __init__(self) -> None:
        self.instructions: list[tuple[int | str, int | str, str]] = []
        self.labels: dict[str, int] = {}

    def mark(self, name: str) -> None:
        self.labels[name] = len(self.instructions)

    def emit(self, a: int | str, b: int | str, target: str = "next") -> int:
        self.instructions.append((a, b, target))
        return len(self.instructions) - 1

    def jump(self, target: str) -> None:
        self.emit("ZERO", "ZERO", target)

    def clear(self, dst: str) -> None:
        self.emit(dst, dst)

    def increment(self, dst: int | str) -> None:
        self.emit(dst, "NEGONE")

    def add(self, dst: str, src: str) -> None:
        self.clear("NEG")
        self.emit("NEG", src)
        self.emit(dst, "NEG")

    def copy(self, dst: str, src: str) -> None:
        self.clear(dst)
        self.add(dst, src)

    def branch_positive(self, cell: str, positive: str, zero: str) -> None:
        # A positive result falls through; zero branches through c.
        self.emit(cell, "ZERO", zero)
        self.jump(positive)


def _packed_nonconstant(
    truth_table: str, total: int, *, direct: bool, race_bits: bool = False
) -> str:
    """Emit a linear-size packed-table decoder for a nonconstant table.

    An ignored input is read into ``TMP``, which the next read overwrites,
    and never joins the index; the table is packed over the rest, so its
    chunks hold one bit per essential input.
    A bank storing each equal payload once (two instructions resolve a
    reference) never won on 30 random tables per n=2..12, either variant, and
    won only parity at n=12 (direct), by 7.4%; it was removed.
    """
    weights, projected = input_weights(truth_table, total)
    if any(weights):
        truth_table = projected
    else:
        weights = tuple(1 << i for i in reversed(range(total)))
    n = sum(map(bool, weights))
    lookups = []
    if race_bits:
        lookups.append(bit_lookup(weights, truth_table, direct=direct))
        if n >= 2:
            lookups.append(pair_lookup(weights, truth_table, direct=direct))
    if race_bits and total <= (9 if direct else 10):
        # Even the shortest packed payload exceeds the projected bit image
        # throughout this range (see the packed source-size proof).
        return min(lookups, key=len)
    packed = _packed_image(truth_table, weights, n, direct=direct)
    return min([packed, *lookups], key=len)


def _packed_image(
    truth_table: str, weights: Sequence[int], n: int, *, direct: bool
) -> str:
    k = _chunk_shift(n)
    p = 1 << k
    chunks = [
        -int(truth_table[start : start + p], 2)
        for start in range(0, len(truth_table), p)
    ]
    pows = [-(1 << j) for j in range(p - 1, -1, -1)]
    asm = _Assembler()
    _emit_reads(asm, weights, direct=direct)
    loads = _emit_decode(asm, direct=direct)
    values = _cell_values(n, direct=direct)
    layout = _direct_layout if direct else _indirect_layout
    memory, address, pow_base, chunk_base = layout(asm, [*values], pows, len(chunks))
    for name, value in values.items():
        memory[address[name]] = value
    for index, value in enumerate(pows):
        memory[pow_base + index] = value
    for index, value in enumerate(chunks):
        memory[chunk_base + index] = value
    del chunks
    _patch_loads(memory, loads, direct=direct)
    if not direct:
        # The last assembled instruction branches through its own target
        # cell. Send it to a positive subtraction after the packed data.
        target_cell = memory[3 * len(asm.instructions) - 1]
        memory[target_cell] = len(memory)
        memory.extend((address["ONE"], address["ZERO"], target_cell))
    return _render(memory)


def _render(memory: list[int]) -> str:
    """Join the memory image in slices, so no full string list is held.

    The flat ``" ".join(map(str, memory))`` materialises one string per
    cell -- at the n = 26 witness that is 2.6M strings, ~190 MB beside
    the image itself.  Slices of 2**15 cells cap the transient at one
    slice's strings plus the joined output.
    """
    step = 1 << 15
    if len(memory) <= step:
        return " ".join(map(str, memory))
    return " ".join(
        " ".join(map(str, memory[start : start + step]))
        for start in range(0, len(memory), step)
    )


def _cell_values(n: int, *, direct: bool) -> dict[str, int]:
    """Return the decoder's named cells and their initial values, in layout order."""
    values: dict[str, int] = {
        "ZERO": 0,
        "ONE": 1,
        "NEGONE": -1,
        "NEG48": -_ASCII_ZERO,
        "POS48": _ASCII_ZERO,
        "N": n,
        "TMP": 0,
        "BIT": 0,
        "NEG": 0,
        "CHUNK_IDX": 0,
        "BIT_IDX": 0,
        "TABLE": 0,
        "OUT": _ASCII_ZERO,
    }
    if not direct:
        del values["POS48"]
    return values


def _emit_reads(asm: _Assembler, weights: Sequence[int], *, direct: bool) -> None:
    """Read every input, splitting essential bits into ``CHUNK_IDX`` and ``BIT_IDX``."""
    m = sum(map(bool, weights))
    split = m - _chunk_shift(m)
    seen = 0
    if direct:
        for weight in weights:
            asm.mark("last_read")
            asm.emit("TMP", "INPUT")
            if not weight:
                continue
            asm.emit("TMP", "POS48")
            target = "CHUNK_IDX" if seen < split else "BIT_IDX"
            asm.add(target, target)
            asm.add(target, "TMP")
            seen += 1
        return
    # Read ASCII bits once and form their chunk and bit indices.
    for weight in weights:
        asm.clear("TMP")
        asm.emit("TMP", -2)
        if not weight:
            continue
        asm.emit("TMP", "NEG48")
        asm.clear("BIT")
        asm.emit("BIT", "TMP")
        target = "CHUNK_IDX" if seen < split else "BIT_IDX"
        asm.add(target, target)
        asm.add(target, "BIT")
        seen += 1


def _emit_decode(asm: _Assembler, *, direct: bool) -> _Loads:
    """Index ``CHUNK_IDX`` directly and extract bit ``BIT_IDX`` in O(n) steps."""
    asm.mark("decode")
    asm.add("LOAD_OP", "CHUNK_IDX")
    asm.clear("TABLE")
    asm.mark("chunk_load")
    chunk = asm.emit("TABLE", "CHUNK0")
    asm.increment("BIT_IDX")

    asm.mark("bit_loop")
    asm.clear("BIT")
    asm.clear("TMP")
    pow_load = asm.emit("TMP", "POW0")
    asm.emit("TABLE", "TMP", "le_zero")
    asm.increment("BIT")
    asm.jump("after_bit")

    asm.mark("le_zero")
    asm.clear("NEG")
    asm.emit("NEG", "TABLE")
    asm.emit("NEG", "ZERO", "is_zero")
    asm.add("TABLE", "TMP")
    asm.jump("after_bit")

    asm.mark("is_zero")
    asm.increment("BIT")

    asm.mark("after_bit")
    asm.emit("BIT_IDX", "ONE", "output")
    pow_inc = asm.emit(0, "NEGONE")
    asm.jump("bit_loop")

    asm.mark("output")
    asm.add("OUT", "BIT")
    asm.emit("OUTPUT" if direct else -3, "OUT")
    asm.jump("halt")
    return _Loads(chunk, pow_load, pow_inc)


class DirectLayout(NamedTuple):
    """Absolute locations used by the direct packed decoder and its space proof."""

    cells: dict[str, int]
    pows: int
    chunks: int
    reader: int
    decoder: int
    chunk_load: int
    pow_load: int
    pow_inc: int
    last_instruction: int

    @classmethod
    def at(
        cls, asm: _Assembler, names: list[str], base: int, pow_count: int
    ) -> DirectLayout:
        """Resolve assembler labels and named cells into absolute addresses."""
        addresses = {name: base + i for i, name in enumerate(names)}
        pows = base + len(names)
        return cls(
            addresses,
            pows,
            pows + pow_count,
            3 * asm.labels["last_read"],
            3 * asm.labels["decode"],
            3 * asm.labels["chunk_load"],
            3 * asm.labels["pow_load"] if "pow_load" in asm.labels else 0,
            0,
            3 * (len(asm.instructions) - 1),
        )


def _direct_layout(
    asm: _Assembler, cells: list[str], pows: list[int], data_count: int
) -> tuple[list[int], dict[str, int], int, int]:
    """Lay out the direct variant: literal branch targets, cells after the code."""
    base = 3 * len(asm.instructions)
    regions = DirectLayout.at(asm, cells, base, len(pows))
    address = regions.cells
    pow_base = regions.pows
    chunk_base = regions.chunks
    chunk_op = 3 * asm.labels["chunk_load"]
    memory = [0] * (chunk_base + data_count)

    def operand(value: int | str) -> int:
        if value == "CHUNK0":
            return chunk_base
        if value == "POW0":
            return pow_base
        if value == "LOAD_OP":
            return chunk_op
        if isinstance(value, str):
            return address[value]
        return value

    for i, (a, b, target) in enumerate(asm.instructions):
        c = (
            3 * (i + 1)
            if target == "next"
            else (-1 if target == "halt" else 3 * asm.labels[target])
        )
        # Byte I/O falls through, so its unused target is zero.
        if b == "INPUT":
            triple = [-1, operand(a), 0]
        elif a == "OUTPUT":
            triple = [operand(b), -1, 0]
        else:
            triple = [operand(b), operand(a), c]
        memory[3 * i : 3 * i + 3] = triple
    return memory, address, pow_base, chunk_base


def _indirect_layout(
    asm: _Assembler, cells: list[str], pows: list[int], data_count: int
) -> tuple[list[int], dict[str, int], int, int]:
    """Lay out the indirect variant: each branch goes through a target cell."""
    target_names = [f"TARGET{i}" for i in range(len(asm.instructions))]
    base = 3 * len(asm.instructions)
    address = {name: base + i for i, name in enumerate([*cells, *target_names])}
    pow_base = base + len(cells) + len(target_names)
    chunk_base = pow_base + len(pows)
    chunk_op = 3 * asm.labels["chunk_load"] + 1
    memory = [0] * (chunk_base + data_count)

    def operand(value: int | str) -> int:
        if value == "CHUNK0":
            return chunk_base
        if value == "POW0":
            return pow_base
        if value == "LOAD_OP":
            return chunk_op
        if isinstance(value, str):
            return address[value]
        return int(value)

    for i, (a, b, target) in enumerate(asm.instructions):
        c = address[target_names[i]]
        memory[c] = (
            3 * (i + 1)
            if target == "next"
            else (-1 if target == "halt" else 3 * asm.labels[target])
        )
        memory[3 * i : 3 * i + 3] = [operand(a), operand(b), c]
    return memory, address, pow_base, chunk_base


def _patch_loads(memory: list[int], loads: _Loads, *, direct: bool) -> None:
    """Point the self-modifying increment at the ``POW`` load operand."""
    source = 0 if direct else 1
    destination = 1 - source
    memory[3 * loads.pow_inc + destination] = 3 * loads.pow_load + source


def read_direct_layout(cells: list[int], inputs: int) -> DirectLayout:
    """Recover reader choices, then check the assembled operands against the image."""
    names = list(_cell_values(1, direct=True))
    base = cells[1] - names.index("TMP")
    if not 0 < base <= len(cells) - len(names) or base % 3:
        raise ValueError("invalid packed data address")
    pos48 = base + names.index("POS48")
    reads = [pc for pc in range(0, base, 3) if cells[pc] == -1]
    if len(reads) != inputs:
        raise ValueError("invalid packed reader count")
    weights = [int(cells[pc + 3] == pos48) for pc in reads]
    m = sum(weights)
    if not m:
        raise ValueError("packed decoder reads no index bits")
    k = _chunk_shift(m)
    p = 1 << k
    pows = [-(1 << j) for j in range(p - 1, -1, -1)]
    asm = _Assembler()
    _emit_reads(asm, weights, direct=True)
    loads = _emit_decode(asm, direct=True)
    regions = DirectLayout.at(asm, names, base, p)
    if base != regions.last_instruction + 3:
        raise ValueError("packed instructions do not end at the data region")
    expected, addresses, pow_base, chunks = _direct_layout(asm, names, pows, 0)
    _patch_loads(expected, loads, direct=True)
    for name, value in _cell_values(m, direct=True).items():
        expected[addresses[name]] = value
    for i, value in enumerate(pows):
        expected[pow_base + i] = value
    if cells[:chunks] != expected or len(cells) - chunks != (1 << (m - k)):
        raise ValueError(
            "packed image disagrees with its labelled instructions or data addresses"
        )
    return regions._replace(
        pow_load=3 * loads.pow_load,
        pow_inc=3 * loads.pow_inc,
    )
