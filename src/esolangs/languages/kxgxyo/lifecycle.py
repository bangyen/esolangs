"""Declared kxgxyo completion: a halt, or an exact repeat for a spinning loop."""

from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._lifecycle import Completion

CAPABILITIES = MachineCapabilities(
    completion=Completion.PERIODIC,
    # A generated leaf prints, then spins in ``z r``; only a repeat ends it.
    self_halts=False,
    eof_is_a_value=True,
    debug=DebugSpec(ip="ip", stack="stack"),
    native_completions=frozenset((Completion.HALTED, Completion.PERIODIC)),
    complete_on_exact_repeat=True,
)
