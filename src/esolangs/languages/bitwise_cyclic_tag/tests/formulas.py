"""Source terms bounding a compiled shared tag diagram; zero otherwise."""

import math

from esolangs.generation.tag_diagram import peak_bits, worst_steps


def _split(program: str) -> tuple[list[str], int, int]:
    """Productions (commands up to each ``0``), queue bits, command count."""
    head, _, queue = program.partition(",")
    rules, current, commands = [], [], 0
    bits = iter(c for c in head if not c.isspace())
    for bit in bits:
        commands += 1
        if bit == "0":
            rules.append("".join(current))
            current = []
        else:
            current.append(next(bits, ""))
    return rules, sum(not c.isspace() for c in queue), commands


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: every tag step runs its production's commands: ceil(S/P) passes."""
    rules, queue, commands = _split(program)
    steps = worst_steps(rules, queue)
    return {"K": math.ceil(steps / len(rules)) * commands if steps else 0}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: 8 bits a queued bit, answer, latch and the head over the commands."""
    rules, queue, commands = _split(program)
    peak = peak_bits(rules, queue)
    return {"W": 8 * peak + 17 + commands.bit_length() if peak else 0}
