"""Dimensional n=5 workspace: the byte lookup's peak over every decoded byte.

Rows of block k decode byte k; the other bytes add only through their bit
length, so fillers of bit length 8 bound them.  Prints, per filler and
slot, the peak over the block's rows and its value (187 at most, byte
253 or 255), then the lift of n = 4 tables by one ignored input (+15 bits
at most).  usage: five_workspace.py filler slot | five_workspace.py lift
"""

import random
import sys

import esolangs
from esolangs.languages.dimensional.tests.resource_witnesses import _bytes
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.vm import make_vm
from scripts.benchmark import WrittenState
from tests.proofs.deep.execution import run_to_answer
from tests.proofs.measurement import measure
from tests.support.witness_tables import row_bits

N = 5


def block_peak(table: str, slot: int) -> int:
    program = esolangs.generate("Dimensional", table)
    best = 0
    for row in range(8 * slot, 8 * slot + 8):
        stdin = esolangs.encode_inputs(
            "Dimensional", row_bits(row, N), truth_table=table
        )
        vm = make_vm("Dimensional", program, stdin=stdin)
        state = WrittenState(_capture_workspace(vm))
        run_to_answer(vm, sample=state.sample)
        best = max(best, state.bits)
    return best


def written(table: str) -> int:
    program = esolangs.generate("Dimensional", table)
    return measure("Dimensional", table, written=True, program=program)[1]


def lift(table: str, at: int) -> str:
    """The n = 5 table ignoring input ``at`` (0 most significant)."""
    rows = (f"{row:05b}" for row in range(32))
    return "".join(table[int(bits[:at] + bits[at + 1 :], 2)] for bits in rows)


if __name__ == "__main__":
    if sys.argv[1] == "lift":
        rng = random.Random(0)
        bases = [_bytes([255, 247])] + [
            "".join(rng.choice("01") for _ in range(16)) for _ in range(5)
        ]
        for base in bases:
            print(base, written(base), [written(lift(base, at)) for at in range(N)])
        sys.exit()
    filler, slot = int(sys.argv[1]), int(sys.argv[2])
    best = (0, 0)
    for value in range(256):
        cells = [filler] * 4
        cells[slot] = value
        table = _bytes(cells)
        if "0" in table and "1" in table:
            best = max(best, (block_peak(table, slot), value))
    print(filler, slot, best)
