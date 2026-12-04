"""Minsky Swap's emitted characters: the commands line, then the jump targets."""

from decimal import Decimal


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Sum decimal widths of the stage targets before the held low bit."""
    rows = 1 << (n - 1)
    skips = (17 + 6 * (i + 1) + rows - (1 << (n - 2 - i)) for i in range(n - 1))
    return {"D": sum(Decimal(skip).adjusted() + 1 for skip in skips)}


def _full_chars(n: int, _: str) -> int:
    """Worst all-essential pair cascade, with every pair but one equal to 10."""
    if n == 1:
        return 51
    rows = 1 << (n - 1)
    end = 2 * rows + 6 * n + 13
    # All but one pair can target 13 while every high input stays essential.
    return (
        5 * rows
        + 8 * n
        + 23
        + 7 * (Decimal(end).adjusted() + 1)
        + 2 * scaling_terms(n, _)["D"]
    )


def witness(n: int) -> str:
    """The first-input projection attains the ignored-tail execution endpoint."""
    return "0" * (1 << (n - 1)) + "1" * (1 << (n - 1))


def source_witness(n: int) -> str:
    """The first-input negation attains the source maximum through n=5."""
    return "1" * (1 << (n - 1)) + "0" * (1 << (n - 1))


def _diagram_commands(program: str) -> int:
    """A diagram template's command count, or 0 for the other routes."""
    commands = program.split("\n", 1)[0]
    return len(commands) if commands.startswith("~~+*~*$") else 0


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: past line 1 a diagram only jumps forward, but for one leaf of at
    most four commands, so no command runs twice outside it."""
    count = _diagram_commands(program)
    return {"K": count + 5 if count else 0}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: a diagram's line, pointer, registers, dump flag and input cursor.

    The line stays within count + 1; the first register within 1; each
    ``+`` and run runs at most once, so the second within the count.
    """
    count = _diagram_commands(program)
    if not count:
        return {"W": 0}
    return {"W": 2 * (count + 1).bit_length() + 4}
