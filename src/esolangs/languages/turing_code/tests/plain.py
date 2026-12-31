"""The simplest Turing Code generator: the table on the tape, halved an input.

``W`` erases the marker left of the inputs and ``R`` reads the next, writing
the marker over it; ``P`` or ``Q`` carries its bit to the table,
and ``K`` keeps the live cells at even places or ``D`` those at odd ones, so the
cells run in bit-reversed row order.  A true is 1 and a false 2; ``C`` writes 1
over a false that is left and 2 over a true.
"""

from esolangs.languages.turing_code.descriptor import TEMPLATE_CHAR

_RULES = """\
R{0,"",R,P|1,"",R,Q|"",0,R,C}
P{0,0,R,P|1,1,R,P|"","",R,K}
Q{0,0,R,Q|1,1,R,Q|"","",R,D}
K{2,2,R,D|1,1,R,D|0,0,R,K|"e","e",L,B}
D{2,0,R,K|1,0,R,K|0,0,R,D|"e","e",L,B}
B{0,0,L,B|2,2,L,B|1,1,L,B|"","",L,W}
W{0,0,L,W|1,1,L,W|"",0,R,R}
C{0,0,R,C|2,1,R,C|1,2,R,C|"e",0,Z,H}
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rows = (table[int(f"{at:0{n}b}"[::-1], 2)] for at in range(1 << n))
    cells = "".join("1," if row == "1" else "2," for row in rows)
    inputs = f"{TEMPLATE_CHAR}," * n
    return f'!!DTM\nset tape ["",{inputs}"",{cells}"e"]\nset state W\n{_RULES}'


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "blocks of rows": ("_depth", 0),
    "state walk": ("_walk", None),
    "table first": ("_table_first", ...),
}
