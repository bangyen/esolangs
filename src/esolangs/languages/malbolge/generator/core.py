"""Hubs, stubs, label chains and the planner helpers of the digit build.

A row's table cell holds a source character ``T``; the end jump does ``j`` to
the table cell, ``j`` to the pointer cell ``T + 1``, ``j`` to the *hub*
``V + 1`` the pointer names, ``i`` through the hub to the stub it holds.
``d`` is then ``V + 2`` whatever the row.  The pointer region ``34..127``
holds the labels, but they are written last: until then the working cells
dead by that point (the setup helpers and the gadget's) sit there, where
every ``j`` through an unwritten cell lands, and the rest in the walked
cells ``128..281``.  The hubs are walked cells too: the start walk leaves
``V + 2`` holding its ``g``, where the stub's own ``j`` lands.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from esolangs.languages.malbolge.interpreter import _XLAT1, _crazy

from .emitter import _Planner
from .isa import (
    _ACTIVE,
    _ALL1,
    _CONSTS,
    _ENCODING_PERIOD,
    _ONE_OPERAND,
    _SOURCE_BYTES,
    _WORD_TRITS,
    _ZERO_OPERAND,
    _char_for,
    _first_free,
    _g,
    _progression,
    _rot,
)

#: The labels in the order their stubs are placed.
_T_HUB_LABELS = "n01x"
# Repeat over two equal halves of the encoding period. In each half,
# four pointer cells advance the label coordinate by one.
_LABEL_PERIOD = _ENCODING_PERIOD // 2
_LABEL_STEP = pow(len(_T_HUB_LABELS), -1, _LABEL_PERIOD)
_LABEL_CYCLE = "-" + _T_HUB_LABELS
_T_LABELS = "".join(
    _LABEL_CYCLE[_LABEL_STEP * t % _LABEL_PERIOD % len(_LABEL_CYCLE)]
    for t in range(_ENCODING_PERIOD)
)
#: Every stub reads the last input (a program consumes all ``n`` whatever
#: the table) and prints only after it.  ``x`` prints the character read;
#: ``0``, ``1`` and ``n`` are :func:`_operand_stub`.
_T_STUBS = {"x": "/<v"}
# Fill the word from three adjacent blocks. Put the remainder in the
# low block, and shift the reusable seed one trit up so its first
# rotation run lands it at the high end.
_BOOTSTRAP_BLOCK_TRITS, _BOOTSTRAP_REMAINDER = divmod(_WORD_TRITS, 3)
_BOOTSTRAP_LOW_TRITS = _BOOTSTRAP_BLOCK_TRITS + _BOOTSTRAP_REMAINDER
_BOOTSTRAP_W = 3**_BOOTSTRAP_LOW_TRITS - 1
_BOOTSTRAP_V = 3 * (3**_BOOTSTRAP_BLOCK_TRITS - 1)
_BOOTSTRAP_Z1 = _BOOTSTRAP_W // 2
# Distinguish the two binary-trit seeds by clearing the lowest
# non-unit trit. The constant-building operations accept either bit.
_BOOTSTRAP_Z0 = _BOOTSTRAP_Z1 - 3
# Use the ASCII inverse's upper trits to preserve the input's upper
# trits across the middle operand. At the units trit, 2 merges both
# inputs to 2, then the middle unit 1 keeps 2 and the final 2 makes 1.
# For negation all three units are binary and each flips the input.
# Place unit 1 before the middle and unit 0 after it.
_OPERAND_G = {
    "1": (_ONE_OPERAND, _ONE_OPERAND),
    "n": (_ZERO_OPERAND + 1, _ZERO_OPERAND),
}
_OPERAND_CHAIN = "K0 K2"
#: Each label's hub seed ``g``.  ``K2 K0`` takes 81 + k to 162 plus ``k``'s low
#: trits as 0 or 2, and the 0/1 swap makes that the hub: a walked cell, whose
#: next two cells it uses too.
_HUB_SEEDS = {"n": 83, "0": 88, "1": 108, "x": 95}
_HUB_CHAIN = "K2 K0"
# A printable jump lands at most at 127. The constants take the first
# two walked cells immediately above that region.
_WALKED_START = _SOURCE_BYTES.stop + 1
_T_LOW = (_WALKED_START, _WALKED_START + 1)
# The bridge in top band 7 and the lower n operand both need g = 70.
# Walk through the second occurrence, then align the reset to a period.
_SHARED_BRIDGE_SEED = _OPERAND_G["n"][0]
_LAST_REQUIRED = _progression(
    _SHARED_BRIDGE_SEED, _WALKED_START, _WALKED_START + 2 * _ENCODING_PERIOD
)[1]
_ENTRY = (_LAST_REQUIRED // _ENCODING_PERIOD + 1) * _ENCODING_PERIOD
_START_D = _char_for("j", _ENTRY) + 1
#: ``g`` values of the constant-building cells; only ``z0`` (``K0``) is read
#: after the setup.
_T_HELPERS = {
    "z1": _BOOTSTRAP_Z1,
    "z0": _BOOTSTRAP_Z0,
    "w": _BOOTSTRAP_W,
    "v": _BOOTSTRAP_V,
}
#: The helper cell each chain constant (0, all-1, all-2) names.
_K_CELL = {"K0": "z0", "K1": "all1", "K2": "all2"}
_CHAIN_A = dict(zip(_K_CELL, _CONSTS, strict=True))
#: The label each pair of table entries (``f(x=0), f(x=1)``) reads as.
_ANSWER = {"00": "0", "11": "1", "01": "x", "10": "n"}


def _main_planner(limit: int) -> _Planner:
    """Return the main-code planner, its entry ``j`` placed."""
    # ``A`` is 0 when the entry ``j`` runs: the initial walk is all nops.
    main = _Planner(_ENTRY + 1, _START_D, [_g(a) for a in range(_ENTRY)], limit)
    main.code[_ENTRY] = "j"
    return main


def _build_constants(main: _Planner, helper: dict[str, int]) -> None:
    """Run the op chain the build opens with.

    ``A`` starts at 0, so a ``{0,1}``-trit cell becomes all-1 and the next
    one 0. Two rotation runs fill the middle and high blocks of all-2.
    The closing ``*`` leaves ``A`` at all-1, from which ``p`` twice maps any
    walked value to all-1.
    """
    main.op("p", helper["z1"])
    main.op("p", helper["z0"])
    main.op("p", helper["w"])
    for _ in range(_BOOTSTRAP_LOW_TRITS):
        main.op("*", helper["v"])
    main.op("p", helper["w"])
    for _ in range(_BOOTSTRAP_BLOCK_TRITS):
        main.op("*", helper["v"])
    main.op("p", helper["w"])
    main.op("*", helper["z1"])


_SOURCE_MASK = sum(1 << _XLAT1.index(op) for op in _ACTIVE)
_LABEL_MASKS = {
    label: sum(1 << i for i, x in enumerate(_T_LABELS) if x == label)
    for label in "01xn"
}


def _table_char(h: int, label: str) -> int:
    """Rotate the label mask into instruction coordinates and take its low bit."""
    shift = h % _ENCODING_PERIOD
    mask = _LABEL_MASKS[label]
    valid = ((mask << shift) | (mask >> (_ENCODING_PERIOD - shift))) & _SOURCE_MASK
    if not valid:
        raise AssertionError(f"no {label} character at {h}")
    offset = (valid & -valid).bit_length() - 1
    return _SOURCE_BYTES.start + (offset - shift) % _ENCODING_PERIOD


def _chain(value: int, ops: str) -> int:
    """Return ``value`` after a chain of constant ``p`` ops and rotations."""
    for op in ops.split():
        value = _rot(value) if op == "rot" else _crazy(_CHAIN_A[op], value)
    return value


def _emit_chain(path: _Planner, target: int, ops: str, helper: dict[str, int]) -> None:
    """Run ``ops`` on ``target``: ``*`` on a constant cell sets ``A``, then ``p``."""
    for op in ops.split():
        if op == "rot":
            path.op("*", target)
        else:
            path.op("*", helper[_K_CELL[op]])
            path.op("p", target)


def _walker(
    used: set[int], lo: int = _WALKED_START, hi: int = _ENTRY
) -> Callable[..., int]:
    """Return an allocator of the least unused cell in ``lo..hi``.

    ``value`` asks for that ``g`` value; without one any cell will do.
    """

    def walked(value: int | None = None) -> int:
        address = _first_free(value, lo, hi, used)
        used.add(address)
        return address

    return walked


def _s01(value: int) -> int:
    """Return ``value`` with its 0 and 1 trits swapped: ``p`` over all-1."""
    return _crazy(value, _ALL1)


def _operand_cells() -> dict[str, tuple[int, ...]]:
    """Return the cells each operand stub ``p``s over, in address order."""
    middle = _progression(_BOOTSTRAP_W, _WALKED_START, _ENTRY)[0]
    cells = {
        lab: (
            _progression(below, _WALKED_START, middle)[-1],
            middle,
            _progression(above, middle + 1, _ENTRY)[0],
        )
        for lab, (below, above) in _OPERAND_G.items()
    }
    # ``p`` over 1's last and n's last cell sends '0' and '1' alike to '0'.
    return {"0": (cells["1"][2], cells["n"][2]), **cells}


def _operand_stub(landing: int, cells: Iterable[int]) -> str:
    """Return a ``1`` or ``n`` stub: ``j`` to ``landing``, read, ``p`` over ``cells``.

    The ``j`` runs at ``V + 2``, whose character names ``landing``.
    """
    ops, d = ["j/"], landing + 1
    for cell in cells:
        ops.append("o" * (cell - d) + "p")
        d = cell + 1
    return "".join(ops) + "<v"


def _stub(label: str, hub: int) -> str:
    """Return a label's stub, entered with ``d`` at ``hub + 2``."""
    if label in _T_STUBS:
        return _T_STUBS[label]
    return _operand_stub(_g(hub + 2) + 1, _operand_cells()[label])


def _prime(main: _Planner, helper: dict[str, int], cells: Iterable[int]) -> None:
    """Send each of ``cells`` to all-1 (``p`` twice), then ``A = all-2`` via ``w``."""
    for p in cells:
        main.op("p", p)
        main.op("p", p)
    main.op("*", helper["w"])
    main.op("p", helper["all2"])
