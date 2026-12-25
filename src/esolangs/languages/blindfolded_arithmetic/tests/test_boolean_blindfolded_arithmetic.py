"""Tests for the Blindfolded Arithmetic Boolean generator."""

import pytest

from esolangs.generation.remainder import codes
from esolangs.languages.blindfolded_arithmetic.walk import _STATES
from tests.support.generator_support import (
    assert_every_row,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Blindfolded Arithmetic", table)


@pytest.mark.medium
def test_every_machine_walked_gets_its_codes() -> None:
    """The pass up the odd numbers ends at every count of states tried."""
    for states in range(2, _STATES + 1):
        for accepting in range(1, states):
            assert len(codes(states, accepting, 0, power=True)) == states
