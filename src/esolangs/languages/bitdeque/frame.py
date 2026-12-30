"""An input's setter, ``INVERT`` for 0 and ``INJECT`` for 1, and the jump after it.

The register is 1 before every setter.  ``INJECT`` puts that 1 at the head, so
the ``GOTO`` after it is taken; ``INVERT`` clears the register, so the ``GOTO``
falls through to what a 0 runs.  A loaded input lands at the head as itself, the
last loaded first, and the register is 1 again.
"""

from esolangs.generation.template import InputSlot, TemplateToken


def loaded(setter: InputSlot, at: int, *, restore: bool = True) -> list[TemplateToken]:
    """Return the load of the input whose setter is command ``at``, counted from 1.

    A 0 falls through to an ``INJECT`` of the 0 and an ``INVERT`` back to 1.
    Without ``restore`` the register holds the input after it, for a pop next.
    """
    zero = ["INJECT", "INVERT"] if restore else ["INJECT"]
    return [setter, f"GOTO {at + 2 + len(zero)}", *zero]


def dropped(setter: InputSlot, at: int) -> list[TemplateToken]:
    """Return an ignored input's setter: the deque as it was and the register 1.

    A 1 jumps to an ``EJECT`` of the 1 it put; a 0 is inverted back and jumps
    past it.
    """
    return [setter, f"GOTO {at + 4}", "INVERT", f"GOTO {at + 5}", "EJECT"]


def taken(setter: InputSlot, at: int, zero: list[str]) -> list[TemplateToken]:
    """Return the setter and ``zero``, which runs where the input is 0.

    ``zero`` starts with the register 0, pops nothing and ends with a 1, which
    it injects; a 1's setter jumps to the ``EJECT`` that takes either 1 back.
    The deque is as ``zero`` left it and the register 1.
    """
    return [setter, f"GOTO {at + 3 + len(zero)}", *zero, "INJECT", "EJECT"]
