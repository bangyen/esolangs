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
def test_a_zero_quarter_indexes_into_the_scratch() -> None:
    """Every zero quarter's fold runs every row, inside a zero half too."""
    import random
    from itertools import product

    from esolangs.languages.obrainfuck.generator import _folded
    from tests.support.evaluation import _evaluate

    for bits, index, nested in product((3, 4, 6), range(4), (False, True)):
        rng = random.Random(bits * 8 + index * 2 + nested)
        quarter = 1 << (bits - 2 - nested)
        cells = [rng.choice("01") for _ in range(1 << bits)]
        cells[index * quarter : (index + 1) * quarter] = "0" * quarter
        if nested:
            cells[1 << (bits - 1) :] = "0" * (1 << (bits - 1))
        table = "".join(cells)
        program = _folded(table, quarter=True)
        if program is not None:
            assert _evaluate("oBrainfuck", program, inputs=bits) == table


@pytest.mark.medium
def test_two_rows_a_cell_at_either_shift() -> None:
    """Both layouts answer every row, ignored inputs in each place included."""
    import random

    from esolangs.languages.obrainfuck.generator import _packed
    from tests.support.evaluation import _evaluate

    rng = random.Random(2)
    core = [rng.choice("01") for _ in range(16)]
    for ignored in (None, 0, 2, 3, 4):
        bits = 4 + (ignored is not None)
        table = "".join(
            core[
                int(
                    "".join(c for i, c in enumerate(f"{r:0{bits}b}") if i != ignored), 2
                )
            ]
            for r in range(1 << bits)
        )
        for shift in (1, 2):
            program = _packed(table, shift)
            assert program is not None
            assert _evaluate("oBrainfuck", program, inputs=bits) == table


def test_two_counters_answer_under_ordinal_pairing() -> None:
    """The shipped program answers with crossed brackets, within its bounds."""
    import random

    import esolangs
    from esolangs.debugger import make_vm
    from esolangs.languages.brainfuck.proof_formulas import counter_bounds
    from esolangs.languages.obrainfuck.generator import counter_widths
    from tests.support.generator_support import measure_run

    for ignored in [(), (0,), (9,), (2, 8)]:
        used = [i for i in range(10) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:010b}"[i] for i in used), 2)]
            for row in range(1024)
        )
        program = esolangs.generate("oBrainfuck", table).source
        assert "]]]" in program  # only this route closes a nest
        bound = counter_bounds(10, counter_widths(10))
        assert len(program) <= bound.chars
        for row in range(0, 1024, 93):
            vm = make_vm("oBrainfuck", program, stdin=f"{row:010b}")
            _, written = measure_run(vm, limit=bound.steps)
            assert vm.halted
            assert vm.output == table[row]
            assert written.bits <= bound.tape + sum(
                value.bit_length() for value in (bound.pointer, 10, len(program))
            )
