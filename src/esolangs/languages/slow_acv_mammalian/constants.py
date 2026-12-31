"""Mammalian constants, independent of execution."""

#: Cells wrap at 256 ("any value from 0-255"); EXCRETE and PRONOUNCE take the
#: accumulator "modulo 255".
CELL_MODULUS = 256
IO_MODULUS = 255

#: How many arrays the machine has; ``SPRINT`` moves the pointer mod this.
ARRAYS = 23
