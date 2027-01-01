"""Tests for the moar cheese :3 interpreter."""

import random
import re

import pytest

import esolangs
from esolangs.exceptions import ProgramError
from esolangs.languages.moar_cheese_3.generator import (
    _REGISTERS,
    _lookup,
    _stop,
    _tree,
    _walk,
)
from esolangs.languages.moar_cheese_3.interpreter import _Machine, run
from esolangs.languages.moar_cheese_3.tests import moar_cheese_3_model as model
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_the_xkcd_random_number() -> None:
    assert _out("(4)") == "4"


def test_hello_world() -> None:
    code = "(H) (e) (l) (l) (o) (,) ( ) (w) (o) (r) (l) (d) (!)"
    assert _out(code) == "Hello, world!"


def test_the_infinite_loop_revisits_its_state() -> None:
    assert run_until_halt_or_cycle(_Machine("l(l) l", ScriptedIO())) is False


@pytest.mark.parametrize(
    ("data", "rules"),
    [("110", ["10", "0", ""])],
)
def test_the_cyclic_tag_encoding(data: str, rules: list[str]) -> None:
    # The page's encoding: the data bits, then l(1(rule) () ... l) l.
    encoded = " ".join(f"1({' '.join(f'({b})' for b in r)}) ()" for r in rules)
    code = " ".join(f"({b})" for b in data) + f" l({encoded} l) l"
    machine = _Machine(code, ScriptedIO())
    queue, seen = data, []
    for _ in range(10_000):
        if machine.halted:
            break
        frame = machine.frames[-1] if machine.frames else None
        if frame and machine.bodies[frame[0]][frame[1]][0] == "deq":
            seen.append("".join(machine.queue))
        machine.step()
    expected = []
    for step in range(len(seen)):
        expected.append(queue)
        if queue:
            queue = queue[1:] + (rules[step % len(rules)] if queue[0] == "1" else "")
    assert seen == expected
    assert machine.halted
    assert not queue


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        # A redefinition inside a body takes effect at the next call; the
        # running body finishes its old code.
        ("a((x) a((y))) a a", "xy"),
        # Undefined instructions, and defined ones with empty bodies, do nothing.
        ("q a() a (z)", "z"),
        # A dequeued byte runs as an instruction.
        ("(a) (b) a((c) ()) () (d)", "cd"),
        ("  (a)   (b)  ", "ab"),
        ("(a) (b) c( (c) ( )) c", "abc "),
    ],
)
def test_rulings(code: str, expected: str) -> None:
    assert _out(code) == expected


def test_a_tail_call_loop_keeps_one_frame() -> None:
    machine = _Machine("(1) (1) (1) 1((1) ()) ()", ScriptedIO())
    depths = set()
    for _ in range(200):
        machine.step()
        depths.add(len(machine.frames))
    assert max(depths) <= 2


def test_nested_definitions_do_not_use_python_recursion() -> None:
    depth = 1200
    code = "a(" * depth + "(x)" + ")" * depth + " a" * depth
    assert _out(code) == "x"


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("(0)(1)", "no space"),
        ("(()", "bad enqueue"),
        ("(é)", "printable"),
        # "a space-separated list of instructions": a newline, a tab and a
        # carriage return are errors, as separators or enqueued bytes.
        ("(a)\n(b)", "printable"),
        ("(a)\t(b)", "printable"),
        ("(a) (b)\r\n", "printable"),
        ("(\n)", "printable"),
    ],
)
def test_errors(code: str, message: str) -> None:
    with pytest.raises(ProgramError, match=message):
        _out(code)


def test_a_balanced_program_is_the_one_line() -> None:
    """Only spaces separate, so ``balance`` and ``width`` keep the default."""
    table = "0110100110010111"
    default = esolangs.generate("moar cheese :3", table)
    for options in ({"balance": True}, {"width": 20}):
        assert esolangs.generate("moar cheese :3", table, **options) == default
    assert "\n" not in str(default.source)
    rows = [
        default.evaluate([r >> 3 & 1, r >> 2 & 1, r >> 1 & 1, r & 1]).answer
        for r in range(16)
    ]
    assert "".join(rows) == table


@pytest.mark.parametrize("ignored", [(), (0,), (2,), (5,), (0, 3, 5)])
def test_every_program_answers_every_row(ignored: tuple[int, ...]) -> None:
    """Tables of six inputs, some of them ignored, in every program."""
    n = 6
    kept = [i for i in range(n) if i not in ignored]
    core = random.Random(n).choices("01", k=1 << len(kept))
    rows = [f"{row:0{n}b}" for row in range(1 << n)]
    table = "".join(core[int("".join(bits[i] for i in kept), 2)] for bits in rows)
    codes = [_tree(table), _lookup(table, n), _stop(table, n)]
    codes += [_walk(table, register) for register in _REGISTERS]
    for code in codes:
        assert code is not None
        for bits, answer in zip(rows, table, strict=True):
            calls = iter("ny"[int(bit)] for bit in bits)
            assert _out(re.sub(r"\$", lambda _, c=calls: next(c), code)) == answer


def test_a_few_states_are_named_calls() -> None:
    """Two adjacent ones: two states, the answer the queue, two characters an input.

    The second state is spelled where the first names it, and the first's
    ``n`` only ever leads to itself.
    """
    for n in (8, 12):
        table = "".join(str(int(row & (row >> 1) != 0)) for row in range(1 << n))
        artifact = esolangs.generate("moar cheese :3", table)
        assert artifact.source.startswith("(0) ")
        assert len(artifact.source) == 36 + 2 * n


@pytest.mark.medium
def test_a_table_past_its_names_spells_runs_by_their_halves() -> None:
    """At n=13 not every run of six has a name; none is an input's counter."""
    table = f"{random.Random(3).getrandbits(1 << 13):0{1 << 13}b}"
    artifact = esolangs.generate("moar cheese :3", table)
    for row in (0, 1, 2730, 4095, 4096, 5461, 8191):
        bits = [row >> at & 1 for at in reversed(range(13))]
        assert artifact.evaluate(bits).answer == table[row]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    examples = [
        "(4)",
        "(H) (e) (l) (l) (o) (,) ( ) (w) (o) (r) (l) (d) (!)",
        "l(l) l",
        "(0) (1) l(1((0) (1)) () l) l",
    ]
    corpus = [
        *model.programs(201115, 1500, examples),
        *generated("moar cheese :3", 1, 60),
    ]
    # Control: a copy whose dequeue on an empty queue does nothing, not halt.
    broken = broken_copy(
        model,
        'if not queue:\n                    return ("ok", "")',
        "if not queue:\n                    continue",
    )
    kinds = match_model("moar cheese :3", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 20
    assert kinds["caught"] > 100
