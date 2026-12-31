"""The two readings of the step after a swap, for tests that run both."""

from collections.abc import Iterator
from contextlib import contextmanager
from unittest.mock import patch

from esolangs.languages.b_tapemark import interpreter

#: ``new`` moves the new first grid's marker (the interpreter's); ``old`` the
#: marker of the grid that executed the swap.
READINGS = ("new", "old")


@contextmanager
def reading(name: str) -> Iterator[None]:
    """Run the interpreter under ``name`` while the block lasts."""
    if name == "new":
        yield
        return
    assert name == "old", name
    with patch.object(interpreter, "_stepped", lambda executed, _now: executed):
        yield
