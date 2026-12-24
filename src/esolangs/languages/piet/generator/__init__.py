"""Piet Boolean generator: a two-row strip that pushes the table in pairs.

The pairs go down last first, the row number rolls one up, and the last input
picks its bit (:func:`~.operations._lookup`).  One-hot and one-cold tables use
literal products; where few sums of signed input weights decide the table,
the sum is tested or picks the answer (:func:`~.operations._counts`).
Where the leading inputs leave two tables, one lookup's answer is the first
input of a second (:func:`~.operations._splits`).
A rest that splits again takes another.

Size:
    O(T) codels; n=10 random 1847: 1,492 codels, n=10 parity: 46 codels,
    n=10 and: 42 codels.
    Where its area is smaller, a shared route (:mod:`..shared`) holds the
    subtable index on the stack: two adjacent ones, n=16, 790 codels.
    A state machine is walked by a loop to the input's end (:mod:`..ring`): the
    same table, 68 codels at any n from 4.  Where the last inputs are ignored
    the loop may count them (:mod:`..walk`).  Two numbers' bits go in step:
    a & b nonzero on six bits each, 1,140 -> 186 codels.
    n=8 majority: 40 codels (scale 1), counting its essential inputs.
    Constants use 4n+6-2b codels (scale 1), 2n+3-b steps and
    4+bl(2n+2-b)+bl(2n-1)+bl(n) written bits.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.languages.piet.generator.balance import balance, folded
from esolangs.languages.piet.generator.operations import _operations, strip
from esolangs.languages.piet.generator.packing import _raster_score
from esolangs.raster import Raster
from esolangs.runtime._program import Program


def _generate(truth_table: str) -> Raster:
    """Return the strip of the narrowest command list for ``truth_table``."""
    return strip(_operations(truth_table, _validate_truth_table(truth_table)))


def _area(image: Raster) -> int:
    return len(image.rows) * len(image.rows[0])


def _default(table: str) -> Raster:
    """Return the strip, or the shared route or a walk where that is smaller."""
    from esolangs.languages.piet.ring import held_ring, ringed
    from esolangs.languages.piet.shared import shared_piet
    from esolangs.languages.piet.walk import walked

    default = _generate(table)
    default = shared_piet(table, _area(default)) or default
    n = _validate_truth_table(table)
    default = ringed(table, n, _area(default)) or default
    default = held_ring(table, n, _area(default)) or default
    if n - 1 in essential_inputs(table, n):
        return default
    return walked(table, n, _area(default)) or default


def _balance(truth_table: str, default: Raster) -> Raster:
    """Return the squarest fold, keeping the default when it is squarer."""
    return min(balance(truth_table, _generate(truth_table)), default, key=_raster_score)


def piet(truth_table: str, width: int | None = None, *, scale: int = 1) -> Raster:
    """Return a Piet raster computing the table."""
    if width is not None:
        return folded(truth_table, width).upscaled(scale)
    return _default(truth_table).upscaled(scale)


def piet_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table, _default(request.table))
    return piet(request.table, request.width)


def piet_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.table, request.raster_source())
