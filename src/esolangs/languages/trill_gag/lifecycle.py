"""Declared completion and debugger attributes for Trill Gag."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    # The interpreter halts itself on the first repeated lap boundary.
    completion=Completion.HALTED,
    debug=DebugSpec(ip="ip", memory="memory"),
)
