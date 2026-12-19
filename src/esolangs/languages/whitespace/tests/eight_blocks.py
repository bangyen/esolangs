"""Whitespace n=8: folded-literal instructions over all 81 block patterns.

constant_spans keeps only aligned spans of >= 64 rows, so at T=256 a
literal is four 64-row blocks, each 0, 1 or dense.  Instructions depend on
the pattern alone; each dense block gets its fewest push characters (value
1, or 2**63 + 1 for the top block so the table is 256 bits wide).  A pattern
whose cheapest folded push is not shorter than the plain push never folds.
"""

from itertools import product

from esolangs.languages.whitespace.generator import _folded_push, _push
from esolangs.languages.whitespace.interpreter import _parse

B = 64
out = []
for pat in product("01d", repeat=4):  # bottom block first
    if pat[3] != "d":
        continue  # 256 bits wide needs row 255 = 1 outside a ones run
    blocks = []
    for k, p in enumerate(pat):
        if p != "d":
            blocks.append(p * B)
        elif k == 3:
            blocks.append("1" + "0" * (B - 2) + "1")
        else:
            blocks.append("1" + "0" * (B - 1))
    t = "".join(blocks)
    f = _folded_push(t)
    if f is None:
        continue
    ins = len(_parse(f + "\n\n\n")[0]) - 1
    plain = len(_push(int(t[::-1], 2)))
    out.append((ins, len(f), plain, "".join(pat)))
out.sort(reverse=True)
for o in out:
    print(o)
