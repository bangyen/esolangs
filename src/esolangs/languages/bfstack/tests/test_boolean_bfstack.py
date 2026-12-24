"""bfstack generator tests."""

import random

import pytest

import esolangs
from esolangs import run
from esolangs.generation.machine import Machine, machine
from esolangs.languages.bfstack import generator as boolean
from esolangs.languages.bfstack.generator import _bfstack_small
from esolangs.languages.bfstack.walk import walks
from esolangs.registry._certification import load as load_certification
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_an_ignored_input_costs,
    assert_saved_rows,
    assert_three_parts,
    assert_two_halves,
    constant_programs,
)

run_bfstack = _runner("bfstack")


class TestBfstack:
    @pytest.mark.medium
    @pytest.mark.parametrize("n", [7, 8, 9, 12])
    def test_byte_index_boundaries(self, n: int) -> None:
        """Eight-input blocks preserve the byte-0 row and high input bits."""
        rng = random.Random(n)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        program = boolean.bfstack(table)
        if n <= 9:
            rows = range(1 << n)
        else:
            special = {0, 127, 128, 255, 256, 2047, 2048, 4095}
            special |= set(rng.sample(range(1 << n), 32))
            rows = sorted(special)
        for row in rows:
            bits = [str((row >> i) & 1) for i in range(n - 1, -1, -1)]
            assert run_bfstack(program, bits) == table[row], (n, row)

    @pytest.mark.medium
    @pytest.mark.parametrize("bit", "01")
    def test_wide_constant_blocks_consume_every_input(self, bit: str) -> None:
        """Folded blocks drain their inputs and leave only one answer."""
        table = bit * 256 + ("1" if bit == "0" else "0") * 256
        program = boolean.bfstack(table)
        for row in (0, 255, 256, 511):
            bits = [str((row >> i) & 1) for i in range(8, -1, -1)]
            assert run_bfstack(program, bits) == table[row]
        constant = boolean.bfstack(bit * 4096)
        stdin = esolangs.encode_inputs("BFStack", [1] * 12) + "0\n"
        assert run("BFStack", constant + ",.", stdin=stdin).unwrap().output == bit + "0"

    @pytest.mark.medium
    def test_a_block_ignoring_an_input_reads_it_once(self) -> None:
        """A subtree whose halves agree reads and pops, branching neither."""
        rng = random.Random(9)
        dense = "".join(rng.choice("01") for _ in range(1 << 11))
        # Twelve inputs, all essential, but the second is ignored below a zero
        # first, where nine more still choose codes for two rows.
        table = dense[:1024] * 2 + dense
        program = boolean._bfstack_coded([1 << i for i in range(11, -1, -1)], table, 1)
        full = boolean._bfstack_coded([1 << i for i in range(10, -1, -1)], dense, 1)
        # The second half is `full`'s body; the first repeats one of its arms.
        assert len(program) < 1.6 * len(full)
        for row in range(0, 4096, 31):
            assert run_bfstack(program, list(f"{row:012b}")) == table[row], row

        rng = random.Random(9)
        dense = "".join(rng.choice("01") for _ in range(512))
        # Nine essential inputs exceed one byte block; the tenth is ignored.
        # Both halves still need branching, reaching the recursive discard.
        table = dense * 2
        program = boolean.bfstack(table)
        assert len(program) == len(boolean.bfstack(dense)) + 2
        for row in range(1024):
            bits = list(f"{row:010b}")
            stdin = esolangs.encode_inputs("BFStack", list(map(int, bits))) + "7"
            assert (
                run("BFStack", program + ",.", stdin=stdin).unwrap().output
                == table[row] + "7"
            )

    @pytest.mark.medium
    def test_the_eight_input_index_does_not_wrap(self) -> None:
        """The largest eight-input index is 255, including on a one row."""
        from esolangs.languages.bfstack.interpreter import _Machine

        language = esolangs.Language("BFStack")
        for witness in construction_boundaries(language.name)["eight_input_index"]:
            table = witness.table()
            artifact = language.generate(table)
            assert_saved_rows(
                language, artifact, table, (0, 1, len(table) // 2, len(table) - 1)
            )

        for table in ("1" * 252 + "0110", "0" * 255 + "1", "1" + "0" * 255):
            source = _bfstack_small(table, 8)
            for row in range(256):
                io = ScriptedIO(f"{row:08b}Q")
                machine = _Machine(source, io)
                while not machine.halted:
                    command = machine.code[machine.ind]
                    if command == "+":
                        assert machine.stk[-1] < 255
                    elif command == "-":
                        assert machine.stk[-1] > 0
                    machine.step()
                assert io.getvalue() == table[row]
                assert io.input_char() == ord("Q")

    def test_generated_structure_and_written_payload(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Program shape and the payload used by workspace proofs."""
        with monkeypatch.context() as patch:
            # A walk would answer these without the lookups' analysis.
            patch.setattr(boolean, "machine", lambda _: None)
            assert_analysis_complement("BFStack", "symmetric_lookup", "01101001")
            assert_analysis_complement("BFStack", "input_weights", "00010011")
        # Asymmetric: the index starts at the 1 its second input takes off.
        program = boolean._indexed("1101")
        assert program.startswith(">" + "+" * 48 + ">+,")
        assert program.count(",") == 2  # one read per input
        assert program.endswith("<.")
        for table in ("10", "0110", "0001", "11111110"):
            assert set(boolean.bfstack(table)) <= set("+,-.<>[]"), table

        from esolangs.languages.bfstack.descriptor import LANGUAGE
        from esolangs.languages.bfstack.interpreter import _Machine

        io = ScriptedIO("A")
        machine = _Machine(",.", io)
        machine.step()
        machine.step()
        assert machine.halted
        assert io.getvalue() == "A"
        state = machine.snapshot()
        assert state[-1] > 0
        assert load_certification(LANGUAGE).payload is not None
        assert load_certification(LANGUAGE).payload(state) == (*state[:3], 0)
        assert load_certification(LANGUAGE).payload(
            (*state[:-1], 100)
        ) == load_certification(LANGUAGE).payload(state)


@pytest.mark.medium
@pytest.mark.parametrize("held", [1, 2])
def test_codes_answer_with_inputs_ignored_anywhere(held: int) -> None:
    """Each code width alone, with skips before, among and after the reads."""
    size = 1 << held
    sequence = boolean._sequence(held, 1 << size)
    places = {sequence[i : i + size] for i in range(1 << size)}
    assert len(places) == 1 << size
    used, n = (1, 2, 4, 6), 8
    small = "0110100010110111"
    table = "".join(
        small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    weights, projected = boolean.input_weights(table, n)
    program = boolean._bfstack_coded(weights, projected, held)
    for row in range(1 << n):
        assert run_bfstack(program, list(f"{row:0{n}b}")) == table[row]


def test_codes_take_the_nearest_place() -> None:
    """Each code takes the place moving least; the first counts from 0."""
    places = {"a": [0, 4, 8], "b": [3, 7], "c": [1, 5]}
    assert boolean._codes(["a", "b", "a", "b", "c"], places) == [0, 3, 4, 3, 1]


@pytest.mark.medium
def test_a_raw_first_character_indexes_a_full_block() -> None:
    """Ten inputs, two held: the offset of 48 turns the block's entries."""
    rng = random.Random(10)
    table = "".join(rng.choice("01") for _ in range(1024))
    program = boolean.bfstack(table)
    assert program.lstrip(">+")[0] == ","
    assert program.lstrip(">+")[1] != "-"
    for row in (0, 47, 48, 207, 208, 511, 512, 767, 1023):
        assert run_bfstack(program, list(f"{row:010b}")) == table[row], row


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped() -> None:
    """``,<``, in a table that no walk answers shorter."""
    noise = f"{random.Random(8).getrandbits(256):0256b}"
    assert_an_ignored_input_costs("BFStack", 8, 2, inner=noise)


@pytest.mark.medium
def test_one_loop_walks_every_input() -> None:
    """Every order of the states, with inputs ignored anywhere."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(boolean.bfstack(adjacent)) == 179
    rules = (
        lambda row: row & row >> 1 > 0,
        lambda row: row % 5 == 0,
        lambda row: row % 5 > 0,
        lambda row: row.bit_count() % 3 > 1,
    )
    for rule in rules:
        rows = "".join(str(int(rule(row))) for row in range(16))
        found = machine(rows)
        assert found is not None
        for kept in ([0, 1, 2, 3], [1, 3, 4, 5], [0, 3, 6, 7]):
            n = kept[-1] + 1 + (kept[0] > 0)
            for walk in walks(found, n, kept, boolean._bfstack_decoder):
                assert walk.rindex(",") < walk.index(".")  # reads, then prints
                for row in range(0, 1 << n, 1 if n < 5 else 5):
                    bits = f"{row:0{n}b}"
                    answer = rows[int("".join(bits[at] for at in kept), 2)]
                    assert run_bfstack(walk, list(bits)) == answer, (kept, row)
    # An index past a byte is not tried.
    loop = (tuple(range(65)),) * 2
    wide = Machine(loop, (True,) * 65, 0)
    assert walks(wide, 2, [0, 1], boolean._bfstack_decoder)
    assert not walks(wide, 3, [0, 2], boolean._bfstack_decoder)


@pytest.mark.medium
def test_constant_leaf_preserves_shape_and_input_consumption(
    subtests: pytest.Subtests,
) -> None:
    """A constant needs only input discards and the printed literal."""
    for bit in "01":
        for n in [1, 2, 3, 8]:
            with subtests.test(bit=bit, n=n):
                if n == 1 and bit == "0":
                    _check_constants()
                    _check_identities()
                program = boolean.bfstack(bit * (1 << n))
                assert len(program) == n + 50 + int(bit)
                for row in range(1 << n):
                    assert run_bfstack(program, list(format(row, f"0{n}b"))) == bit
                stdin = esolangs.encode_inputs("BFStack", [1] * n) + "0"
                assert (
                    run("BFStack", program + ",.", stdin=stdin).unwrap().output
                    == bit + "0"
                )


@pytest.mark.medium
def test_small_tables_execute_with_the_specialized_route() -> None:
    """Exercise every small table and pin three-input source size."""
    total = 0
    for n in range(1, 4):
        for value in range(1 << (1 << n)):
            table = format(value, f"0{1 << n}b")
            program = boolean.bfstack(table)
            assert len(program) <= len(_bfstack_small(table, n))
            if n == 3:
                total += len(program)
            for row, expected in enumerate(table):
                assert run_bfstack(program, list(format(row, f"0{n}b"))) == expected
    assert total == 45_417


def _check_identities() -> None:
    from esolangs.languages.bfstack.interpreter import _Machine

    for n in range(1, 13):
        for selected in range(n):
            table = "".join(
                str((row >> (n - selected - 1)) & 1) for row in range(1 << n)
            )
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("BFStack", table, **options).source
                assert len(program.replace("\n", "")) == 2 * n - selected
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    bits = f"{row:0{n}b}"
                    io = ScriptedIO(bits + "Q")
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = 0
                    while not machine.halted:
                        if program[machine.ind] == ".":
                            assert io.reads == n
                        machine.step()
                        written.sample(machine.workspace_snapshot())
                        steps += 1
                        assert steps < 100
                    assert io.getvalue() == bits[selected]
                    assert io.past_end == 0
                    assert io.input_char() == ord("Q")
                    if not options:
                        assert steps == 2 * n - selected
                        assert (
                            written.bits
                            <= 12
                            + n.bit_length()
                            + len(program).bit_length()
                            + 6 * selected
                        )
    rng = random.Random(2026110209)
    identity = "01" * 128
    dense = "".join(rng.choice("01") for _ in range(256))
    for table in (identity + dense, dense + identity):
        program = boolean.bfstack(table)
        for row in (0, 1, 255, 256, 511):
            io = ScriptedIO(f"{row:09b}" + "Q")
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                if program[machine.ind] == ".":
                    assert io.reads == 9
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
            assert io.getvalue() == table[row]
            assert io.reads == 9
            assert io.input_char() == ord("Q")


def _check_constants() -> None:
    from esolangs.languages.bfstack.interpreter import _Machine

    for n, bit, options, program in constant_programs("BFStack", range(1, 13)):
        if not options:
            assert len(program.replace("\n", "")) == n + 50 + int(bit)
        peak = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("BFStack", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps == n + 50 + int(bit)
                assert (
                    written.bits
                    <= 6 + 6 * n + len(program).bit_length() + n.bit_length()
                )
                peak = max(peak, written.bits)
        if not options:
            assert peak == 6 + 6 * n + len(program).bit_length() + n.bit_length()


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 10,892 chars as one lookup."""
    assert_two_halves("BFStack", 1389)
    # Three tables of five inputs xored: 3,180 chars as two lookups.  At four
    # inputs each the state walk is shorter, 840 against 944.
    assert_three_parts("BFStack", 1425, 5)
