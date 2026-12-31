"""Declared post-halt completion and debugger attributes for smallfuck."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    completion=Completion.POST_HALT,
    # A cell stdin does not reach starts 0, so a short input reads 0s.
    eof_is_a_value=True,
    debug=DebugSpec(
        ip="ip", memory="memory", ptr="ptr", views=("ptr", "tape"), ip_shape="offset"
    ),
)
