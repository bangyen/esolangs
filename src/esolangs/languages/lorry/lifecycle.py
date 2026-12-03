"""Declared post-halt completion and debugger attributes for Lorry."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    completion=Completion.POST_HALT,
    eof_is_a_value=True,
    debug=DebugSpec(ip="ip", memory="memory", ptr="ptr", views=("ptr", "tank", "tape")),
)
