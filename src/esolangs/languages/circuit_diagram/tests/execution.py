"""Run a drawing on named rows, checking pulses, reads and written state."""

from functools import cache
from unittest import mock

import esolangs.languages.circuit_diagram.interpreter._functions as functions
from esolangs.languages.circuit_diagram.generator import (
    _linear_shared_layout,
)
from esolangs.languages.circuit_diagram.interpreter import _compile, _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def best_linear_fold(table, n):
    """Return the smallest-area complete fixed-order fold."""
    models: list = []
    _linear_shared_layout(table, n, models)
    return min(models, key=lambda m: m.bounds()[0] * m.bounds()[1])


def execute(table, code, rows=None):
    n = len(table).bit_length() - 1
    maximum = 0
    # Reparse avoidance: 21M-cell code took 8s/row, 290s for 36 rows.
    topology = _compile(tuple(code.splitlines()))
    expand = functions._expand_function_body
    expanded = cache(lambda gate, body, bindings: expand(gate, body, dict(bindings)))
    # Width substitution reuse cut n=7/8/9 from .24/.91/3.49s to .20/.75/2.67s.
    # Every function still executes; traces, output and input cursors matched.
    with mock.patch.object(
        functions,
        "_expand_function_body",
        new=lambda gate, body, bindings: expanded(gate, body, tuple(bindings.items())),
    ):
        for row in range(1 << n) if rows is None else rows:
            io = ScriptedIO(f"{row:0{n}b}")
            vm = _Machine(topology, io)
            assert io.progress() == n
            written = (
                WrittenState(vm.workspace_snapshot())
                if row in (0, (1 << n) - 1)
                else None
            )
            commands = 0
            while not vm.halted and commands <= 2 * n + 2:
                vm.step()
                commands += 1
                if written is not None:
                    written.sample(vm.workspace_snapshot())
            assert vm.halted
            assert io.getvalue() == table[row], (row, io.getvalue())
            assert commands <= 2 * n + 2
            if written is not None:
                assert written.bits <= 7 * (1 << n) + 2 * n - 9
            maximum = max(maximum, commands)
    return maximum
