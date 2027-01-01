"""A tape a command, set from stdin, with an independent bracket-stack parser."""

from esolangs.exceptions import ArgumentError
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import observed
from tests.interpreters.semantic_oracles import Observation, bracket_pairs
from tests.support.workspace_oracle import workspace_model, workspace_view

_WORKSPACE = workspace_model("smallfuck-v2", "instruction pointer tape dumped")


def _model(code, stdin, cap=200):
    pairs = bracket_pairs(code)
    width = sum(char in "*<>[]" for char in code)
    io = ScriptedIO(stdin)
    text = io.input_all().removesuffix("\n")
    if set(text) - {"0", "1"} or len(text) > width:
        raise ArgumentError("the tape reads at most a 0 or 1 a cell")
    read = io.position(), io.progress()
    tape = [int(bit) for bit in text] + [0] * (width - len(text))
    pc, pointer, dumped, output = 0, 0, False, ""

    def command_at(at):
        # A comment takes no step: the cursor passes it with the command before.
        while at < len(code) and code[at] not in "*<>[]":
            at += 1
        return at

    pc = command_at(pc)

    def view():
        return ((pc, pointer, tuple(tape), dumped), pc == len(code), output, *read)

    trace = [view()]
    for _ in range(cap):
        if pc == len(code):
            break
        command = code[pc]
        if command == "*":
            tape[pointer] ^= 1
        elif command == "<" and pointer == 0:
            pc = len(code)
        elif command in "<>":
            pointer += 1 if command == ">" else -1
            if pointer == width:
                pc = len(code)
        elif command in "[]" and tape[pointer] == (command == "]"):
            pc = pairs[pc]
        if pc < len(code):
            pc = command_at(pc + 1)
        trace.append(view())
    if pc == len(code):
        cells = ["01"[bit] for bit in tape]
        if pointer < len(cells):
            cells[pointer] = f"[{cells[pointer]}]"
        lines = [" ".join(["Tape:", *cells])]
        lines += [f"Pointer: {pointer}"] * (pointer == len(tape))
        dumped, output = True, "\n".join(lines)
        trace.extend([view()] * 3)
    return trace


def oracle(code, stdin, cap):
    """Retain the legacy terminal observation while the model exposes boundaries."""
    state, halted, output, consumed, _ = _model(code, stdin, cap)[-1]
    return Observation(output, state[2], state[0], consumed, halted)


def check(factory, code, stdin):
    error = None
    try:
        trace = _model(code, stdin)
    except ArgumentError:
        io = ScriptedIO(stdin)
        io.input_all()
        trace, error = [(None, False, "", io.position(), io.progress())], "argument"
    except ValueError:
        trace, error = [(None, False, "", 0, 0)], "syntax"
    checked = workspace_view(trace, _WORKSPACE, lambda row: row[0], lambda m: m.state)
    assert observed(factory, code, stdin, checked, cap=200) == (error, trace)
    return trace
