"""Declared completion and debugger attributes for bitwise_cyclic_tag."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    completion=Completion.HALTED,
    debug=DebugSpec(
        ip="ip",
        memory="memory",
        views=("head", "live", "read"),
        ip_shape="offset",
    ),
)
