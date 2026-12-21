"""Declared stepped completion and native cycle reports for Vertical bar."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    # The interpreter halts itself on the first repeated configuration.
    completion=Completion.HALTED,
    debug=DebugSpec(ip="ip", memory="memory", ip_shape="grid"),
)
