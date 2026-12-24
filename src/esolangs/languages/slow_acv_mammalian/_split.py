"""Two ring lookups, the first one's bit added to the second's first input.

The layout is the second table, its print tail, the first table, the code that
runs on from it, and last the first ring, where the opening jump lands.  The
first table's slot is its ring's residue ``r`` plus ``(head + r) % 255``,
past the second's; the second's is a residue.

The first table leaves acc ``A`` (answer 1) or 0 on array 0.  256 SEEDs with a
SPRINT among them bring every head back: acc 0 has left for an odd array
``Z``, ``A`` stays.  DIGEST makes acc 0 where it stayed and ``Z``'s head,
even, where it left, so one ACCEPT appends the input or the input XOR that
head: the bit, at the input's weight.  A second DIGEST and SPRINT bring both
back to array 0, which is popped down to that one cell.
"""

from collections.abc import Iterator

from esolangs.generation.projection import input_weights, split_tables
from esolangs.languages.slow_acv_mammalian._horner import (
    _LAUNCH,
    _launch,
    _opening,
    _ring,
)
from esolangs.languages.slow_acv_mammalian._sums import _MODULUS, _replay, _Sums
from esolangs.languages.slow_acv_mammalian._tail import (
    _gaps,
    _toggled,
    _ToggleTail,
)
from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS as _ARRAYS

#: Residues of I/O 255.
_RING = 255
#: The first table's least address, past a second of 128 slots and its tail.
_FIRST_AT = 240
#: Past the eighth a doubling adds under 255, and the code is over a thousand.
_DOUBLINGS = 48
#: Under any split program: 500 tokens of at least four letters and a space.
_LEAST_CHARS = 2_500


class _Code:
    """Tokens that run on from the first table, standing where its tail would."""

    def __init__(self, tokens: list[str]) -> None:
        self._tokens = tokens
        self.room = len(tokens)

    def tokens(self) -> list[str]:
        return self._tokens


def _seeds(st: _Sums, out: list[str], count: int) -> None:
    out.extend(["SEED"] * count)
    _replay(st, ["SEED"] * count)


def _sums(weights: list[int]) -> list[int]:
    """Return each row's sum of weights, the first input most significant."""
    sums = [0]
    for weight in weights:
        sums = [at + step for at in sums for step in (0, weight)]
    return sums


def _join(st: _Sums) -> Iterator[tuple[list[str], int]]:
    """Yield the code reading the first ``y`` with the bit, and the bit's offset.

    ``st`` stands where the first table ends.  The offset is what the sum gets,
    before doubling, when the bit is 0.
    """
    land = st.h0
    empty = [z for z in range(1, _ARRAYS, 2) if not st.cells.get(z)]
    for z in empty:
        split = next(
            (s for s in range(1, _MODULUS) if (land + s) % _MODULUS % _ARRAYS == z),
            None,
        )
        back = next(
            (
                s
                for s in range(_MODULUS)
                if (z + (z + 1) * (land + s)) % _MODULUS % _ARRAYS == 0
            ),
            None,
        )
        if split is None or back is None:
            continue
        head = (z + 1) * land % _MODULUS
        code = ["SEED"] * split + ["SPRINT"] + ["SEED"] * (_MODULUS - split)
        code += ["DIGEST", "ACCEPT", "DIGEST"] + ["SEED"] * back + ["SPRINT"]
        yield code, (48 ^ head) - 48


def _split(
    truth_table: str, n: int, io_modulus: int, resume: str, beat: int | None = None
) -> Iterator[str]:
    """Yield a program a split whose two tables the ring's residues hold.

    None where ``beat`` characters are under what any such program takes.
    """
    if io_modulus != _RING or (beat is not None and beat <= _LEAST_CHARS):
        return
    for m, bits, rest in split_tables(truth_table, n):
        first = input_weights(bits, m)
        second = input_weights(rest, n - m + 1)
        # The bit is the second table's first input, at weight ``len // 2``.
        x, y = list(first.weights), list(second.weights[1:])
        rows_x, rows_y = len(first.table), len(second.table) // 2
        if rows_x > 128 or rows_y > 96 or not any(y):
            continue
        program = _program(x, first.table, y, second.table, resume)
        if program is not None:
            yield program


def _program(
    x: list[int], bits: str, y: list[int], rest: str, resume: str
) -> str | None:
    """Return the program of the first launch array that reaches, or None."""
    for array in _LAUNCH:
        need = _FIRST_AT + len(bits) + _MODULUS
        # A longer opening moves the second table, so the length needed may too.
        for _ in range(3):
            reach = (
                (doublings, target)
                for doublings in range(1, _DOUBLINGS)
                if (target := _launch(array, doublings, _RING)) > need
            )
            if (launch := next(reach, None)) is None:
                break
            opening = _opening(array, launch[0])
            program = _laid(x, bits, y, rest, resume, opening, array, launch[1])
            if program is None:
                break
            if isinstance(program, str):
                return program
            need = program
    return None


def _laid(
    x: list[int],
    bits: str,
    y: list[int],
    rest: str,
    resume: str,
    opening: list[str],
    array: int,
    target: int,
) -> str | int | None:
    """Lay the program out behind one opening jump.

    An ``int`` is the landing this one is too short of; None where no layout is.
    """
    st = _Sums(io_modulus=_RING)
    _replay(st, opening[:-1])
    st.ptr = array
    head = _ring(st, x)
    if head is None:  # pragma: no cover - I/O 255 halves by doubling
        return None
    gaps, late = _gaps(y)
    if gaps[0]:
        head += st.discard(gaps[0])
    offsets_x = _sums(x)

    base2 = len(opening) + 1
    offsets_y = _sums([weight for weight in y if weight])

    # SEEDs before the reduction move the residues, those after it the head
    # they are doubled with: the first table goes past the second's usual end.
    for pad in range(_RING):
        reduced = st.clone()
        stage: list[str] = []
        _seeds(reduced, stage, pad)
        stage += reduced.reduce()
        residues = [(reduced.n0 + at) % _RING for at in offsets_x]
        for turn in range(_MODULUS):
            head_then = (reduced.h0 + turn) % _MODULUS
            spots = [r + (head_then + r) % _RING for r in residues]
            if min(spots) > _FIRST_AT:
                break
        else:
            continue
        model = reduced.clone()
        _seeds(model, stage, turn)
        _replay(model, ["DIGEST", "EXCRETE"])
        stage += ["DIGEST", "EXCRETE"]
        dispatch = next(
            d for d in range(_MODULUS) if (model.h0 + d) % _MODULUS % _ARRAYS == 0
        )
        _seeds(model, stage, dispatch)
        stage += ["DIGEST", "LEAPFROG"]
        found = _second(model, late, y, gaps, offsets_y, rest, base2)
        if found is None:
            continue
        stage2, slots2, end2, tail2 = found
        base1 = min(spots)
        if base1 <= end2 + tail2.room:
            continue
        end1 = max(spots) + 1
        if end1 + len(stage2) >= target:
            return end1 + len(stage2)
        tokens = [*opening, *["SEED"] * (target - len(opening) - 1), "SPRINT"]
        tokens += [*head, *stage]
        # ``_toggled`` writes each tail over tokens already there.
        program = _toggled(tokens, slots2, base2, end2, tail2, resume).split()
        slots1 = {spot: bits[at] for at, spot in zip(offsets_x, spots, strict=True)}
        return _toggled(program, slots1, base1, end1, _Code(stage2), resume)
    return None


def _second(
    model: _Sums,
    late: int,
    y: list[int],
    gaps: list[int],
    offsets_y: list[int],
    rest: str,
    base2: int,
) -> tuple[list[str], dict[int, str], int, _ToggleTail] | None:
    """Return the code after the first table, the second's slots, end and tail."""
    half = len(rest) // 2
    live = [weight for weight in y if weight]
    for join, offset in _join(model):
        shift = offset * live[0] % _RING
        relative = {at % _RING for at in offsets_y}
        other = {(at + shift) % _RING for at in offsets_y}
        if relative & other:
            continue
        st = model.clone()
        _replay(st, ["SEED"] * join.count("SEED"))
        # Array 0 is popped to the one cell the ACCEPT added.
        kept = st.size0
        code = [*join, "EXCRETE", *["CONSUME"] * kept, "EXCRETE", "EXCRETE"]
        code += ["CONSUME", "CONSUME", "EXCRETE"]
        st.ptr, st.acc, st.n0, st.size0 = 0, 0, 48, 3
        for at, weight in enumerate(live):
            if at:
                if gaps[at]:
                    code += st.discard(gaps[at])
                _replay(st, ["ACCEPT"])
                code.append("ACCEPT")
            after = live[at + 1] if at + 1 < len(live) else 1
            turn = (weight.bit_length() - after.bit_length()) % 8
            _replay(st, ["DIGEST", "EXCRETE"] * turn)
            code += ["DIGEST", "EXCRETE"] * turn
        # Step the least address of the table to ``base2``.
        # A SEED that wraps the head takes 256, one more than the ring, off.
        ends = [((st.h0 + s) % _MODULUS + st.n0) % _RING for s in range(_RING)]
        seeds, current, last = min(
            (
                (s, end, max(spots))
                for s, end in enumerate(ends)
                if min(spots := [(end + at) % _RING for at in relative | other])
                >= base2
            ),
            key=lambda found: found[2],
            default=(None, 0, 0),
        )
        if seeds is None:
            continue
        _seeds(st, code, seeds)
        code += st.reduce()
        tail = _ToggleTail(0, late=late)
        code += tail.close(st)
        slots = {}
        for row, at in enumerate(offsets_y):
            slots[(current + at) % _RING] = rest[half + row]
            slots[(current + at + shift) % _RING] = rest[row]
        return code, slots, last + 1, tail
    return None
