"""Declared Globe completion and debugger attributes."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    completion=Completion.HALTED,
    # "unless the read failed due to end-of-file": a read at EOF is no
    # error, and an underfed program answers from the inputs it read.
    eof_is_a_value=True,
    debug=DebugSpec(ip="ip", memory="memory"),
)
