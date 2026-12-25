"""Witness the Malbolge decoder certificate path.

``verify_decoder.py`` is a standalone script, so the certificate path it
exercises -- ``proof_packed_decoder.main`` (selection) and
``check_cover`` (projection plus color accounting and truth masks) -- is
unreached in pytest coverage. These tests call the same functions directly.
"""

from __future__ import annotations

import pytest

from esolangs.languages.malbolge.tests.proof_packed_decoder import (
    check_cover,
)
from esolangs.languages.malbolge.tests.proof_packed_decoder import (
    main as check_storage,
)


@pytest.mark.slow
def test_selection_reconstructs_a_valid_lookup() -> None:
    """One reconstructed lookup covers every selector slot (proof main)."""
    assert check_storage() == 0


@pytest.mark.slow
def test_projection_covers_every_selector_assignment() -> None:
    """Every physical answer projects, and the phases cover all assignments."""
    check_cover()
