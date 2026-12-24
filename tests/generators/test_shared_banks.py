"""Reject residual banks whose flags or blocks collide."""

import pytest

from esolangs.generation.shared_flag import flag_tree_body


def test_bank_requires_distinct_unused_descendant_flags(
    subtests: pytest.Subtests,
) -> None:
    for blocks, levels, result in [
        (((1, 0), (1, 4)), (1,), 6),
        (((1, 0), (1, 4)), (1, 1), 6),
        (((1, 0), (1, 4)), (0, 2), 6),
        (((1, 0), (1, 4)), (1, 3), 6),
        (((1, 0), (1, 4)), (1, 2), 5),
    ]:
        # A block at depth d may use any distinct unused flag at level >= d.  A
        # shallower flag would be rewritten by the ancestor that owns it before
        # the deferred dispatch runs, so that stays rejected; mixed depths do not.
        with (
            subtests.test(blocks=blocks, levels=levels, result=result),
            pytest.raises(
                ValueError, match="bank needs distinct unused descendant flags"
            ),
        ):
            flag_tree_body(
                "00010110",
                (0, 1, 2),
                4,
                result,
                shared_blocks=blocks,
                flag_levels=levels,
            )


def test_duplicate_residual_definitions_abort() -> None:
    with pytest.raises(ValueError, match="distinct residuals"):
        flag_tree_body(
            "01100110",
            (0, 1, 2),
            4,
            6,
            shared_blocks=((1, 0), (1, 4)),
            flag_levels=(1, 2),
        )
