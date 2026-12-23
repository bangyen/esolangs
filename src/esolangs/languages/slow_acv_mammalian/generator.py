"""SLOW ACV MAMMALIAN Boolean program generator: a weighted chain to a toggle table.

The default modulo-256 construction chains one read node per input.  Each
bit's whole effect is banked on array 16's non-head sum as a weight -- the
pooled weights are banked blind, without ever reading the sum -- and the
dispatch jump lands on the non-head sum, so the banked total names the
row's slot directly.  All inputs are read unconditionally, and the merge
equalities are asserted on every build.

The landing holds ``acc = A`` on array 16, whose head is 0 mod 23, and runs
every later slot in sequence.  A slot is a guard SPRINT and then DIGEST or
SPRINT: DIGEST toggles the accumulator between ``A`` and 0, SPRINT is a
no-op in both states, so the tail sees 0 or ``A`` by the parity of the
DIGESTs from the row on (:func:`_toggle_256`).  The tail excretes that
value, SEEDs array 16 onto a print array, and prints its middle digit; a
print head above 48 makes its final LEAPFROG halt (:class:`_ToggleTail`).
DIGEST and SPRINT are both six letters, so the size depends on the
essential set alone.  Slots sit where a landing under the given
``leapfrog_resume`` starts; a packed table of one-token slots races the
guarded one (:func:`_toggles`).  Inputs may share a weight
over a count a class, or a signed one that banks on a 0
(:func:`_classed_toggles`).  Symmetric tables race counted
leaves: a leaf SPRINTs to a print array and jumps to a shared tail that
prints its middle cell.

Three identities carry the control flow, each proved where it is used:
``landing = rest - 15`` (:func:`_node`), ``target = nonhead + b``
(:func:`_trampoline`), ``slot = nonhead of array 16`` (:func:`_weights`).
A SPRINT guards each jump target (the token before it, never executed in
sequence), so a LEAPFROG that resumes at its target runs the same; it is a
no-op because the accumulator, a token address, exceeds every array here.
The table sits first, behind a jump sized against its own end
(:func:`_emit`).  The branches leave a node with one sum, so a level
merges at the first address both trampolines reach in time
(:func:`_earliest_merge`), each trampoline's length computed, not built.
An ignored input is popped off array 0 (:func:`._sums._discard`), or, after
the last essential one, read in the tail; no sum sees it.
Through eight essential inputs a Horner arm races them all: array 0's sum
doubles per read and ACCEPT adds the bit, so the sum is the slot with no read
levels (:mod:`._horner`).  Neighbouring inputs the table cannot tell apart
add their bits undoubled, so that arm reaches any n where the counts fit
(n=12 parity 49,776 -> 3,277 chars).
A constant leading or trailing half races a one-bit guard: its constant
arm drains and prints, and the other arm enters a half-size table.  At
cell modulus 255 a two-bit guard banks offsets into the live quarters.

Size:
    O(T) size and build; n=8 zero: 119 chars.
    n=10 random 1847: 48,865 chars, n=12 random 1847: 84,664 chars.
    n=8 parity: 3,249 chars, n=8 and: 3,249 chars (a table with no
    interchangeable neighbours at n=2..8 depends on n alone: 6,372 at n=8).
    Executed evidence: every table through ``n == 3``, plus sampled rows of
    dense tables through ``n == 12``.
    A random table by count over two interleaved classes of six:
    84,664 -> 53,000 chars.

Decisions:
    The tree it replaced was super-linear, ``S(d) >= (2 + 1/m) S(d-1)`` for
    modulus ``m`` (see ``_CHAIN_MIN_INPUTS`` for where the tree still wins).
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    interchangeable_runs,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.slow_acv_mammalian._banking import (
    _COUNT_POOL,
    _POOLS,
    _PRINT,
    _W_STEP,
    _arm_core,
    _build_pool,
    _dispatch_head,
    _exact_append,
    _plant,
    _print_bank,
    _route,
    _w_raise,
)
from esolangs.languages.slow_acv_mammalian._horner import (
    _CYCLE,
    _LAUNCH,
    _launch,
    _loop,
)
from esolangs.languages.slow_acv_mammalian._mammalian255 import decision_tree
from esolangs.languages.slow_acv_mammalian._mammalian_compact import compact_chain
from esolangs.languages.slow_acv_mammalian._sums import (
    _IO_MODULUS,
    _J2,
    _MODULUS,
    _W,
    _leaf,
    _read_seeds,
    _replay,
    _Sums,
)
from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS as _ARRAYS
from esolangs.languages.slow_acv_mammalian.dialect import (
    DEFAULT_MODULI,
    MammalianModuli,
)
from esolangs.runtime._program import Program

__all__ = ["slow_acv_mammalian"]

# The byte a stash chunk appends.  It is what raises the sum, and the sum is
# what puts a distant token index within a jump's reach, so the chunk buys
# the most reach per token by appending the largest byte there is.
_STASH_BYTE = _IO_MODULUS - 1

#: One counted leaf slot, in tokens.  The longest leaf is seven (the ``'1'``
#: arm spends one SEED reaching the second print array).
_LEAF_UNIT = 8

#: The tree is smaller for both one-bit tables. The chain is smaller
#: for all 14 nonconstant two-bit tables, at either I/O modulus.
_CHAIN_MIN_INPUTS = 2

#: A machine state as the generator tracks it: array 0 and the accumulator.
type _State = tuple[list[int], int]


def _seeded(array: Sequence[int], count: int) -> list[int]:
    """``array`` after ``count`` ``SEED``s, which only move the head."""
    out = list(array)
    out[0] = (out[0] + count) % _MODULUS
    return out


def _stash_chunk(
    array: list[int], acc: int, *, io_modulus: int = _IO_MODULUS
) -> tuple[list[str], list[int]]:
    """Append the maximum I/O residue and clear the accumulator.

    With modulo-256 I/O, the low byte advances by one per ``SEED`` across a head
    wrap, so the count solves in one step; from the third chunk on every
    count is 1, so a chunk is 3 tokens for 255 of reach.
    """
    if io_modulus == 255:
        if acc:
            raise AssertionError("the modulo-255 chunk starts from a clear accumulator")
        head = (io_modulus - 1 - sum(array[1:])) % io_modulus
        tokens = ["SEED"] * ((head - array[0]) % _MODULUS) + ["DIGEST", "EXCRETE"]
        return tokens, [head, *array[1:], io_modulus - 1]
    count = (((acc % _MODULUS) ^ _STASH_BYTE) - sum(array)) % _MODULUS
    return (
        [*["SEED"] * count, "DIGEST", "EXCRETE"],
        [*_seeded(array, count), _STASH_BYTE],
    )


def _node(
    array: list[int], acc: int, *, io_modulus: int = _IO_MODULUS
) -> tuple[list[str], _State, _State, int]:
    """One read node: tokens, the 0-exit, the 1-exit, and the landing.

    The 0-branch falls through with ``acc == first``, the sum after the
    aiming seeds; the 1-branch jumps with ``acc == first + 1`` to that sum
    less the head, ``rest - 15``.  The head cancels, so it is only
    stepped through zero when the aim would wrap it mid-node, and the
    landing commits before the arm and merge exist.
    """
    opened = [*array, acc % io_modulus] if acc else list(array)
    rest = sum(opened[1:])
    # One more step of headroom: the 0-branch's lead SEEDs once past J2.
    count = _read_seeds(opened[0], rest, _MODULUS, headroom=_J2 + 2)
    first = (opened[0] + count) % _MODULUS + rest
    tokens = [
        *(["EXCRETE"] if acc else []),
        *["SEED"] * count,
        "DIGEST",
        *["SEED"] * _J2,
        "DIGEST",
        "ACCEPT",
        "DIGEST",
        "LEAPFROG",
    ]
    loaded = _seeded(opened, count + _J2)
    return tokens, ([*loaded, 0], first), ([*loaded, 1], first + 1), rest - 15


class _UnreachableError(Exception):
    """A trampoline target is not past its array's non-head sum."""


def _trampoline(
    array: list[int], acc: int, target: int, *, io_modulus: int = _IO_MODULUS
) -> tuple[list[str], list[int], int]:
    """Build an unconditional jump to token ``target``, plus its exit state.

    Chunks raise the non-head sum by 255 each until ``target`` is within a
    byte, then ``u`` is solved so the ``EXCRETE`` appends the closing
    ``b``.  ``b >= 1`` keeps the ``LEAPFROG`` firing; callers always aim
    past the sum they enter with.  ``rest_sum`` is ``sum(cur) - cur[0]``
    carried incrementally (each chunk appends exactly one
    ``_STASH_BYTE``); re-summing per iteration would be O(chunks**2).
    """
    # One trampoline for both I/O moduli: stash chunks raise the sum by
    # ``io_modulus - 1`` each, and only the closing hop's head solve differs
    # (an XOR solve at 256, a plain residue at 255, whose entry first banks
    # a nonzero accumulator so its chunks start from a clear one).
    byte = io_modulus - 1
    cur, val, tokens = list(array), acc, []
    if io_modulus == 255 and acc:
        cur.append(acc % io_modulus)
        tokens.append("EXCRETE")
        val = 0
    rest_sum = sum(cur[1:])
    if target <= rest_sum:
        raise _UnreachableError("trampoline target is not past the running sum")
    while rest_sum < target - byte:
        chunk, cur = _stash_chunk(cur, val, io_modulus=io_modulus)
        val = 0
        rest_sum += byte
        tokens += chunk
    hop = target - rest_sum
    if io_modulus == 255:
        head = (hop - rest_sum) % io_modulus
        tokens += ["SEED"] * ((head - cur[0]) % _MODULUS)
        out = [head, *cur[1:], hop]
    else:
        if not 1 <= hop <= byte:  # pragma: no cover - the window solve is exact
            raise AssertionError(f"trampoline byte {hop} escaped 1..{byte}")
        count = (((val % _MODULUS) ^ hop) - (cur[0] + rest_sum)) % _MODULUS
        tokens += ["SEED"] * count
        out = [(cur[0] + count) % _MODULUS, *cur[1:], hop]
    tokens += ["DIGEST", "EXCRETE", "DIGEST", "LEAPFROG"]
    return tokens, out, sum(out)


def _jump(st: _Sums, target: int) -> list[str]:
    """Emit an array-0 trampoline to ``target`` and replay it onto ``st``."""
    tokens, out_arr, out_acc = _trampoline(
        st.arr0(), st.acc, target, io_modulus=st.io_modulus
    )
    _replay(st, tokens)
    if (st.h0, st.n0, st.acc) != (out_arr[0], sum(out_arr[1:]), out_acc):
        raise AssertionError("sum replay diverged from the trampoline model")
    return tokens


def _weights(n: int, *, stride: int, unit: int, free: int) -> list[int]:
    """Return the weight each read node banks, in read order.

    The last ``free`` bits carry the weights under the stride (the one a
    :func:`_w_raise` arm banks first, then one per pool); earlier bits
    carry ``stride * 2**k``.  Any weight a later arm's solve sees must be a
    multiple of the stride, which forces the order: a ``_w_raise`` arm reads
    array 16's sum, pool arms never do.  The set is ``unit`` times the
    powers of two, so the banked total is a slot times the row.
    """
    free = min(n, free)
    fixed = n - free
    weights = [stride * (1 << (fixed - 1 - i)) for i in range(fixed)]
    return weights + [unit * (1 << k) for k in range(free)]


def _prologue(st: _Sums, pairs: Sequence[tuple[int, int]], base: int) -> list[str]:
    """Plant the pools, then raise array 16 to ``base``.

    The raise happens *before* the first read, which is what leaves the
    dispatch with nothing to solve: array 16's non-head sum already names
    the leaf table, and the weights only push it along.
    """
    tokens: list[str] = []
    for weight, pool in dict.fromkeys(pairs):
        tokens += _build_pool(st, weight, pool)
    tokens += _route(st, _W)
    tokens += _w_raise(st, base - st.nw)
    return tokens + _route(st, 0)


def _level(
    st: _Sums, weight: int, pool: int | None, pos: int
) -> tuple[list[str], _Sums, int]:
    """Emit one read node with both of its branches, merged at ``cont``.

    The 0-branch runs ``SEED DIGEST EXCRETE`` and the 1-branch's arm opens
    with ``DIGEST EXCRETE``: with ``first`` on the aim class they append
    ``first ^ (first + 17) == 49`` and ``(first + 1) ^ (first + 17) == 48``,
    and ACCEPT already appended the bit, so both reach their trampolines
    with one sum.  A trampoline's closing solve sets the head from the sum
    alone, so the two then merge at any common ``cont``: the earliest one
    both fit before (:func:`_earliest_merge`).  A ballast chunk is added
    only when the 0-branch cannot fit before the landing.
    """
    plant = _plant(st) if st.acc else []
    pos += len(plant)
    ballast: list[str] = []
    while (fit := _fit(st, weight, pool, pos + len(ballast))) is None:
        ballast += _ballast(st, 1)
    node_toks, t0, arm_toks, z, cont, slack = fit
    return (
        [
            *plant,
            *ballast,
            *node_toks,
            *t0,
            *["SEED"] * (slack - 1),
            "SPRINT",
            *arm_toks,
        ],
        z,
        cont,
    )


type _Fit = tuple[list[str], list[str], list[str], _Sums, int, int]

#: The 0-branch's lead and the arm's opening; see :func:`_level`.
_ZERO_LEAD = ("SEED", "DIGEST", "EXCRETE")
_ARM_OPEN = ("DIGEST", "EXCRETE")


def _fit(st: _Sums, weight: int, pool: int | None, pos: int) -> _Fit | None:
    """Node, 0-branch, padded arm, merged state, ``cont`` and the slack.

    ``None`` when no merge leaves the 0-branch room before the landing.
    """
    node_toks, _, _, landing = _node(st.arr0(), st.acc, io_modulus=st.io_modulus)
    zero, one = st.clone(), st.clone()
    _replay(zero, [*node_toks, *_ZERO_LEAD], bit=0)
    _replay(one, [*node_toks, *_ARM_OPEN], bit=1)
    # A negative weight banks on a 0; the state returned is the unbanked one.
    banked, plain = (zero, one) if weight < 0 else (one, zero)
    bank = _arm_core(banked, abs(weight), pool)
    lead = [*_ZERO_LEAD, *(bank if weight < 0 else [])]
    core = [*_ARM_OPEN, *(bank if weight >= 0 else [])]
    if (zero.n0, zero.acc, one.acc) != (one.n0, 0, 0):  # pragma: no cover
        raise AssertionError("the branch leads left different sums")
    room = landing - pos - len(node_toks) - len(lead) - 1
    cont = _earliest_merge(zero, one, room, landing + len(core) + 1)
    if cont is None:
        return None
    t0 = [*lead, *_jump(zero, cont)]
    arm = [*core, *_jump(one, cont)]
    _check_merge(banked, plain, abs(weight))
    slack = landing - pos - len(node_toks) - len(t0)
    pad = cont - landing - len(arm) - 1
    if slack <= 0 or pad < 0:  # pragma: no cover - _earliest_merge fits both
        raise AssertionError(f"the merge at {cont} does not fit")
    return node_toks, t0, [*arm, *["SEED"] * pad, "SPRINT"], plain, cont, slack


def _earliest_merge(zero: _Sums, one: _Sums, room: int, arm_end: int) -> int | None:
    """Return the first ``cont`` both trampolines reach in time, or ``None``.

    The 0-branch's must fit in ``room`` tokens and the arm's must end
    by ``cont``'s guard, the arm's other tokens ending at ``arm_end``.
    Past ``room`` stash tokens the 0-branch never fits again.
    """
    rest, byte = zero.n0, zero.io_modulus - 1
    cont = rest + 1
    while (
        _stash_run(zero.h0, rest, (cont - rest - 1) // byte, zero.io_modulus)[0] <= room
    ):
        if (
            _trampoline_len(zero.h0, rest, cont, zero.io_modulus) <= room
            and arm_end + _trampoline_len(one.h0, rest, cont, one.io_modulus) <= cont
        ):
            return cont
        cont += 1
    return None


def _trampoline_len(head: int, rest: int, target: int, io_modulus: int) -> int:
    """Tokens :func:`_trampoline` emits from a clear accumulator."""
    chunks = (target - rest - 1) // (io_modulus - 1)
    tokens, head, rest = _stash_run(head, rest, chunks, io_modulus)
    hop = target - rest
    if io_modulus == 255:
        seeds = ((hop - rest) % io_modulus - head) % _MODULUS
    else:
        seeds = (hop - head - rest) % _MODULUS
    return tokens + seeds + 4


def _ballast(st: _Sums, chunks: int) -> list[str]:
    """Replay ``chunks`` stash chunks onto ``st`` and return their tokens."""
    tokens: list[str] = []
    for _ in range(chunks):
        chunk, _ = _stash_chunk(st.arr0(), 0, io_modulus=st.io_modulus)
        _replay(st, chunk)
        tokens += chunk
    return tokens


def _lead(st: _Sums) -> list[str]:
    """Return the tokens emptying a branch's accumulator before its trampoline.

    A trampoline's closing solve leaves ``head == (acc ^ hop) + hop -
    cont``, which is ``2 * hop - cont`` -- and so even, whatever the hop
    -- only when it enters with a cleared accumulator.  The 1-arm always
    does, because its tuning chunk ends in ``EXCRETE``; the 0-branch
    arrives holding the node's sum, and without this the two heads would
    differ by an odd number no tuning byte closes.
    """
    return ["DIGEST", "EXCRETE"] if st.acc else []


def _laundered(st: _Sums) -> _Sums:
    """``st`` after :func:`_lead`, which is ``st`` itself when it is clear."""
    out = st.clone()
    _replay(out, _lead(st))
    return out


def _stash_run(
    head: int, rest: int, chunks: int, io_modulus: int
) -> tuple[int, int, int]:
    """Tokens, head and non-head sum after ``chunks`` stash chunks, accumulator 0.

    The first chunk solves its residue; each later one is a single SEED,
    two under I/O 255 when the head steps from 254 past the unreachable 255.
    """
    if not chunks:
        return 0, head, rest
    if io_modulus == 255:
        first = (254 - rest) % 255
        wraps = (first + chunks - 1) // 255
        tokens = (first - head) % _MODULUS + 3 * chunks - 1 + wraps
        return tokens, (first + chunks - 1) % 255, rest + 254 * chunks
    count = (_STASH_BYTE - head - rest) % _MODULUS
    head = (head + count + chunks - 1) % _MODULUS
    return count + 3 * chunks - 1, head, rest + _STASH_BYTE * chunks


def _merge_address(head: int, rest: int, start: int, io_modulus: int) -> int:
    """Return a ``cont`` with ``cont - start`` holding the trampoline to ``cont``.

    The trampoline enters with ``head``, non-head sum ``rest`` and a clear
    accumulator.  ``m`` stash chunks reach the window ``rest + s*m``,
    exclusive, to ``rest + s*(m + 1)``; ``cont`` is the end of the first
    window holding the trampoline.  There the closing run is the first
    chunk's residue when ``m == 0`` and 1 past it (1 or 2 under I/O 255),
    and each window adds ``s - 3`` of slack, so the first is a division.
    Ending there, ``hop == s``: the merged accumulator ``2*hop`` makes the
    next level's ``EXCRETE`` append ``s - 1`` and its first stash chunk
    take 3 SEEDs, where a window's first address left 251.
    """
    byte = io_modulus - 1
    seeds = _stash_run(head, rest, 1, io_modulus)[0] - 2
    if start + seeds + 5 <= rest + byte:
        return rest + byte
    run = 1 if io_modulus == _IO_MODULUS else 2
    chunks = max(1, -(-(start + seeds + 4 + run - rest - byte) // (byte - 3)))
    # Under I/O 255 a head wrap adds a SEED and may need one window more.
    spent = _stash_run(head, rest, chunks, io_modulus)[0]
    chunks += start + spent + 5 + run > rest + byte * (chunks + 1)
    return rest + byte * (chunks + 1)


def _check_merge(merged: _Sums, zero: _Sums, weight: int) -> None:
    """Both branches must arrive with one state, up to the banked weight."""
    if (merged.heads, merged.acc, merged.n0, merged.size0) != (
        zero.heads,
        zero.acc,
        zero.n0,
        zero.size0,
    ):
        raise AssertionError("the branch paths did not merge")
    if merged.nw - zero.nw != weight or merged.ptr or zero.ptr:
        raise AssertionError(f"the banked weight drifted by {merged.nw - zero.nw}")


def slow_acv_mammalian(
    truth_table: str,
    *,
    cell_modulus: int = DEFAULT_MODULI.cell_modulus,
    io_modulus: int = DEFAULT_MODULI.io_modulus,
    leapfrog_resume: str = DEFAULT_MODULI.leapfrog_resume,
) -> str:
    """Build a SLOW ACV MAMMALIAN program evaluating ``truth_table``.

    Cell modulus 256 is the weighted chain; 255 dispatches in :func:`_program_255`.
    ``leapfrog_resume`` places the toggle table's slots where a landing
    under that reading starts; every other jump target follows a SPRINT
    guard, which runs the same under both readings.
    """
    return _program(
        truth_table,
        cell_modulus=cell_modulus,
        io_modulus=io_modulus,
        leapfrog_resume=leapfrog_resume,
    )


def _program(
    truth_table: str,
    *,
    cell_modulus: int = DEFAULT_MODULI.cell_modulus,
    io_modulus: int = DEFAULT_MODULI.io_modulus,
    leapfrog_resume: str = DEFAULT_MODULI.leapfrog_resume,
) -> str:
    """Build the dispatch and its leaf bank."""
    moduli = MammalianModuli(cell_modulus, io_modulus, leapfrog_resume)
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        return _constant_read(constant, n)
    if moduli.cell_modulus == 255:
        best = _program_255(truth_table, n, moduli.io_modulus)
    else:
        best = _program_256(truth_table, n, moduli.io_modulus, moduli.leapfrog_resume)
    # Five guard windows and the doubled tail alone cost over 200,000
    # characters. Tiny positional banks cannot amortize them.  At cell
    # modulus 256 the toggle table beats every quarter fold measured.
    if n >= 8 and moduli.cell_modulus == 255:
        span = len(truth_table) // 4
        for index in range(4):
            start = index * span
            stop = start + span
            if (digit := constant_output(truth_table[start:stop])) is None:
                continue
            live = truth_table[:start] + truth_table[stop:]
            candidate = compact_chain(
                live,
                n - 2,
                modulus=255,
                io_modulus=moduli.io_modulus,
                constant_quarter=(index, _ASCII_ZERO + int(digit)),
            )
            best = min(best, candidate, key=len)
    return best


def _unprojected_255(truth_table: str, n: int, io_modulus: int) -> str:
    """Cell modulus 255 over every input: the chain, or a tree below break-even."""
    if n >= _CHAIN_MIN_INPUTS:
        return compact_chain(truth_table, n, modulus=255, io_modulus=io_modulus)
    return decision_tree(truth_table, n, io_modulus=io_modulus)


def _program_255(truth_table: str, n: int, io_modulus: int) -> str:
    """Cell modulus 255: a coprime-array chain, or a tree below its break-even.

    Race essential-input projection and a guarded constant half when either
    applies. Both preserve every input read.
    """
    legacy = _unprojected_255(truth_table, n, io_modulus)
    used = essential_inputs(truth_table, n)
    if used and len(used) < n:
        projected = compact_chain(
            truth_table, n, modulus=255, io_modulus=io_modulus, essential=used
        )
        legacy = min(legacy, projected, key=len)
    if (fold := _constant_half(truth_table, n)) is not None:
        table, half = fold
        folded = compact_chain(
            table, n - 1, modulus=255, io_modulus=io_modulus, constant_half=half
        )
        return min(legacy, folded, key=len)
    return legacy


def _constant_half(truth_table: str, n: int) -> tuple[str, tuple[int, int]] | None:
    """Return the remaining table and the constant arm's branch and byte."""
    if n < 4:
        return None
    half = len(truth_table) // 2
    low, high = truth_table[:half], truth_table[half:]
    for side, arm, other in ((0, low, high), (1, high, low)):
        if (digit := constant_output(arm)) is not None:
            return other, (side, _ASCII_ZERO + int(digit))
    return None


def _program_256(truth_table: str, n: int, io_modulus: int, resume: str) -> str:
    """Cell modulus 256: the Horner arm, a toggle table or counted leaves."""
    best = _toggle_or_counted(truth_table, n, io_modulus, resume)
    if (horner := _horner(truth_table, n, io_modulus, resume)) is not None:
        best = min(best, horner, key=len)
    return best


def _toggle_or_counted(truth_table: str, n: int, io_modulus: int, resume: str) -> str:
    """A toggle table, or counted leaves for symmetric tables."""
    if n >= 2 and (outputs := counted_outputs(truth_table, n)) is not None:
        tokens, base = _emit([_LEAF_UNIT] * n, [_COUNT_POOL] * n, io_modulus=io_modulus)
        for count, entry in enumerate(outputs):
            _place_leaf(tokens, base + count * _LEAF_UNIT, entry, _LEAF_UNIT)
        counted = " ".join(tokens)
        toggled = _toggles(truth_table, n, io_modulus, list(range(n)), resume)
        return min(counted, toggled, key=len)
    essential = essential_inputs(truth_table, n) or list(range(n))
    best = _toggles(truth_table, n, io_modulus, essential, resume)
    projected = input_weights(truth_table, n)
    for lookup in (counted_lookup(projected), *signed_lookups(projected)):
        if lookup and (table := _classed_toggles(lookup, io_modulus, resume)):
            best = min(best, table, key=len)
    if (fold := _constant_half(truth_table, n)) is not None:
        table, half = fold
        rest = essential_inputs(table, n - 1) or list(range(n - 1))
        folded = _toggles(table, n - 1, io_modulus, rest, resume, constant_half=half)
        best = min(best, folded, key=len)
    return best


#: Toggle slots: a guard SPRINT, then DIGEST or SPRINT.  Two more even pools
#: than the leaf chain carry the sub-stride weights 2, 4, ..., 64.
_TOGGLE_UNIT = 2
_TOGGLE_POOLS = (*_POOLS, 14, 20)
#: Packed slots, one token a row, for a known LEAPFROG reading: a third extra
#: even pool carries the eighth sub-stride weight, filling each 256-block at
#: I/O 256.  I/O 255 adds array 10, the counted leaves' pool (its bank reads
#: the sum), for a ninth.
_PACKED_POOLS = (*_TOGGLE_POOLS, 22)
#: From 13 essential inputs I/O 255 packs more free weights.  Each extra
#: weight costs a CONSUME pool (~400 tokens) and saves ~2^m / 4 slots at
#: the first, so near the break-even the level costs' scatter decides:
#: ten weights add 5,081 chars at n=11 and 2,626 at n=12; (m + 7) // 2
#: keeps n=12 but ships 136,325 at n=13 against 125,655.
_DENSE_MIN = 13
#: Odd arrays: their heads stay even, so they hold only bytes whose sums
#: land on even heads (:func:`_odd_plan`), enough for one-CONSUME pools.
_ODD_POOLS = (1, 5, 9, 13, 17, 21)


def _packed_255_pools(free: int) -> tuple[int, ...]:
    """Return the pools of I/O 255's weights 1, 2, 4, ... for ``free`` weights.

    Weights past 254 CONSUME 128s, which only even arrays plant freely, so
    they take the even pools from the end and odd arrays replace them among
    the light weights; array 10 keeps 128.
    """
    heavy = max(0, free - 9)
    light = _PACKED_POOLS[: len(_PACKED_POOLS) - heavy] + _ODD_POOLS
    return (*light[:7], _COUNT_POOL, *_PACKED_POOLS[len(_PACKED_POOLS) - heavy :])


#: Tail tokens reserved after the last slot; SPRINT pads the unused front.
_TOGGLE_ROOM = 48
#: From six essential inputs the raise arm banks the largest free weight:
#: a pool plants ``2 * delta + 2`` cells, the raise arm's solve costs the
#: same at any weight.  1.04x at n=6 random 1847, a loss below (1.05x at n=3).
_TOGGLE_RAISE_MIN = 6
#: From nine, a seventh free weight fills each stride block (2 * 127 = 254
#: slots of 255): 1.08x at n=9, 1.44x at n=12; 1.02x worse at n=8.
_TOGGLE_FULL_MIN = 9


class _ToggleTail:
    """Plant the print arrays, solve the dispatch head and the parity tail.

    The dispatch lands with ``acc`` = array 16's sum ``A`` on array 16,
    whose head ``h`` is a multiple of 23 there.  Every token after the
    landing runs: DIGEST flips ``acc`` between ``A`` and 0, and SPRINT is
    a no-op in both (``A`` exceeds array 16's length; ``h`` moves 23).
    The tail then splits on ``acc``: ``s1`` SEEDs and a SPRINT send the
    0 run to array ``Z`` and leave the ``A`` run on 16; EXCRETE clears
    both; ``s2`` SEEDs and a SPRINT send them to print arrays 18 and 12,
    each ``[head, digit, 1]``.  CONSUME takes the digit and PRONOUNCE
    prints it; a head of at least 49 makes the LEAPFROG after it halt.
    """

    def __init__(self, array: int = _W, *, late: int = 0) -> None:
        self.room = _TOGGLE_ROOM + late
        # Ignored inputs left to read: ACCEPT appends to array 0 alone, and
        # past the split nothing reads it.
        self.late = late
        self.split: tuple[int, int] = (0, 0)
        # The dispatch array: 16, or 0 for the Horner arm.
        self.array = array

    def close(self, st: _Sums) -> list[str]:
        """Return the print plants and the dispatch, replayed onto ``st``."""
        tokens: list[str] = []
        for digit, array in enumerate(_PRINT):
            tokens += _route(st, array)
            tokens += _exact_append(st, _ASCII_ZERO + digit)
            # The final LEAPFROG needs a nonzero last cell, of any value.
            tokens += _exact_append(st, 1, nonzero=st.thrifty)
        tokens += _route(st, self.array)
        dispatch = [*["SEED"] * self._solve(st), "DIGEST", "LEAPFROG"]
        _replay(st, dispatch)
        return tokens + dispatch

    def _solve(self, st: _Sums) -> int:
        best: tuple[int, int, int, int] | None = None
        p0, p1 = _PRINT
        w, step = self.array, self.array + 1
        for d in range(_MODULUS):
            h = (st.heads[w] + step * d) % _MODULUS
            if h % _ARRAYS:
                continue
            for s in range(self.room - self.late - 7):
                if (w + (h + step * s) % _MODULUS) % _ARRAYS != p1:
                    continue
                if any(
                    (st.heads[p] + (p + 1) * (d + s)) % _MODULUS <= _ASCII_ZERO
                    for p in _PRINT
                ):
                    continue
                for s1 in range(s + 1):
                    z = (w + (h + step * s1) % _MODULUS) % _ARRAYS
                    if z in (w, p0):
                        continue
                    head = (st.heads[z] + (z + 1) * (d + s)) % _MODULUS
                    if (z + head) % _ARRAYS == p0 and (best is None or d + s < best[0]):
                        best = (d + s, d, s1, s - s1)
        if best is None:  # pragma: no cover - every head class is reachable
            raise AssertionError("no toggle tail fits the reserved room")
        self.split = best[2:]
        return best[1]

    def tokens(self) -> list[str]:
        s1, s2 = self.split
        tail = ["SEED"] * s1 + ["SPRINT", "EXCRETE"]
        tail += ["ACCEPT"] * self.late + ["SEED"] * s2
        # The closing SPRINT guards ``cont``, which the opening jump targets.
        tail += ["SPRINT", "CONSUME", "PRONOUNCE", "LEAPFROG", "SPRINT"]
        return ["SPRINT"] * (self.room - len(tail)) + tail


def _toggles(
    truth_table: str,
    n: int,
    io_modulus: int,
    essential: list[int],
    resume: str,
    *,
    constant_half: tuple[int, int] | None = None,
) -> str:
    """The shortest guarded or packed toggle table for ``resume``, thrifty or not.

    A LEAPFROG resumes after its target or at it (the ``leapfrog_resume``
    dialect); knowing which, the first token a landing runs is the row's
    own slot, so no guard is needed between rows.
    """
    return min(
        (
            _toggle_256(
                truth_table,
                n,
                io_modulus,
                essential,
                constant_half=constant_half,
                resume=resume,
                packed=packed,
                thrifty=thrifty,
            )
            for packed in (False, True)
            for thrifty in (True, False)
        ),
        key=len,
    )


def _toggled(
    tokens: list[str],
    slots: dict[int, str],
    base: int,
    end: int,
    toggle: _ToggleTail,
    resume: str,
) -> str:
    """Fill the landing from ``base`` to ``end`` by the rows' ``slots``."""
    # Walk back from the tail: a slot runs DIGEST when the parity after it
    # disagrees with its row; the ``A`` (even) run prints 1.
    shift = resume == "at"
    odd = False
    for pos in range(end - 1, base - 1, -1):
        held = slots.get(pos)
        flip = held is not None and odd != (held == "0")
        tokens[pos - shift] = "DIGEST" if flip else "SPRINT"
        odd ^= flip
    tokens[base - 1 if not shift else end - 1] = "SPRINT"
    tokens[end : end + toggle.room] = toggle.tokens()
    return " ".join(tokens)


def _classed_toggles(
    classed: WeightedLookup, io_modulus: int, resume: str
) -> str | None:
    """A toggle table over a count a class, or None when the pools run out.

    A CONSUME pool banks once, but the count pool banks its weight for a
    whole class; neither reads array 16's sum, so the classes come in any
    order.  The commonest weight takes the count pool, the heaviest on ties;
    its slots must pass the hop the pool holds, which its sum counts in.
    """
    weights = [abs(weight) for weight in classed.weights]
    hop = (_W - _COUNT_POOL) % _ARRAYS
    least = -(-hop // _TOGGLE_UNIT)
    sharable = {weight for weight in weights if weight >= least} or {*weights} - {0}
    shared = max(sharable, key=lambda weight: (weights.count(weight), weight))
    # Where every weight is under the hop, the slots are spread instead.
    unit = _TOGGLE_UNIT * -(-least // shared)
    alone = [i for i, weight in enumerate(weights) if weight not in (0, shared)]
    if len(alone) > len(_TOGGLE_POOLS):
        return None
    pools: list[int | None] = [
        _COUNT_POOL if weight == shared else None for weight in weights
    ]
    for i, pool in zip(alone, _TOGGLE_POOLS, strict=False):
        pools[i] = pool
    toggle = _ToggleTail(late=_gaps(weights)[1])
    tokens, base = _emit(
        [unit * weight for weight in classed.weights],
        pools,
        io_modulus=io_modulus,
        unit=unit,
        toggle=toggle,
    )
    slots = {base + unit * at: entry for at, entry in enumerate(classed.table)}
    return _toggled(tokens, slots, base, max(slots) + 1, toggle, resume)


def _toggle_256(
    truth_table: str,
    n: int,
    io_modulus: int,
    essential: list[int],
    *,
    constant_half: tuple[int, int] | None = None,
    resume: str = "after",
    packed: bool = False,
    thrifty: bool = True,
) -> str:
    """Emit one toggle table: the parity of DIGESTs after a row's slot is its bit.

    Slots sit where a landing under ``resume`` starts: the target's
    successor (``after``) or the target itself (``at``, one token
    earlier).  Guarded slots take two tokens; ``packed`` ones take one.
    At I/O 255 consecutive 255-slot blocks abut, so a block's first guard
    is the previous block's last slot: the reading cannot be left open.
    """
    m = len(essential)
    stride = 255 if io_modulus == 255 else _MODULUS
    pool_set: tuple[int, ...]
    if not packed:
        unit, pool_set = _TOGGLE_UNIT, _TOGGLE_POOLS
        free = min(m, len(pool_set) + (m >= _TOGGLE_FULL_MIN))
    elif io_modulus == 255:
        # A raise arm sees weights mod 255, so f free weights need a stride
        # of 255 * ceil(2^f / 255): 2^f rows per stride.  The raise arm banks
        # the largest; pools bank the rest blind, past 254 in CONSUMEs.
        # ``(m + 9) // 2`` trades the CONSUME pools' prologue against
        # density from n=13: 23.8% at n=16, 18.3% at n=13.
        unit = 1
        free = min(m, 9 + len(_ODD_POOLS), (m + 9) // 2 if m >= _DENSE_MIN else 9)
        pool_set = _packed_255_pools(free)
        stride = 255 * -(-(1 << free) // 255)
    else:
        unit, pool_set = 1, _PACKED_POOLS
        free = min(m, len(pool_set) + 1)
    kept = _weights(m, stride=stride, unit=unit, free=free)
    if m >= _TOGGLE_RAISE_MIN:
        kept[m - free :] = [kept[-1], *kept[m - free : -1]]
    kept_pools: list[int | None] = [None] * (m - free + 1) + list(pool_set[: free - 1])
    weights = [0] * n
    pools: list[int | None] = [None] * n
    for i, weight, pool in zip(essential, kept, kept_pools, strict=True):
        weights[i], pools[i] = weight, pool
    toggle = _ToggleTail(late=_gaps(weights)[1])
    tokens, base = _emit(
        weights,
        pools,
        io_modulus=io_modulus,
        unit=unit,
        constant_half=constant_half,
        toggle=toggle,
        thrifty=thrifty,
    )
    end = base + sum(weights) + 1
    slots: dict[int, str] = {}
    banked = 0
    deltas = [0] * n
    suffix = 0
    for i in range(n - 1, -1, -1):
        deltas[i] = weights[i] - suffix
        suffix += weights[i]
    for row, entry in enumerate(truth_table):
        if row:
            banked += deltas[n - (row & -row).bit_length()]
        slots[base + banked] = entry
    return _toggled(tokens, slots, base, end, toggle, resume)


def _horner(truth_table: str, n: int, io_modulus: int, resume: str) -> str | None:
    """Return the table, its tail, then the Horner loop behind an opening jump.

    ``None`` when the all-ones row's doublings wrap the I/O modulus: from
    nine inputs none of which interchange (:mod:`._horner`), or with one,
    whose only read is at acc 48.
    """
    if n < 2:
        return None
    lookup = input_weights(truth_table, n)
    gaps, late = _gaps(lookup.weights)
    # Neighbouring inputs the table cannot tell apart add their bits undoubled,
    # so a slot is a count per run: n + 1 slots when symmetric, at any n.
    runs = interchangeable_runs(lookup.table)[::-1]
    rows = 0
    for length in runs:
        rows = (rows << length.bit_length()) + length
    rows += 1
    # The dispatch sum starts above 48: more slots than this wrap it.
    if rows > _IO_MODULUS:
        return None
    entries = ["0"] * rows
    for row, answer in enumerate(lookup.table):
        at, slot = len(gaps), 0
        for length in runs:
            at -= length
            count = (row >> at & ((1 << length) - 1)).bit_count()
            slot = (slot << length.bit_length()) + count
        entries[slot] = answer
    model = []
    for bit in (0, 1):
        st = _Sums(io_modulus=io_modulus)
        _replay(st, ["SEED"])
        # The launch array's cells never reach array 0, so no sum depends on it.
        st.ptr = _LAUNCH[0]
        _loop(st, runs, gaps, bit)
        model.append(st.n0)
    base = model[0]
    if model[1] != base + rows - 1:
        return None
    # The dispatch sum ``A >= base`` must index past array 0 so SPRINT ignores it.
    if base < st.size0:
        return None
    end = base + rows
    # The first doubling past the table and a full tail.
    target, array, doublings = min(
        (target, array, doublings)
        for array in _LAUNCH
        for doublings in range(1, 16)
        if (target := _launch(array, doublings, io_modulus)) >= end + 48 + late
    )
    jump = [
        "SEED",
        *["SPRINT"] * _CYCLE.index(array),
        *["DIGEST", "EXCRETE"] * doublings,
        "DIGEST",
        "LEAPFROG",
    ]
    if len(jump) >= base:  # pragma: no cover - at most 41 tokens
        raise AssertionError("the opening jump reaches the table")
    st = _Sums(io_modulus=io_modulus)
    early: list[str] = []
    if gaps[0] and 2 * gaps[0] + 3 + len(jump) < base:
        # The machine starts on array 0, so popping here saves the loop's walk
        # there and back; it has to fit ahead of the table.
        early = st.discard(gaps[0])
        gaps[0] = 0
    _replay(st, jump[:-1])
    st.ptr = array
    code = _loop(st, runs, gaps, 0)
    if st.n0 != base:  # pragma: no cover - the model above is the same loop
        raise AssertionError(f"the dispatch sum is {st.n0}, not {base}")
    tail = _ToggleTail(0, late=late)
    tail.room = target - end
    code += tail.close(st)
    tokens = [*early, *jump]
    tokens += [*["SEED"] * (target - len(tokens)), *code]
    # Walk back from the tail: a slot runs DIGEST when the parity after it
    # disagrees with its row; the ``A`` (even) run prints 1.
    shift = resume == "at"
    odd = False
    for row in range(rows - 1, -1, -1):
        flip = odd != (entries[row] == "0")
        tokens[base + row - shift] = "DIGEST" if flip else "SPRINT"
        odd ^= flip
    tokens[base - 1 if not shift else end - 1] = "SPRINT"
    tokens[end:target] = tail.tokens()
    return " ".join(tokens)


def _gaps(weights: Sequence[int]) -> tuple[list[int], int]:
    """Count the ignored inputs, weight 0, before each other one, and after the last."""
    gaps, ignored = [], 0
    for weight in weights:
        if weight:
            gaps.append(ignored)
            ignored = 0
        else:
            ignored += 1
    return gaps, ignored


def _drain_and_print(
    st: _Sums, inputs: int, digit: int, *, array: int = 6
) -> list[str]:
    """Consume the unread inputs, print from a fresh array, and halt."""
    clear = _plant(st)
    # ACCEPT only appends to array 0. Routing with a clear accumulator
    # uses its head, so the unread bytes need no simulation.
    route = _route(st, array)
    seeds = (digit - st.heads[array]) * pow(array + 1, -1, _MODULUS) % _MODULUS
    # EXCRETE leaves a nonzero last byte and a zero accumulator. The
    # positive print head then makes LEAPFROG halt at a negative address.
    return [
        *clear,
        *["ACCEPT"] * inputs,
        *route,
        *["SEED"] * seeds,
        "DIGEST",
        "PRONOUNCE",
        "EXCRETE",
        "LEAPFROG",
    ]


def _half_guard(
    st: _Sums, pos: int, inputs: int, side: int, digit: int
) -> tuple[list[str], _Sums]:
    """Read the first bit and return the state entering the reduced chain."""
    tokens = _plant(st) if st.acc else []
    pos += len(tokens)
    # Reserve room for the read, drain, and either side's head solves.
    # Each chunk advances the landing by >=254 and costs <=4 after
    # the first residue settles, so the extra room costs O(inputs) tokens.
    while st.n0 - 15 < pos + 2 * inputs + 768:
        chunk, _ = _stash_chunk(st.arr0(), 0, io_modulus=st.io_modulus)
        _replay(st, chunk)
        tokens += chunk
        pos += len(chunk)
    node, _, _, landing = _node(st.arr0(), st.acc, io_modulus=st.io_modulus)
    zero, one = st.clone(), st.clone()
    _replay(zero, node, bit=0)
    _replay(one, node, bit=1)
    if side == 0:
        before, after = _drain_and_print(zero, inputs, digit), []
        continuation = one
    else:
        after = _drain_and_print(one, inputs, digit)
        # Laundering appends 48; landing starts 15 below the prior sum.
        # Keep the continuation strictly beyond both even for a short drain.
        after += ["SEED"] * max(0, 63 - len(after)) + ["SPRINT"]
        continuation = _laundered(zero)
        before = _lead(zero) + _jump(continuation, landing + len(after))
    padding = landing - pos - len(node) - len(before) - 1
    assert padding >= 0
    return [
        *tokens,
        *node,
        *before,
        *["SEED"] * padding,
        "SPRINT",
        *after,
    ], continuation


def _close_print_tail(st: _Sums, base_len: int) -> tuple[list[str], int, _Sums]:
    """Emit both print banks and the dispatch jump against a tight target.

    Both print banks add at most ``(46 / 224) * target + 2573`` tokens (proved
    ceiling ``(L * 126) // 100 + 3300``).  Tries a tight estimate first and
    refines once so end-padding stays small.
    """

    def _print_tail(cand: int) -> tuple[list[str], _Sums]:
        probe = st.clone()
        out: list[str] = []
        for digit, array in enumerate(_PRINT):
            out += _print_bank(probe, array, _ASCII_ZERO + digit, cand)
        out += _route(probe, _W)
        tail = [*["SEED"] * _dispatch_head(probe), "DIGEST", "LEAPFROG"]
        _replay(probe, tail)
        return out + tail, probe

    target = (base_len * 109) // 100 + 1800
    tail_tokens, st_end = _print_tail(target)
    if base_len + len(tail_tokens) >= target:
        target = (base_len * 126) // 100 + 3300
        tail_tokens, st_end = _print_tail(target)
    elif (refined := base_len + len(tail_tokens) + 520) < target:
        refined_tokens, refined_st = _print_tail(refined)
        if base_len + len(refined_tokens) < refined:
            target, tail_tokens, st_end = refined, refined_tokens, refined_st
    return tail_tokens, target, st_end


def _emit(
    weights: Sequence[int],
    pools: Sequence[int | None],
    *,
    io_modulus: int = _IO_MODULUS,
    unit: int = _LEAF_UNIT,
    constant_half: tuple[int, int] | None = None,
    toggle: "_ToggleTail | None" = None,
    thrifty: bool = True,
) -> tuple[list[str], int]:
    """Return everything but the leaf bodies, and where the leaf table starts.

    The table comes first, behind a jump from the empty machine that
    :func:`_merge_address` sizes against its own end; so its base is known
    before the prologue raises array 16 to it, and the chain after it has
    no length to wait for.  Ignored inputs, weight 0, are popped, and the
    last ones left to ``toggle``.
    """
    st = _Sums(io_modulus=io_modulus, thrifty=thrifty)
    sizes = [abs(weight) for weight in weights]
    table = sum(sizes) + unit
    if toggle is not None:
        # The last slot's token sits at ``sum(sizes)``; the tail follows it.
        table = sum(sizes) + 1 + toggle.room
    cont = _merge_address(st.h0, st.n0, table, io_modulus)
    base = cont - table
    tokens = _jump(st, cont)
    if len(tokens) >= base:  # pragma: no cover - _merge_address reserves it
        raise AssertionError("the table jump leaves no guard before the table")
    tokens += ["SEED"] * (cont - len(tokens))
    pairs = [(w, p) for w, p in zip(sizes, pools, strict=True) if p is not None]
    if constant_half is not None:
        guard, st = _half_guard(st, len(tokens), len(weights), *constant_half)
        tokens += guard
    tokens += _prologue(st, pairs, base)
    pos, ignored = len(tokens), 0
    for weight, pool in zip(weights, pools, strict=True):
        if not weight:
            ignored += 1
            continue
        if ignored:
            tokens += [*(_plant(st) if st.acc else []), *st.discard(ignored)]
            pos, ignored = len(tokens), 0
        level, st, pos = _level(st, weight, pool, pos)
        tokens += level
        if len(tokens) != pos:  # pragma: no cover - the merge address is the length
            raise AssertionError(f"level ended at {len(tokens)}, merged at {pos}")
    if toggle is not None:
        tokens += toggle.close(st)
        if st.nw != base:  # pragma: no cover - the prologue raise is exact
            raise AssertionError(f"the dispatch sum is {st.nw}, not {base}")
        return tokens, base
    tail_tokens, target, st = _close_print_tail(st, len(tokens))
    tokens += tail_tokens
    if st.nw != base:  # pragma: no cover - the prologue raise is exact
        raise AssertionError(f"the dispatch sum is {st.nw}, not {base}")
    if toggle is None and (
        (_W + st.hw) % _ARRAYS != _PRINT[0]
        or (_W + (st.hw + _W_STEP) % _MODULUS) % _ARRAYS != _PRINT[1]
    ):  # pragma: no cover - _dispatch_head solves both
        raise AssertionError(f"head {st.hw} misses the print pair")
    assert len(tokens) < target
    tokens += ["SEED"] * (target - 1 - len(tokens))
    tokens += ["SPRINT", "CONSUME", "PRONOUNCE"]
    return tokens, base


def _place_leaf(tokens: list[str], start: int, entry: str, unit: int) -> None:
    """Write an answer leaf and its resume guard."""
    tokens[start : start + unit] = _leaf(int(entry), unit=unit)
    if tokens[start - 1] == "SEED":
        tokens[start - 1] = "SPRINT"


def _constant_read(bit: str, inputs: int) -> str:
    """Seed an untouched print head using 48=6*8 or 49=7*7, then drain inputs."""
    # [ablations.constant_table_audit_20261101]: no head wraps in either dialect.
    value = int(bit)
    array = 5 + value
    seeds = 3 - 2 * value
    return " ".join(
        [
            *["SEED"] * array,
            "SPRINT",
            *["SEED"] * seeds,
            *["ACCEPT"] * inputs,
            "DIGEST",
            "PRONOUNCE",
        ]
    )


def slow_acv_mammalian_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return slow_acv_mammalian(
        request.table,
        cell_modulus=request.options.integer("cell_modulus"),
        io_modulus=request.options.integer("io_modulus"),
        leapfrog_resume=request.options.text("leapfrog_resume"),
    )
