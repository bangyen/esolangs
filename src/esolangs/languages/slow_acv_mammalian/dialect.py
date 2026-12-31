"""Mammalian constants and dialect validation, independent of execution."""

from dataclasses import dataclass

#: Cells wrap at 256 ("any value from 0-255"); EXCRETE and PRONOUNCE take the
#: accumulator "modulo 255".
CELL_MODULUS = 256
IO_MODULUS = 255

#: Where execution resumes after a LEAPFROG: after the target instruction
#: (the default) or at it.
LEAPFROG_RESUMES = ("after", "at")

#: How many arrays the machine has; ``SPRINT`` moves the pointer mod this.
ARRAYS = 23


@dataclass(frozen=True)
class MammalianDialect:
    """The dialect setting: where a LEAPFROG resumes."""

    leapfrog_resume: str = "after"

    def __post_init__(self) -> None:
        """Reject an unsupported resume reading."""
        if self.leapfrog_resume not in LEAPFROG_RESUMES:
            raise ValueError("Mammalian leapfrog_resume must be after or at")


DEFAULT_DIALECT = MammalianDialect()
