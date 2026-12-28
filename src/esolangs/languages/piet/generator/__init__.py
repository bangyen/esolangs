"""Piet Boolean generator: strips or lanes of codels that push the table in pairs.

The pairs go down last first, the row number rolls one up, and the last input
picks its bit (:func:`~.operations._lookup`).  Where that is smaller, the same
commands take three lanes a codel high (:mod:`.lanes`).  Where a signed sum of
the inputs decides the table, one comparison or one remainder reads the answer
(:func:`~.operations._sums`).  A state machine is walked by a loop to the input's
end (:mod:`..ring`).

Size:
    O(T) codels; n=10 random 1847: 1,005 codels, n=10 parity: 54 codels,
    n=10 and: 56 codels.  Two adjacent ones: 78 codels at any n from 5.
    n=8 majority: 40 codels (scale 1).
    Constants use 4n+6-2b codels (scale 1), 2n+3-b steps and
    4+bl(2n+2-b)+bl(2n-1)+bl(n) written bits.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.languages.piet.generator.balance import balance, folded
from esolangs.languages.piet.generator.lanes import laned
from esolangs.languages.piet.generator.operations import _price, _programs, strip
from esolangs.languages.piet.generator.packing import _raster_score
from esolangs.languages.piet.ring import ringed
from esolangs.raster import Raster
from esolangs.runtime._program import Program


def _generate(table: str) -> Raster:
    """Return the strip of the narrowest command list for ``table``."""
    return strip(min(_programs(table, _validate_truth_table(table)), key=_price))


def _default(table: str) -> Raster:
    """Return the smallest of the strip, the lanes and the ring."""
    default = _generate(table)
    n = _validate_truth_table(table)
    if essential := essential_inputs(table, n):
        # Lanes that cannot be smaller are not laid out.
        found = laned(table, essential, n, _codels(default))
        default = min(default, found or default, key=_codels)
    return ringed(table, n, _codels(default)) or default


def _codels(image: Raster) -> int:
    return len(image.rows) * len(image.rows[0])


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
