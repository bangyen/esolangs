"""The subtract-and-branch packed decoder alone, without the generators' races."""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.packed_decoder import _packed_nonconstant, _sbleq_constant


def packed_decoder(truth_table: str, *, direct: bool = False) -> str:
    """Emit the packed decoder for the variant; constants print a literal."""
    total = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(total, bit, direct=direct)
    return _packed_nonconstant(truth_table, total, direct=direct)
