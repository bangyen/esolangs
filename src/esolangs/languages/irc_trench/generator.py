"""IRC trench Boolean program generator: a one-row lookup read by layer 1.

The row starts with the table over the essential inputs, one ``0``/``1``
per row.  Layer 0 runs it first, pushing junk that is never popped, then
reads each input with ``?#``: a 1 runs ``,`` and resumes layer 1, so the
input's weight in ``^`` moves layer 1's pointer, and ``.`` halts it again.
Layer 1 starts on cell 0, so it stops on the row's entry; ``!`` pushes that
entry and ``~`` prints it.  An ignored input is read by a bare ``?``.

Only the page's stated readings carry the answer: ``!`` meets only ``0``
and ``1``, which push the same bit whichever layer runs them, and layer 1
is running when it does.  Every skip is layer 0's.

Size:
    ``2^(k+1) + 4k + n + 1`` chars over ``k`` essential inputs, one line;
    a constant table is ``n + 2``.  n=4 parity: 53 chars
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def irc_trench(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs read."""
    n = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, n)
    if len(table) == 1:
        # Nothing to look up: read the inputs and print the constant.
        return "?" * n + table + "~"
    last = max(i for i, w in enumerate(weights) if w)
    parts = [table]
    for i, weight in enumerate(weights):
        if not weight:
            parts.append("?")
            continue
        # ``.0`` halts layer 1 and pushes junk, or, if a 0 left it halted,
        # skips the ``0``.  After the last input ``,0`` resumes it instead,
        # or skips the ``0`` if a 1 left it running, so ``!`` reads it live.
        parts.append(f"?#,{'^' * weight}{',0' if i == last else '.0'}")
    parts.append("!~")
    return "".join(parts)


def irc_trench_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return irc_trench(request.table)
