"""Tests for the oBrainfuck interpreter."""

from itertools import pairwise

import pytest

import esolangs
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


@pytest.mark.slow
def test_every_lookup_answers_under_ordinal_pairing() -> None:
    """Each route answers its rows within the bounds, ignored inputs included."""
    for n in (1, 2, 3, 4, 5, 8, 9, 10):
        _check_lookups(n)


def _check_lookups(n: int) -> None:
    from esolangs.debugger import make_vm
    from esolangs.languages.brainfuck.tests.test_boolean_brainfuck import _tables
    from esolangs.languages.obrainfuck.generator import walk_lookup
    from tests.support.event_io import count_steps

    size = 1 << n
    for table in _tables(n) if n > 1 else ("01", "10"):
        program = esolangs.generate("oBrainfuck", table).source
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
                count_steps(vm, 10_000_000)
                assert vm.output == table[row]


def test_two_counters_answer_under_ordinal_pairing() -> None:
    """The two-counter route answers with crossed brackets."""
    import random

    from esolangs.debugger import make_vm
    from esolangs.generation.two_counters import two_counter_lookup
    from tests.support.event_io import count_steps

    for ignored in [(), (0,), (9,), (2, 8)]:
        used = [i for i in range(10) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:010b}"[i] for i in used), 2)]
            for row in range(1024)
        )
        program = two_counter_lookup(table, 10)
        assert "]]]" in program
        for row in range(0, 1024, 93):
            vm = make_vm("oBrainfuck", program, stdin=f"{row:010b}")
            count_steps(vm, 10_000_000)
            assert vm.output == table[row]


def test_few_states_are_walked_in_one_loop() -> None:
    """Every walk answers every row, ignored inputs at either end or inside."""
    from esolangs.languages.obrainfuck.walk import looped

    def adjacent(bits: list[int]) -> bool:
        return any(a & b for a, b in pairwise(bits))

    def shared(bits: list[int]) -> bool:
        half = len(bits) // 2
        return any(a & b for a, b in zip(bits, bits[half:], strict=False))

    for used in ([0, 1, 2, 3], [1, 2, 3], [0, 1, 2], [0, 2, 3]):
        for rule in (adjacent, shared):
            table = "".join(
                str(int(rule([row >> (3 - at) & 1 for at in used])))
                for row in range(16)
            )
            programs = looped(table, 4)
            # As read, and up to three orders read first.
            assert len(programs) >= 3
            for program in programs:
                for row in range(16):
                    assert _out(program, f"{row:04b}") == table[row], program
    bits = [[row >> at & 1 for at in range(12)] for row in range(1 << 12)]
    for rule, size in ((adjacent, 164), (shared, 221)):
        table = "".join(str(int(rule(row))) for row in bits)
        assert len(esolangs.generate("oBrainfuck", table).source) == size
