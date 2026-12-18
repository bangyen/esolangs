"""Piet Boolean generator: triple entries from four essential inputs.

Pushes three bits per entry, reads inputs into a row number, and ``roll``
selects its chunk; integer division extracts the bit. Small lookups stay packed.
One-hot and one-cold tables use literal products; majority and its complement
sum and compare essential inputs; native operations own the codel encoding.

Size:
    O(T) codels; n=10 parity: 1,065 codels (shared), n=10 and: 66 codels.
    Where its area is smaller, a shared route (:mod:`..shared`) holds the
    subtable index on the stack: mod3_narrow n=16 2,070 codels against
    393,615.
    n=8 majority: 87 codels (scale 1), counting its essential inputs.
    Triple strips trade area for commands ([ablations.chunked_entry_push]).
    Constant strips use 6n+12-3b codels (scale 1), 2n+3-b steps and
    4+bl(2n+3-b)+bl(2n-1)+bl(n) written bits; packing can reduce the area.
"""

from functools import cached_property
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import packed_cells
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.languages.piet.generator.balance import (
    _bounded_operations,
    balance,
    folded,
)
from esolangs.languages.piet.generator.operations import (
    _ADD,
    _DUPLICATE,
    _INITIAL,
    _MULTIPLY,
    _NOT,
    _OUT_NUMBER,
    _ROLL,
    _SUBTRACT,
    _candidates,
    _linear_candidates,
    _next_colour,
    _Operation,
    _operations,
    _push,
    _row_number,
    _select,
    compact_strip,
    strip,
)
from esolangs.languages.piet.generator.packing import _raster_score, smallest
from esolangs.raster import Raster
from esolangs.runtime._program import Program


class _ProgramPlan:
    """Share analysis and operations within one layout request."""

    def __init__(self, table: str) -> None:
        self.table = table
        self.inputs = _validate_truth_table(table)

    @cached_property
    def projection(self) -> tuple[list[int], str]:
        essential = essential_inputs(self.table, self.inputs)
        return essential, read_at(self.table, essential, self.inputs)

    @cached_property
    def linear(self) -> list[list[_Operation]]:
        essential, reduced = self.projection
        return _linear_candidates(reduced, essential, self.inputs) if essential else []

    @cached_property
    def candidates(self) -> list[list[_Operation]]:
        return _candidates(
            self.table, self.inputs, projection=self.projection, linear=self.linear
        )

    @cached_property
    def bounded(self) -> list[_Operation]:
        return _bounded_operations(self.table, candidates=self.candidates)


def _generate(truth_table: str, *, plan: _ProgramPlan | None = None) -> Raster:
    """Return the strip computing ``truth_table``."""
    if plan is None:
        operations = _operations(truth_table, _validate_truth_table(truth_table))
    else:
        operations = _operations(truth_table, plan.inputs, candidates=plan.candidates)
    return strip(operations, _INITIAL, _next_colour)


def _area(image: Raster) -> int:
    return len(image.rows) * len(image.rows[0])


def _smallest(truth_table: str, *, plan: _ProgramPlan | None = None) -> Raster:
    """Return the strip, or the least-area packed layout.

    The strip wins a tie; see [ablations.area_default].
    """
    if plan is None:
        plan = _ProgramPlan(truth_table)
    flat = _generate(truth_table, plan=plan)
    packed = smallest(plan.bounded, flat)
    return packed if _area(packed) < _area(flat) else flat


def _push_factored(value: int) -> list[_Operation]:
    """Push ``value`` using ``a * b + r`` when smaller than a literal block."""
    if value <= 16:
        return [_push(value)]
    a = isqrt(value)
    b, r = divmod(value, a)
    ops = [*_push_factored(a), *_push_factored(b), _Operation(_MULTIPLY)]
    if r:
        ops.extend([*_push_factored(r), _Operation(_ADD)])
    return ops


def _chunks(
    table: str,
    essential: list[int],
    inputs: int,
    *,
    flip: bool,
    factored: bool = False,
) -> list[_Operation]:
    """Store three bits per entry; retain the row to decode the selected bit."""
    op, push = _Operation, _push

    def push_count(value: int) -> list[_Operation]:
        return _push_factored(value) if factored else [push(value)]

    values = list(map(ord, packed_cells(table, 3)))
    count = len(values)
    operations = []
    for value in values:
        operations.extend([push(value)] if value else [push(1), op(_NOT)])
    operations += _row_number(essential, inputs, 0)
    operations += [
        op(_DUPLICATE),
        *push_count(count + 2),
        push(1),
        op(_ROLL),
        push(3),
        op((2, 0)),
    ]
    operations += _select(count)
    operations += [
        *push_count(count + 1),
        push(1),
        push(2),
        op(_SUBTRACT),
        op(_ROLL),
        push(3),
        op((2, 1)),
    ]
    # q(q+1)/2+1 is 1, 2, 4 for q=0,1,2.
    operations += [
        op(_DUPLICATE),
        push(1),
        op(_ADD),
        op(_MULTIPLY),
        push(2),
        op((2, 0)),
        push(1),
        op(_ADD),
        op((2, 0)),
        push(2),
        op((2, 1)),
    ]
    if flip:
        operations.append(op(_NOT))
    return [*operations, op(_OUT_NUMBER)]


def _default(table: str, *, plan: _ProgramPlan | None = None) -> Raster:
    """Return the default layout, or the shared route where its area is smaller."""
    from esolangs.languages.piet.shared import shared_piet

    default = _render_default(plan or _ProgramPlan(table))
    shared = shared_piet(table, _area(default))
    if shared is not None and _area(shared) < _area(default):
        return shared
    return default


def _render_default(plan: _ProgramPlan) -> Raster:
    """Use triple strips past the proved command crossover; retain linear families."""
    inputs = plan.inputs
    essential, reduced = plan.projection
    # The worst-command bound crosses at m=4: 96 -> 68.
    # At m=3, 00011111 actually loses39 ->56.
    # This command-admitted rule can enlarge individual tables.
    if len(essential) < 4 or plan.linear:
        return _smallest(plan.table, plan=plan)
    complement = reduced.translate(str.maketrans("01", "10"))
    factored = inputs >= 11
    operations = min(
        (
            _chunks(reduced, essential, inputs, flip=False, factored=factored),
            _chunks(complement, essential, inputs, flip=True, factored=factored),
        ),
        key=lambda operations: (
            sum(operation.size for operation in operations),
            len(operations),
        ),
    )
    # Two-codel columns at every chunk arity ([ablations.compact_chunks_20261217]).
    return compact_strip(operations, _INITIAL, _next_colour)


def _balance(
    truth_table: str, default: Raster, *, plan: _ProgramPlan | None = None
) -> Raster:
    """Balance the legacy strip, keeping the default when it is squarer.

    Before triple strips, seeding with the packed default left it
    unchanged on random tables; the strip gives -24.4% balanced area at
    n=7 and parity / majority -14% to -26% at n=7..9
    ([ablations.balance_strip_seed]).
    """
    seed = _generate(truth_table, plan=plan)
    operations = None if plan is None else plan.bounded
    return min(
        balance(truth_table, seed, operations=operations), default, key=_raster_score
    )


def piet(truth_table: str, width: int | None = None, *, scale: int = 1) -> Raster:
    """Return a Piet raster computing the table."""
    if width is not None:
        return folded(truth_table, width).upscaled(scale)
    return _default(truth_table).upscaled(scale)


def piet_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        plan = _ProgramPlan(request.table)
        return _balance(request.table, _default(request.table, plan=plan), plan=plan)
    return piet(request.table, request.width)


def piet_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.table, request.raster_source())
