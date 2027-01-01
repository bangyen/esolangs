"""The simplest Shakespeare generator: recall the table from a stack, once a row.

Ford adds up the row, twice itself plus each input Ajax hears, and Ajax then
counts it down while Ford recalls entries.
"""

from esolangs.languages.shakespeare.stored import DECREMENT, reads


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    push = {"0": "Remember zero.", "1": "Remember a joy."}
    add = "Ford:Listen to your heart.Ajax:You are as big as the sum of I and twice you."
    return (
        "T.Ajax,a.Ford,a.Act I:a.Scene I:a.[Enter Ajax and Ford]Ajax:"
        + "".join(push[answer] for answer in reversed(table))
        + add * n
        + "Ford:You are as good as I.Scene II:a.Ajax:Recall a."
        "Am I as good as zero?If so,let us proceed to scene III."
        f"Ford:{DECREMENT}"
        "Let us proceed to scene II.Scene III:a.Ajax:Open your heart."
    )


ROUTES: dict[str, tuple[str, object]] = {
    "constants": ("constant_output", None),
    "entries pushed by name": (
        "_PUSHES",
        ("", {"0": "Remember zero.", "1": "Remember a joy."}),
    ),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "inputs read in a loop": ("stored._heard", reads),
    "words of four rows": ("PRIMES", {6: 67}),
    "words of six rows": ("stored_play", ...),
    "named words": ("stored._named", []),
    "state walk": ("machine", None),
    "two numbers in step": ("paired", None),
}
