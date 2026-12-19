"""Shared expressions preserve ordered paths and evaluator resource bounds."""

import random

import pytest

import esolangs
from checks.certification.resource_evidence import resource_bounds
from esolangs import run
from esolangs.languages.algebraic_programming_language.generator import (
    _apl_reduced_ordered,
    _apl_repeated_expressions,
    _split_reads,
    _Splitter,
)
from esolangs.languages.algebraic_programming_language.interpreter import _Machine
from esolangs.operations.boolean_io import read_answer
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState

NAME = "Algebraic Programming Language"


@pytest.mark.medium
@pytest.mark.parametrize("sharing", ["frames", "expressions"])
@pytest.mark.parametrize(("n", "band"), [(1, 0), (3, 0), (3, 1), (3, 3)])
def test_shared_expressions_obey_bounds_for_every_small_table(
    n, band, sharing, monkeypatch
) -> None:
    from esolangs.languages.algebraic_programming_language import interpreter as apl

    bounds = resource_bounds(NAME)
    execution = bounds["execution"].formula
    workspace = bounds["workspace"].formula
    positive = 0
    calls: list[str] = []
    original = apl._step_call

    def traced(state, frame, node, done, *, _calls=calls, _original=original):
        if not node[2] and node[1].isupper():
            _calls.append(node[1])
        return _original(state, frame, node, done)

    monkeypatch.setattr(apl, "_step_call", traced)
    span = 64 if n == 3 else 1 << (1 << n)
    perm = tuple(range(n))
    for value in range(band * span, (band + 1) * span):
        table = f"{value:0{1 << n}b}"
        if sharing == "frames":
            tree = _split_reads(_apl_reduced_ordered(table, perm))
            source, _ = _Splitter(n, tree, 1).split()
        else:
            plain = _apl_reduced_ordered(table, perm)
            source = _apl_repeated_expressions(plain)
            assert len(source) <= len(plain)
        lines = tuple(apl._blocks(source))
        # These builds are not raced: at n=3 they reach 86, the shipped ones 63.
        command_limit = 86 if n == 3 else execution(n, source)
        workspace_limit = workspace(n, source)
        for row, expected in enumerate(table):
            bits = [row >> shift & 1 for shift in range(n - 1, -1, -1)]
            machine = _Machine(lines, ScriptedIO(esolangs.encode_inputs(NAME, bits)))
            calls.clear()
            # Keep the native cycle-serial capacity control live.
            machine.snapshot()
            state = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                machine.step()
                steps += 1
                machine.snapshot()
                state.sample(machine.workspace_snapshot())
                assert len(machine.frames) <= 4 * n + 3
                assert sum(len(frame.work) for frame in machine.frames) <= 6 * n + 5
                assert len(machine._serials) <= 2 * len(source) + 2
            assert machine._serials
            assert read_answer(NAME, machine.io.getvalue()) == expected
            assert len(calls) == len(set(calls))
            assert len(calls) <= 3 * n + 1
            assert steps <= command_limit
            assert state.bits <= workspace_limit
            positive += bool(calls)
    if n == 3 and (sharing == "frames" or band in (1, 2)):
        assert positive > 0


@pytest.mark.medium
@pytest.mark.parametrize("n", [4, 5, 6])
def test_public_parity_uses_arithmetic_twins(n) -> None:
    table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    source = esolangs.generate(NAME, table).source
    assert "%2" in source
    assert "()=" not in source


@pytest.mark.medium
@pytest.mark.parametrize("n", [8, 10])
def test_named_groups_keep_large_input_bindings(n) -> None:
    table = format(random.Random(91026 + n).getrandbits(1 << n), f"0{1 << n}b")
    source = _apl_repeated_expressions(_apl_reduced_ordered(table, tuple(range(n))))
    definitions = source.count("=") - 1
    assert definitions > (26 if n == 10 else 0)
    for row in (0, (1 << n) // 2, (1 << n) - 1):
        bits = [int(bit) for bit in format(row, f"0{n}b")]
        actual = (
            run(NAME, source, stdin=esolangs.encode_inputs(NAME, bits)).unwrap().output
        )
        assert read_answer(NAME, actual) == table[row]


@pytest.mark.medium
def test_lookup_transitions() -> None:
    from esolangs.languages.algebraic_programming_language._lookup import (
        lookup_commands,
    )
    from scripts.docs.evidence import construction_boundaries

    for witness in construction_boundaries(NAME)["mask_lookup"]:
        table = witness.table()
        n = witness.arity
        program = str(esolangs.generate(NAME, table).source)
        commands = lookup_commands(n, program)
        assert bool(commands) == (n >= 5)
        assert (program.count("x=x*40+") == 40) == (n >= 12)
        for answer in "01":
            row = table.index(answer)
            bits = list(map(int, f"{row:0{n}b}"))
            machine = _Machine(program, ScriptedIO(esolangs.encode_inputs(NAME, bits)))
            steps = 0
            while not machine.halted:
                machine.step()
                steps += 1
            assert read_answer(NAME, machine.io.getvalue()) == answer
            if commands:
                assert steps == commands - 2 * (answer == "0")
    _check_ignored_last_input(lookup_commands)


def _check_ignored_last_input(lookup_commands) -> None:
    """The ignored-input prefix binds inputs in order: here f is ignored."""
    table = "110011" * 10 + "1100"  # period 6: the last input never matters
    program = str(esolangs.generate(NAME, table).source)
    assert program.rsplit("\n", 1)[1].startswith("0&a&b&c&d&e&f|")
    commands = lookup_commands(6, program)
    for row in range(64):
        bits = list(map(int, f"{row:06b}"))
        machine = _Machine(program, ScriptedIO(esolangs.encode_inputs(NAME, bits)))
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        assert read_answer(NAME, machine.io.getvalue()) == table[row], row
        assert steps == commands - 2 * (table[row] == "0")


def _lookup_ceiling(n: int) -> int:
    """The base-40 lookup's size with ceil(.188(w+1)) digits a w-bit chunk."""
    from esolangs.languages.algebraic_programming_language._lookup import (
        _EXTRACT,
        _OPERATORS,
        chunk_inputs,
    )

    k = chunk_inputs(n)
    blocks = 1 << (n - k)
    fixed = len(_EXTRACT + "F(,2**)") + 1 + 6 * (k - 1) + 5 * (blocks - 1)
    digits = -(-188 * ((1 << k) + 1) // 1000)
    return fixed + len(_OPERATORS) + blocks * (digits + 1)


def test_paired_block_size_bridge() -> None:
    from esolangs.languages.algebraic_programming_language._lookup import lookup_size

    assert 36**193 < 2**1000
    assert 11**100 < 36**67
    assert 2**1000 < 40**188
    # Base 40 wins from n=12; past n=24 the ceiling avoids 2^(n^2)-bit
    # arithmetic.
    for n in range(12, 25):
        assert lookup_size(n) <= _lookup_ceiling(n)
    for n in range(8, 1025):
        width = 8
        blocks = (1 << n) // width
        while blocks // 2 > (1 << (width - 2)) * ((1 << (width - 2)) - 1):
            width *= 2
            blocks //= 2
        count = min(1 << (width - 2), blocks // 2)
        operand = 193 * (count.bit_length() - 1) - 670
        size = lookup_size(n) if n <= 24 else _lookup_ceiling(n)
        assert 6000 * (blocks - 1) + blocks * operand >= 1000 * size
