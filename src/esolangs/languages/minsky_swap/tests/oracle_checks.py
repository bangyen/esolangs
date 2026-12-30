"""Revision 97869 commands; independent compact and readable parsers."""

import itertools
import random

import pytest

from esolangs.languages.minsky_swap.interpreter import _Machine
from tests.support import workspace_oracle as workspace

_WORKSPACE = workspace.workspace_model(
    "minsky-swap-v2", "instruction selected registers dumped input_cursor"
)


def _rmsn(text):
    """One RMSN command as (name, target), or None."""
    if text in ("inc();", "swap();"):
        return text[:-3], 0
    digits = text.removeprefix("decnz(").removesuffix(");")
    if len(digits) + 8 == len(text) and set(digits) <= set("0123456789"):
        return "decnz", int(digits or "1")
    return None


def _parse(source):
    commands = []
    lines = [text for raw in source.splitlines() if (text := raw.strip())]
    if lines and lines[0].startswith(("inc(", "swap(", "decnz(")):
        for text in lines:
            if (command := _rmsn(text)) is None:
                raise ValueError("line")
            commands.append(command)
    else:
        code, _, rest = source.partition("\n")
        numbers = [
            int("".join(group))
            for digits, group in itertools.groupby(
                rest.partition("\n")[0], lambda c: c in "0123456789"
            )
            if digits
        ]
        cursor = 0
        for char in code:
            if char == "+":
                commands.append(("inc", 0))
            elif char == "*":
                commands.append(("swap", 0))
            elif char == "~":
                if cursor == len(numbers):
                    raise ValueError("target")
                commands.append(("decnz", numbers[cursor]))
                cursor += 1
    return commands


def _model(source):
    try:
        program = _parse(source)
    except ValueError:
        return "syntax", [(None, False, "", 0, 0)]
    registers, pointer, pc, dumped, output = [0, 0], 0, 0, False, ""

    def view():
        return (
            (pc, pointer, tuple(registers), dumped, tuple(registers)),
            pc >= len(program),
            output,
            0,
            0,
        )

    trace = [view()]
    for _ in range(64):
        if pc >= len(program):
            break
        command, target = program[pc]
        next_pc = pc + 1
        if command == "inc":
            registers[pointer] += 1
        elif command == "swap":
            pointer = 1 - pointer
        elif registers[pointer]:
            registers[pointer] -= 1
        elif target:
            next_pc = target - 1
        pc = next_pc
        trace.append(view())
    if pc >= len(program):
        shown = [str(value) for value in registers]
        shown[pointer] = f"[{shown[pointer]}]"
        output = f"Register 1: {shown[0]}\nRegister 2: {shown[1]}\n"
        dumped = True
        trace.extend([view()] * 3)
    return None, trace


_agrees = workspace.source_checker(
    _model,
    (_WORKSPACE, lambda row: (*row[0][:4], row[-1])),
    lambda m: (*m.state, tuple(m.memory)),
    "λ\nunused",
)


def check_raw_minsky():
    corpus = []
    for n in range(4):
        for ops in itertools.product("+~*x", repeat=n):
            code = "".join(ops)
            corpus.extend(
                code + "\n" + " ".join([str(target)] * code.count("~"))
                for target in (0, 1, 2, 9)
            )
    rng = random.Random(20261103)
    for _ in range(128):
        ops = rng.choices("+~*", k=12)
        targets = [rng.randrange(15) for c in ops if c == "~"]
        corpus.append("".join(ops) + "\n" + ", ".join(map(str, targets)))
        values = iter(targets)
        corpus.append(
            "\n".join(
                "inc();"
                if c == "+"
                else "swap();"
                if c == "*"
                else f"decnz({next(values)});"
                for c in ops
            )
        )
    corpus += [
        "~",
        "~~\n1",
        "inc();swap();",
        "inc(1+2);",
        "inc();\n+",
        "decnz();",
        "decnz(0);\ninc();",
        "inc(9);\nswap(5);\ninc();",
        "x~ +\n\u0662",
        "~+\n-2",
        "+\n1\n~",
        "INC();",
        "+ comment inc( here\n",
        "inc();\ndecnz(\u0663);",
        "λ\n",
        "~+\n0",
    ]
    results = [_agrees(_Machine, code) for code in corpus]
    assert {error for error, _ in results} == {None, "syntax"}
    assert any(not trace[-1][1] for error, trace in results if not error)
    # the repo's zero-target fallthrough
    assert _model("~+\n0")[1][-1][2] == "Register 1: [1]\nRegister 2: 0\n"
    controls = {
        "swap": "*+",
        "decrement": "+~\n1",
        "jump": "~+\n2",
        "zero": "~+\n0",
        "syntax": "~",
        "dump": "+",
        "input": "+",
    }
    for fault, source in controls.items():

        class Fault(_Machine):
            mode = fault

            def __init__(self, code, io):
                super().__init__(code + "\n1" if self.mode == "syntax" else code, io)

            def step(self):
                pc, pointer, regs, dumped = self.state
                if self.halted:
                    super().step()
                    if self.mode == "dump":
                        self.io.print_str("extra")
                    return
                command = self.prog[pc]
                if (self.mode == "swap" and command == "*") or (
                    self.mode == "decrement" and command == "~"
                ):
                    self.state = pc + 1, pointer, regs, dumped
                elif self.mode == "jump" and command == "~":
                    self.state = self.targets[pc], pointer, regs, dumped
                elif self.mode == "zero" and command == "~":
                    self.state = 0, pointer, regs, dumped
                else:
                    if self.mode == "input":
                        self.io.input_char()
                    super().step()

        with pytest.raises(AssertionError):
            _agrees(Fault, source)
    workspace.check_erasures(_WORKSPACE, _agrees, _Machine, "+*+")
    return len(corpus), len(controls)
