"""Covers :mod:`esolangs.languages.circuit_diagram.generator`."""

import random

import pytest

import esolangs
from esolangs.languages.circuit_diagram import generator as boolean
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    three_input_corpus_size,
)
from tests.support.witness_tables import row_bits, witnesses


class TestCircuitDiagram:
    """The Circuit Diagram generator (a real gate network, input-reading)."""

    @staticmethod
    def run_table(table: str) -> str:
        """Return the generated program's output for every input, in order."""
        from esolangs.languages.circuit_diagram.interpreter import run

        n = len(table).bit_length() - 1
        program = boolean.circuit_diagram(table).split("\n")
        results = []
        for index in range(len(table)):
            bits = format(index, f"0{n}b")
            stdin = "".join(f"{bit}" for bit in bits)
            io = ScriptedIO(stdin)
            run(program, io)
            results.append(io.getvalue())
        return "".join(results)

    def test_a_constant_table_is_never_complemented(self) -> None:
        """It is already one gate, so complementing only swaps the glyph."""
        assert self.run_table("1111") == "1111"
        assert self.run_table("0000") == "0000"

    @pytest.mark.parametrize("table", ["0000111100010001", "0000111101110111"])
    def test_equal_cofactors_from_different_gates_still_get_a_complement(
        self, table: str
    ) -> None:
        """The fold compares signals, not functions, so ``0001|0001`` muxes."""
        assert self.run_table(table) == table

    def test_four_input_primality(self) -> None:
        """The same function the wiki's own worked example computes."""
        primes = {n for n in range(2, 16) if all(n % d for d in range(2, n))}
        table = "".join("1" if n in primes else "0" for n in range(16))
        assert self.run_table(table) == table

    @pytest.mark.slow  # 256 builds, eight rows each
    def test_every_three_input_table_executes(self) -> None:
        """Every three-input table computes itself."""
        for table in witnesses(3):
            assert self.run_table(table) == table

    def test_each_run_prints_exactly_one_bit(self) -> None:
        """The output wire is live for exactly one generation."""
        from esolangs.languages.circuit_diagram.interpreter import run

        for table in ("0001", "0110", "00010111"):
            n = len(table).bit_length() - 1
            program = boolean.circuit_diagram(table).split("\n")
            for index in range(len(table)):
                stdin = "".join(f"{b}\n" for b in format(index, f"0{n}b"))
                io = ScriptedIO(stdin)
                run(program, io)
                assert len(io.getvalue()) == 1

    def test_input_lines_start_with_a_dash(self) -> None:
        """Each bit arrives on its own line, which the spec makes an input."""

        rows = boolean.circuit_diagram("00010111").rsplit("\n}\n", 1)[-1].split("\n")
        starts = [row for row in rows if row.startswith("-")]
        assert len(starts) == 3


@pytest.mark.medium
@pytest.mark.parametrize("bit", ["0", "1"])
def test_wide_constant_uses_native_sources_after_all_ports(bit) -> None:

    table = bit * 256
    program = boolean.circuit_diagram(table)
    assert program == "-\n" * 8 + ("(" if bit == "0" else ")") + "-:"
    assert _evaluate("Circuit Diagram", program, inputs=8) == table


@pytest.mark.medium
@pytest.mark.parametrize("kind", ["shared", "projected", "minterms"])
def test_wide_layouts_preserve_execution_and_written_state_bounds(kind) -> None:
    from esolangs.debugger import make_vm

    rng = random.Random(841)
    if kind == "shared":
        table = "".join(str(row.bit_count() % 2) for row in range(256))
    elif kind == "projected":
        residual = "".join(rng.choice("01") for _ in range(128))
        table = "".join(residual[((row >> 2) << 1) | (row & 1)] for row in range(256))
    else:
        table = "".join(rng.choice("01") for _ in range(256))
    program = boolean.circuit_diagram(table)
    for row in (0, 1, 128, 255):
        stdin = esolangs.encode_inputs("Circuit Diagram", list(map(int, f"{row:08b}")))
        vm = make_vm("Circuit Diagram", program, stdin=stdin)
        state = WrittenState(_capture_workspace(vm))
        commands = 0
        while not vm.halted and commands < 18:
            vm.step()
            state.sample(_capture_workspace(vm))
            commands += 1
        assert vm.halted
        assert vm.output == table[row]
        assert state.bits <= 7 * 256 + 2 * 8 - 9


def _check_saved_layout(language, artifact, table: str) -> None:
    restored = language.from_json(language.to_json(artifact))
    prepared = language.prepare(restored)
    n = len(table).bit_length() - 1
    for row in (0, 1, len(table) // 2, len(table) - 1):
        result = prepared.evaluate(row_bits(row, n))
        assert result.answer == table[row]
        assert result.observation.input_reads == n


@pytest.mark.parametrize(("inputs", "column", "negated"), [(8, 0, 0), (9, 8, 1)])
def test_a_single_input_table_past_the_competing_floor_builds(
    inputs: int, column: int, negated: int
) -> None:
    """One essential input is a wire, not a lookup."""

    table = "".join(
        str((row >> (inputs - 1 - column) & 1) ^ negated) for row in range(1 << inputs)
    )
    program = esolangs.generate("Circuit Diagram", table).source
    assert _evaluate("Circuit Diagram", program, inputs=inputs) == table


@pytest.mark.parametrize("n", [1, 2, 3, 4, 6, 7, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.circuit_diagram.interpreter import run

    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate(
                "Circuit Diagram", bit * (1 << n), **options
            ).source
            if not options:
                # By area: 4n cells below three inputs, else 3(n + 1).
                rows_, cols = (
                    len(program.splitlines()),
                    max(map(len, program.splitlines())),
                )
                assert rows_ * cols == min(4 * n, 3 * (n + 1))
            for row in rows:
                io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                run(program.splitlines(), io)
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_char() == ord("Q")


def test_three_input_corpus_size() -> None:
    assert three_input_corpus_size("Circuit Diagram") == 28439


def test_canonical_classifiers_drive_native_output(monkeypatch) -> None:
    from esolangs.generation.lookup import constant_output

    for owner, name, table, query in (
        (boolean, "constant_output", "00", constant_output),
    ):
        assert getattr(owner, name) is query

        def broken(table, query=query):
            value = query(table)
            assert value is not None
            return str(1 - int(value)) if isinstance(value, str) else 1 - value

        with monkeypatch.context() as fault:
            fault.setattr(owner, name, broken)
            program = esolangs.generate("Circuit Diagram", table)
        n = len(table).bit_length() - 1
        result = esolangs.run(
            "Circuit Diagram",
            program,
            stdin="0" * n,
            limits=esolangs.ExecutionLimits(max_steps=100),
        ).unwrap()
        assert (result.output, result.input_position, result.input_past_end) == (
            "1",
            n,
            0,
        )
        assert result.output != table[0]
