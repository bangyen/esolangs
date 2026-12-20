"""Literal-seed command/workspace maxima and bootstrap-layout ceilings."""

from esolangs.languages.taglate.interpreter import _tokens
from esolangs.languages.taglate.shared import shared_bounds

#: The loop ending a four-row leaf's program; the shared route's bodies open
#: ``gyj`` too, but never end a program.
_PARITY = "gyjjegzfai"


def _commands(program: str) -> str:
    """The command lines as one string."""
    return "".join(program.partition("\n")[2].splitlines())


def _shared(program: str) -> tuple[int, int]:
    """A shared program's exact worst steps and peak bits; zero otherwise."""
    commands = _commands(program)
    if "gyj" not in commands or commands.endswith(_PARITY):
        return 0, 0
    return shared_bounds(program)


def _setup(program: str) -> int:
    """Commands before the first read of an empty-seed rebuild, else none."""
    seed, _, commands = program.partition("\n")
    if seed or not commands:
        return 0
    return _tokens(_commands(program)).index("h")


def _printable(program: str) -> int:
    """1 for four-row leaves, which only narrow and balanced layouts ship."""
    return int(_commands(program).endswith(_PARITY))


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count the commands before the first bootstrap read."""
    return {
        "B": _setup(program),
        "E": _shared(program)[0],
        "K": _printable(program),
    }


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Extract the setup prefix, token count and shared peak."""
    shared = _shared(program)[1]
    return {
        "B": _setup(program),
        "K": _printable(program),
        "R": 0 if shared else len(_tokens(_commands(program))),
        "W": shared,
    }
