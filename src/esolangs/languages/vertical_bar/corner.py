"""The corner every Vertical bar program ends in: its last loops at one place.

The two rows are read leftward, row 1 above row 0's, on columns 9 to 0.  The
counter comes in heading left with the pointer on a 0 one cell above the answer's
complement: ``<?`` turns a 1 up into a square that writes 0 and 1, and a 0 runs on,
is made 1 and turned up, and comes back over ``0?1`` into the next square.  Both
squares are entered heading right, on row 0: column 8 for a 0, column 4 for a 1,
so each answer's dump is one text at every table and n.

Column 0's two ``?`` also serve the start: the counter starts on the 1 at the top
right, wraps, turns down and left, and runs row 1 from its right end.
"""

#: Row 1 and row 0, from column 9 to column 0.
CORNER = "?  ?<? ?1?"
CORNER_LOW = "?10?0?1?0?"
