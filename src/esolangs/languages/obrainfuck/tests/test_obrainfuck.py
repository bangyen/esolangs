"""Tests for the oBrainfuck interpreter."""

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import ExecutionCapError
from esolangs.languages.obrainfuck.interpreter import ordinal_brackets, run
from esolangs.runtime.io import ScriptedIO


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_kth_opener_pairs_with_kth_closer() -> None:
    # Nested pairing would skip both prints at a zero cell; ordinal pairing
    # jumps from the first ``[`` to the first ``]`` and runs on.
    assert ordinal_brackets(",[.[-].]") == {1: 5, 5: 1, 3: 7, 7: 3}
    assert _out(",[.[-].]", "\0") == "\0"
    # Nonzero: ``]``1 returns to the first print, counting the cell down.
    assert _out(",[.[-].]", "\3") == "\3\2\1\0"
    # The page: "][ is a valid program that falls into an infinite loop".
    with pytest.raises(ExecutionCapError):
        Language("oBrainfuck").run(
            "][", limits=ExecutionLimits(max_steps=1000)
        ).unwrap()
    for code, position in (("[[]", 1), ("[]]", 2), ("]", 0)):
        with pytest.raises(ValueError, match=f"at position {position}"):
            ordinal_brackets(code)
    with pytest.raises(EOFError):
        _out(",")


@pytest.mark.medium
def test_every_lookup_answers_under_ordinal_pairing() -> None:
    """Each route answers its rows within the bounds, ignored inputs included."""
    for n in (1, 2, 3, 4, 5, 8, 9, 10):
        _check_lookups(n)


def _check_lookups(n: int) -> None:
    import esolangs
    from esolangs.debugger import make_vm
    from esolangs.languages.brainfuck.tests.test_boolean_brainfuck import _tables
    from esolangs.languages.obrainfuck.generator import walk_lookup
    from esolangs.languages.obrainfuck.proof_formulas import (
        scaling_terms,
        step_terms,
        tape_terms,
    )
    from tests.support.event_io import count_steps
    from tests.support.generator_support import measure_run

    size = 1 << n
    steps = step_terms(n, "")["E"]
    tape = tape_terms(n, "")
    for table in _tables(n) if n > 1 else ("01", "10"):
        program = esolangs.generate("oBrainfuck", table).source
        assert len(program) <= scaling_terms(n, "")["F"]
        programs = [program]
        if n > 1 and "1" in table and "0" in table:
            programs += [
                walk_lookup(table, list(range(n)), n, wrap=wrap)
                for wrap in (False, True)
            ]
        rows = range(size) if n < 5 else (0, 1, size // 3, size - 2, size - 1)
        for source in programs:
            for row in rows:
                vm = make_vm("oBrainfuck", source, stdin=f"{row:0{n}b}")
                if n > 2:
                    # Sampling the tape every step of a long walk takes minutes.
                    count_steps(vm, steps)
                    assert vm.output == table[row]
                    continue
                _, written = measure_run(vm, limit=steps)
                assert vm.output == table[row]
                assert written.bits <= tape["V"] + sum(
                    value.bit_length() for value in (tape["P"], n, len(program))
                )


def test_walk_stays_within_its_size_bound() -> None:
    import random

    from esolangs.languages.obrainfuck.generator import walk_lookup
    from esolangs.languages.obrainfuck.proof_formulas import walk_bounds

    for n in range(2, 13):
        bound = walk_bounds(n).chars
        rng = random.Random(n)
        for weights in ((1, 1, 1, 1), (1, 0, 1, 0), (0, 1, 0, 1)):
            rows = rng.choices(("00", "01", "11", "10"), weights, k=1 << n - 1)
            program = walk_lookup("".join(rows), list(range(n)), n, wrap=False)
            assert 0.8 * bound <= len(program) <= bound


def test_two_counters_answer_under_ordinal_pairing() -> None:
    """The two-counter route answers with crossed brackets, within its bounds."""
    import random

    from esolangs.debugger import make_vm
    from esolangs.generation.two_counters import two_counter_lookup
    from esolangs.languages.brainfuck.proof_formulas import counter_bounds
    from tests.support.generator_support import measure_run

    for ignored in [(), (0,), (9,), (2, 8)]:
        used = [i for i in range(10) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:010b}"[i] for i in used), 2)]
            for row in range(1024)
        )
        program = two_counter_lookup(table, 10)
        assert "]]]" in program
        bound = counter_bounds(10)
        assert len(program) <= bound.chars
        for row in range(0, 1024, 93):
            vm = make_vm("oBrainfuck", program, stdin=f"{row:010b}")
            _, written = measure_run(vm, limit=bound.steps)
            assert vm.halted
            assert vm.output == table[row]
            assert written.bits <= bound.tape + sum(
                value.bit_length() for value in (bound.pointer, 10, len(program))
            )
