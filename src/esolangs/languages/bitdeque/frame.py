"""An input's setter, the last digit of a ``GOTO`` operand: ``0`` for 0, ``1`` for 1.

The register is 1 before every setter that counts, so its jump is taken, and the
digit picks the place: ``GOTO 20`` lands on command 20, ``GOTO 21`` on 21.  The
zero's place holds an ``INVERT`` and the one's, next to it, the code both share,
so a 0 runs one command more.  Places ending in 0 come ten commands apart: the
commands between a jump and its zero's place are never run, a ``POP`` each.  A
loaded input lands at the head as itself, the last loaded first, and the register
is 1 again.  An input nothing reads sits in a jump the register leaves untaken.

The pair is 0 and 1, the closest to the bits (docs/limitations.md).  It costs
one gap: commands count from 1, so the first zero's place is 10, not 5, five
``POP`` and a digit more, 21 characters a program (5 and 6 measured 285,205 over
the 122 tables of fbe2131d0, 0 and 1 287,654).
"""

from dataclasses import dataclass

from esolangs.generation.template import InputSlot, TemplateToken

#: The digits a setter fills, for 0 and for 1.
PAIR = ("0", "1")

#: The never-run command that fills the places before a zero's: the shortest.
_GAP = "POP"


@dataclass(frozen=True, slots=True)
class Jump(InputSlot):
    """``GOTO`` whose operand ends in an input's digit: ``stem`` is the rest."""

    stem: str = ""

    def __len__(self) -> int:
        """Return the command's width, ``GOTO``, a blank and the operand."""
        return len("GOTO ") + len(self.stem) + self.width


def jump(stem: str = "") -> Jump:
    """Return the setter of an operand that starts with ``stem``."""
    return Jump(len(PAIR[0]), PAIR, stem)


def aimed(at: int) -> tuple[list[TemplateToken], int]:
    """Return the setter at command ``at`` and its gap, and the zero's place.

    The zero's place is the next that ends in 0; the one's is after it.
    """
    zero = at + 1 + (int(PAIR[0]) - at - 1) % 10
    return [jump(str(zero // 10 or "")), *[_GAP] * (zero - at - 1)], zero


def loaded(at: int, *, restore: bool = True, kept: bool = False) -> list[TemplateToken]:
    """Return the load of the input whose setter is command ``at``, counted from 1.

    A 0 inverts the register first, so the ``INJECT`` both share stores the input.
    ``restore`` sets the register back to 1: a 1 jumps past the ``INVERT`` a 0
    runs, or, where ``kept``, a ``POP`` takes the 1 kept at the tail and a
    ``PUSH`` puts it back.  Without either the register holds the input.
    """
    setter, zero = aimed(at)
    back = (["POP", "PUSH"] if kept else [f"GOTO {zero + 4}", "INVERT"]) * restore
    return [*setter, "INVERT", "INJECT", *back]


def dropped() -> list[TemplateToken]:
    """Return an ignored input's setter, a jump the register leaves untaken."""
    return ["INVERT", jump(), "INVERT"]


def taken(at: int, zero: list[str]) -> list[TemplateToken]:
    """Return the setter at command ``at`` and ``zero``, which runs where it is 0.

    ``zero`` starts with the register 0 and ends with it 1; a 1 jumps past it.
    """
    setter, place = aimed(at)
    return [*setter, "INVERT", f"GOTO {place + 2 + len(zero)}", *zero]
