"""Revision 195344 operations; the repo fixes greeting and song punctuation."""

import itertools
import random
from functools import cache

import pytest

from esolangs.languages.hq9.interpreter import _Machine
from tests.support import workspace_oracle as workspace

_WORKSPACE = workspace.workspace_model("hq9-v1", "instruction accumulator input_cursor")


@cache
def _song():
    names = ["no more bottles", "1 bottle", *(f"{n} bottles" for n in range(2, 100))]
    verses = []
    for n in reversed(range(100)):
        first = f"{names[n]} of beer on the wall, {names[n]} of beer."
        last = (
            f"Take one down and pass it around, {names[n - 1]}"
            if n
            else "Go to the store and buy some more, 99 bottles"
        )
        verses.append(
            first[0].upper() + first[1:] + "\n" + last + " of beer on the wall.\n"
        )
    return "\n".join(verses)


def _model(source):
    # A comment takes no step: the cursor stands only on the four commands.
    commands = [i for i, char in enumerate(source) if char in "HhQq9+"]
    output = ""
    start = commands[0] if commands else len(source)
    trace = [((start, 0, source, (0,)), not commands, "", 0, 0)]
    for k, i in enumerate(commands[:64]):
        char = source[i]
        if char in "Hh":
            output += "Hello, world!\n"
        elif char in "Qq":
            output += source
        elif char == "9":
            output += _song()
        acc = source[: i + 1].count("+")
        after = commands[k + 1] if k + 1 < len(commands) else len(source)
        trace.append(((after, acc, source, (acc,)), after == len(source), output, 0, 0))
    if len(commands) <= 64:
        trace.extend([trace[-1]] * 3)
    return None, trace


def _agrees(factory, source):
    workspace.agrees(
        _model(source),
        (factory, source, "λ\nunused"),
        (_WORKSPACE, lambda row: (*row[0][:2], row[-1])),
        lambda m: (*m.state, m.code, tuple(m.memory)),
        context=source,
    )


def check_raw_hq9():
    atoms = "HhQq+x"
    corpus = ["".join(p) for n in range(4) for p in itertools.product(atoms, repeat=n)]
    rng = random.Random(20261103)
    corpus += ["".join(rng.choices(atoms, k=16)) for _ in range(128)]
    corpus += ["9", "99", "+9Q", "H9h", "Q\x00λ\n", "+" * 80, "λ\n"]
    corpus.append("Q" + "+" * 80)
    for source in corpus:
        _agrees(_Machine, source)
    assert len(_song().split("\n\n")) == 100
    controls = {
        "case": "h",
        "quine": "Qq",
        "acc": "+",
        "song": "9",
        "input": "+",
        "posthalt": "H",
    }
    for fault, source in controls.items():

        class Fault(_Machine):
            mode = fault

            def __init__(self, code, io):
                if self.mode in {"song", "quine"}:
                    write = io.print_str
                    io.print_str = lambda text: write(
                        "Q" if self.mode == "quine" else text[: text.rfind("\n\n") + 2]
                    )
                super().__init__(code, io)

            def step(self):
                pc, accumulator = self.state
                if self.halted:
                    if self.mode == "posthalt":
                        self.state = pc, accumulator + 1
                    super().step()
                    return
                if self.mode == "case" and self.code[pc] == "h":
                    self.state = pc + 1, accumulator
                    return
                if self.mode == "input":
                    self.io.input_char()
                super().step()
                if self.mode == "acc":
                    self.state = self.ip, 0

        with pytest.raises(AssertionError):
            _agrees(Fault, source)
    workspace.check_erasures(_WORKSPACE, _agrees, _Machine, "++Q")
    return len(corpus), len(controls) + 3
