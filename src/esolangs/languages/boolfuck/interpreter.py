"""Interpreter for Boolfuck.

Syntax:
    ``+`` flips the current bit, ``<`` and ``>`` move the pointer, and ``[ ]``
    enclose a loop. ``,`` reads a bit and ``;`` writes one.

Execution:
    A loop runs while the current bit is 1.

Input/output:
    Bits move least-significant first, eight to a byte ("little endian").

Errors:
    ProgramError: Unbalanced brackets.

Decisions:
    * Noncommands are comments and take no step.
    * The tape extends in both directions.
    * Input is reduced modulo 256 per character, matching the package's byte
      interfaces.
    * EOF supplies zero bits, so a read never raises.
    * A partial output byte is padded with zero bits at halt.
"""

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.boolfuck.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.bit_tape import _BitTapeMachine
from esolangs.runtime.brackets import BracketProgram
from esolangs.runtime.io import IO


class _Machine(_BitTapeMachine):
    """Language-owned bit-tape machine."""

    _workspace_model = WorkspaceModel(
        "boolfuck-v1", ("control", "ones", "input_cursor")
    )


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain validated loops while each run owns its tape and byte buffers."""
    source = require_text_source(source, options, "boolfuck")
    program = BracketProgram.parse(source, commands=_Machine.commands)
    return RuntimePlan.driven(
        partial(_Machine, program), policy=CAPABILITIES.completion
    )


def _execute(code: str, io: IO) -> CompletionReport:
    """Execute Boolfuck and flush its final partial byte."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute Boolfuck and flush its final partial byte."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
