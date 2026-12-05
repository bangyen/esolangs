"""Source terms bounding a shared tag diagram; zero for any other route."""

from esolangs.generation.tag_diagram import peak_bits, worst_steps


def _split(program: str) -> tuple[list[str], int]:
    head, _, queue = program.partition(",")
    return "".join(head.split()).split(";"), sum(not c.isspace() for c in queue)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: the diagram's exact worst tag steps, its all-ones row."""
    return {"K": worst_steps(*_split(program))}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: 8 bits a queued bit, latch and head over the diagram's queue bound."""
    rules, queue = _split(program)
    peak = peak_bits(rules, queue)
    return {"W": 8 * peak + 9 + (len(rules) - 1).bit_length() if peak else 0}
