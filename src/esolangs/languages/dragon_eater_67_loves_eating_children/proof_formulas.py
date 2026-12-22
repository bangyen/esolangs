"""Source counts for the counted templates; a shared template's exact terms."""

from esolangs.languages.dragon_eater_67_loves_eating_children.generator import (
    CHUNKED_FROM,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_bounds,
)

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def _shared(n: int, program: str) -> tuple[int, int]:
    """Exact bounds where the tree formulas do not apply (shared.py).

    Only a shared template starts by building ``X = [E, hot]``: ``!v!v``.
    From n=4 the chunk lookup may ship, whose queue the tree formulas miss.
    """
    shared = program.startswith("!v!v!^!.^")
    if shared or n >= CHUNKED_FROM or program.endswith(_COUNTED_TAIL):
        return shared_bounds(program)
    return 0, 0
