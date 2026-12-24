"""Reads that fill a tape of frames, for a machine to walk in another order.

A frame-walking program (Boolfuck's) keeps a flag, an input and its states in
one frame an input, and loops while the flag is set.  Reading as it walks, it
takes the inputs in order, so two numbers in halves cost a state a value of the
first.  These loops fill every frame first: both halves in step, or from the end.
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text


def frame_orders(passes: int) -> list[list[int]]:
    """Return the orders :func:`frame_reads` can lay ``passes`` inputs in."""
    inputs = list(range(passes))
    if passes < 3:
        return [inputs[::-1]] if passes == 2 else []
    half = (passes + 1) // 2
    step = [at for place in range(half) for at in inputs[place::half]]
    return [inputs[::-1], step, step[::-1]]


def frame_reads(passes: int, width: int, flag: str, read: str, end: int) -> list[str]:
    """Return the text that reads the inputs in each of the orders.

    ``flag`` sets a frame's flag, and ``read`` goes from the flag to ``end``
    cells right of it, taking one input.  A text starts on a zero tape and ends
    on the first frame's flag, every flag set.
    """

    def go(frames: int, extra: int = 0) -> str:
        return move_text(0, frames * width + extra, ">", "<")

    def fill(frames: int) -> str:
        return f"[{read}{go(frames, -end)}]"

    leftward = (flag + go(-1)) * (passes - 1) + flag
    rightward = (flag + go(1)) * (passes - 1) + flag
    odd = passes % 2
    # Each half fills every second frame; the flags lead back between them,
    # and back from the end, which the second half passes by a frame if even.
    step = fill(2) + f"{go(-1 - 2 * odd)}[{go(-2)}]{go(2)}" + fill(2)
    step += f"{go(-2 + odd)}[{go(-1)}]{go(1)}"
    step_back = fill(-2) + f"{go(1 + 2 * odd)}[{go(2)}]{go(-2)}" + fill(-2)
    step_back += go(2 - odd)
    back = fill(-1) + go(1)
    texts = [rightward + back, leftward + step, rightward + step_back]
    return texts[: len(frame_orders(passes))]
