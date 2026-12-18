"""Literal-seed command/workspace maxima and bootstrap-layout ceilings."""

import re

from esolangs.languages.taglate.generator import _OCTET_BASE
from esolangs.languages.taglate.interpreter import _tokens
from esolangs.languages.taglate.shared import shared_bounds

#: The shared route subtracts its first read at once, past n + 2L + 2 >= 7
#: rotations; the lookups read again (``heeeeeeh``), drop (``f``) or reach
#: ``b`` after three (``heeeb``).
_SHARED = re.compile(r"\nhe{7,}b")


def _shared(program: str) -> tuple[int, int]:
    """A shared program's exact worst steps and peak bits; zero otherwise."""
    return shared_bounds(program) if _SHARED.search(program) else (0, 0)


def _bootstrap(program: str) -> tuple[int, int] | None:
    """Setup and total tokens for an empty-seed rebuild, otherwise no setup."""
    if not program or program.partition("\n")[0]:
        return None
    tokens = _tokens("".join(program.partition("\n")[2].splitlines()))
    return tokens.index("h"), len(tokens)


def _wide_nibble(program: str) -> int:
    """1 for a four-row-leaf lookup over four or more kept inputs, else 0.

    Only narrow (bootstrapped) and balanced layouts ship it; the default
    program takes the eight-row lookup there.  Kept inputs are the reads
    less the discards: ``h e* f`` between reads, bare ``h`` before the print.
    """
    seed, _, body = program.partition("\n")
    if chr(_OCTET_BASE) in seed or _SHARED.search(program):
        return 0
    tokens = "".join(_tokens("".join(body.splitlines())))
    trailing = len(tokens[:-1]) - len(tokens[:-1].rstrip("h"))
    kept = tokens.count("h") - len(re.findall(r"he*f", tokens)) - trailing
    return int(kept >= 4)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count the commands before the first bootstrap read."""
    setup = _bootstrap(program)
    return {
        "B": setup[0] if setup else 0,
        "E": _shared(program)[0],
        "K": _wide_nibble(program),
    }


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Extract the bootstrap route, setup prefix and token count."""
    setup = _bootstrap(program)
    before, tokens = setup if setup else (0, 0)
    return {
        "C": int(setup is not None),
        "B": before,
        "R": tokens,
        "W": _shared(program)[1],
    }
