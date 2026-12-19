"""Whitespace n=8, all inputs essential: per mask, max stack and heap over rows.

Heap holds the reads at power-of-two addresses, set by mask and row alone;
stack holds the literal and the powers, so the widest literal (2**255, 256
bits, plain or folded) gives its peak.  Prints mask, stack, heap,
ended + input cursor and their sum; usage: ``eight_masks.py lo hi``.
"""

import sys

import esolangs
from esolangs.languages.whitespace.generator import _lookup
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.vm import make_vm
from scripts.benchmark import WrittenState
from tests.proofs.deep.execution import run_to_answer
from tests.support.witness_tables import row_bits

N, T = 8, 256
TABLE = "0" * (T - 1) + "1"

for mask in range(int(sys.argv[1]), int(sys.argv[2])):
    src = _lookup(TABLE, N, list(range(N)), mask, counted=False)
    stack = heap = rest = 0
    for row in range(T):
        stdin = esolangs.encode_inputs(
            "Whitespace", row_bits(row, N), truth_table=TABLE
        )
        vm = make_vm("Whitespace", src, stdin=stdin)
        state = WrittenState(_capture_workspace(vm))
        run_to_answer(vm, sample=state.sample)
        # Per-component peaks: WrittenState exposes only their sum.
        names = state._model.components
        peak = dict(zip(names, state._peaks, strict=True))
        stack, heap = max(stack, peak["stack"]), max(heap, peak["heap"])
        rest = max(rest, peak["ended"] + peak["input_cursor"])
    print(mask, stack, heap, rest, stack + heap + rest, flush=True)
