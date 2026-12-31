"""SLOW ACV MAMMALIAN through the shared API, CLI and machinery."""

import pytest

import esolangs
from esolangs import run


@pytest.mark.medium
@pytest.mark.parametrize("word", ["comment", "seed"])
def test_mammalian_rejects_unknown_words_before_output(word) -> None:
    with pytest.raises(ValueError, match="unknown SLOW ACV MAMMALIAN command"):
        run(
            "SLOW ACV MAMMALIAN",
            f"PRONOUNCE {word}",
            limits=esolangs.ExecutionLimits(execution_timeout=1),
        ).unwrap()
