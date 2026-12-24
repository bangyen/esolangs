"""The halved sweep on its own, for Suffolk regression probes."""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import input_weights
from esolangs.languages.suffolk.generator import halved_sweep


def _suffolk_lookup(truth_table: str) -> str:
    """Build the halved sweep for a regression probe."""
    return halved_sweep(input_weights(truth_table, _validate_truth_table(truth_table)))
