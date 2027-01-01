"""The corner every Vertical bar program ends in: its last loops at one place.

The two rows are read leftward, row 1 above row 0's, on columns 9 to 0.  The
counter comes in heading left with the pointer on a 0 one cell above the answer's
complement, over ``><`` on columns 8 and 7, which step up and back.  Then ``<?``
reads the complement.  A 1 turns up into a square on columns 6 to 9 that writes
0 and 1, and whose way back left on row 1 is that ``><``.  A 0 runs on past
column 3's ``?``, is made 1 and turned up, and comes back over ``0?1`` into a
loop on columns 2 to 4, where that ``?`` turns it over the 1.  No loop moves the
pointer for good, and both are entered heading right, on row 0: column 8 for a
0, column 4 for a 1, so each answer's dump is one text at every table and n.  No
cell is blank, as the page's grid has none: a pass over a 0 passes each ``?``
and a pass over a 1 is turned only where a loop needs it.

Column 0's two ``?`` also serve the start: the counter starts on the 1 at the top
right, wraps, turns down and left, and runs row 1 from its right end.
"""

#: Row 1 and row 0, from column 9 to column 0.
CORNER = "?><?<???1?"
CORNER_LOW = "?10?0?1?0?"
