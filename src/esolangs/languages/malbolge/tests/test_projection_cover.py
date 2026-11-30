"""Witness the Malbolge decoder certificate path.

``verify_decoder.py`` is a standalone script, so the certificate path it
exercises -- ``proof_packed_decoder.main`` (bounded selection) and
``check_cover`` (projection plus color accounting and truth masks) -- is
unreached in pytest coverage. These tests call the same functions directly.
"""

from __future__ import annotations

import pytest

from esolangs.languages.malbolge.generator import lookup_projection, lookup_request
from esolangs.languages.malbolge.generator.lookup_projection import select_bounded
from esolangs.languages.malbolge.generator.lookup_request import (
    SelectorRequest,
    prepare,
    select,
    unpack_request,
)
from esolangs.languages.malbolge.tests.proof_packed_decoder import (
    check_cover,
)
from esolangs.languages.malbolge.tests.proof_packed_decoder import (
    main as check_storage,
)


@pytest.mark.slow
def test_bounded_selection_reconstructs_a_valid_lookup() -> None:
    """One reconstructed lookup covers every selector slot (proof main)."""
    assert check_storage() == 0


@pytest.mark.slow
def test_projection_covers_every_selector_assignment() -> None:
    """Every physical answer projects, and the phases cover all assignments."""
    check_cover()


@pytest.mark.slow
def test_select_falls_back_to_bounded_selection_on_overflow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A fast-arena overflow in select() delegates to select_bounded()."""
    prepared = prepare()
    calls: list[SelectorRequest] = []
    original = select_bounded

    def spy(requested: SelectorRequest) -> tuple[bytes, int]:
        calls.append(requested)
        return original(requested)

    monkeypatch.setattr(lookup_projection, "select_bounded", spy)
    # The checkpoint alone fills the fast arena, so the first new node
    # overflows exactly as a genuine 400_000-node overflow would.
    monkeypatch.setattr(lookup_request, "_NODE_LIMIT", len(prepared.checkpoint.nodes))
    lookup, phase = select((0,) * 7)
    assert calls == [unpack_request((0,) * 7)]
    assert phase == 1
    assert isinstance(lookup, bytes)
    assert lookup
