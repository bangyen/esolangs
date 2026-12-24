"""suffolk generator tests."""

from itertools import product
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.suffolk import generator as boolean
from esolangs.languages.suffolk.tests.lookup_support import _suffolk_lookup
from esolangs.languages.suffolk.walk import walks
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.generators.boolean_runners import _runner
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import assert_three_parts, assert_two_halves
from tests.support.held_walks import check_walks
from tests.support.witness_tables import row_bits

run_suffolk = _runner("suffolk")


class TestSuffolk:
    def test_streaming_fold_scales_linearly(self) -> None:
        """Doubling a dense table stays below twice plus fixed setup."""
        sizes = []
        for n in (8, 9, 10):
            table = "".join(str((i * 73 + i.bit_count()) & 1) for i in range(2**n))
            # Parity of all but the last input: the counted sweep would ship.
            with (
                patch.object(boolean, "counted_lookup", return_value=None),
                patch.object(boolean, "signed_lookups", return_value=[]),
                patch.object(boolean, "chained_lookups", return_value=[]),
                patch.object(boolean, "walk", return_value=None),
            ):
                sizes.append(len(boolean.suffolk(table)))
        assert sizes == [1641, 2087, 2951]
        assert sizes[2] < 2 * sizes[1]

    @pytest.mark.medium
    def test_constant_tables_collapse_but_still_read(self) -> None:
        """Constants print after n reads, then stop at the first EOF probe."""
        # The walk takes a pass an input, these bounds a pass a record.
        with patch.object(boolean, "walk", return_value=None):
            _check_stored_input_records()
        _check_walked_records()
        for n, count in ((4, 2), (5, 1), (7, 1)):
            check_walks("Suffolk", walks, count, arity=n)

        from esolangs.languages.suffolk.interpreter import _Machine

        for n in range(1, 13):
            for bit in "01":
                length = 2 * n + 158 + 3 * int(bit)
                for options in ({}, {"width": 1}, {"balance": True}):
                    program = esolangs.generate(
                        "Suffolk", bit * (1 << n), **options
                    ).source
                    for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                        stdin = f"{row:0{n}b}"
                        io = ReadFirstIO(stdin + "Q", expected=n)
                        machine = _Machine("".join(program.split()), io)
                        for _ in range(length):
                            machine.step()
                        assert io.getvalue() == bit
                        assert io.input_char() == ord("Q")
                        io = ReadFirstIO(stdin, expected=n)
                        machine = _Machine("".join(program.split()), io)
                        written = WrittenState(machine.workspace_snapshot())
                        for _ in range(length + (7 if n == 1 else 2)):
                            machine.step()
                            written.sample(machine.workspace_snapshot())
                        assert machine.halted
                        assert io.getvalue() == bit
                        assert (
                            written.bits
                            == 15 + (length - 1).bit_length() + n.bit_length()
                        )
        assert sum(len(boolean.suffolk(f"{v:08b}")) for v in range(256)) == 112_412

    def test_size_tracks_steps_rather_than_ones(self) -> None:
        """Cost is one op per *step* of a half-table, not per one-row."""
        tables = "10000000 10010000 11100000 11101000 11111000 11111001 11111110"
        groups: dict[tuple[int, ...], set[int]] = {}
        for table in tables.split():
            half = len(table) // 2
            profile = tuple(
                sum(a != b for a, b in zip(part, f"{part[1:]}0", strict=True))
                for part in (table[:half], table[half:])
            )
            groups.setdefault(profile, set()).add(len(_suffolk_lookup(table)))
            assert len(boolean.suffolk(table)) <= len(_suffolk_lookup(table))
        assert sorted(groups) == [(1, 0), (1, 1), (1, 3), (3, 0)]
        assert all(len(sizes) == 1 for sizes in groups.values())  # profile fixes it
        assert min(groups[(1, 0)]) < min(groups[(3, 0)])  # more steps cost more
        assert min(groups[(1, 1)]) < min(groups[(1, 3)])

    @pytest.mark.parametrize(
        "table",
        ["11111110", "1111111111111110", "0111111111111111", "11111100"],
    )
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted print stage answers the original table, not its flip."""
        n = (len(table) - 1).bit_length()
        program = boolean.suffolk(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_suffolk(program, [str(b) for b in bits])
            assert got == table[combo], f"inputs {bits}"


@pytest.mark.parametrize("table", ["00", "1111", "0001", "01101001"])
def test_eof_continuation_only_prints_complete_records(table: str) -> None:
    from esolangs.languages.suffolk.interpreter import _Machine

    n = len(table).bit_length() - 1
    source = boolean.suffolk(table)
    rows = (len(table) - 1, 0, 1)
    io = ScriptedIO("".join(f"{row:0{n}b}" for row in rows) + "1" * (n - 1))
    machine = _Machine(source, io)
    for _ in range(len(source) * 6 * n):
        machine.step()
        # The published machine clears its accumulator at EOF and reruns.
        # The scripted runner also stops there. Allow each pass to continue.
        if machine.halted:
            machine._exhausted = False
    assert io.past_end > 1
    assert io.getvalue() == "".join(table[row] for row in rows)


def _check_walked_records() -> None:
    """A walk prints an answer a record and nothing for one cut short."""
    from esolangs.languages.suffolk.interpreter import _Machine

    for n in (2, 5, 8):
        table = "".join(str(int("11" in f"{row:0{n}b}")) for row in range(1 << n))
        sources = [*walks(table, n)]
        assert len(sources) == 1 + (n == 8)
        records = (3, 0, (1 << n) - 1, 1, 3)
        for source, cut in product(sources, range(n)):
            stdin = "".join(f"{r:0{n}b}" for r in records) + "1" * cut
            io = ScriptedIO(stdin)
            machine = _Machine(source, io)
            # A pass a read, and one more that finds no input left.
            for _ in range(len(source) * (len(stdin) + 2)):
                if machine.halted:
                    break
                machine.step()
            assert io.getvalue() == "".join(table[r] for r in records), cut
            assert machine.halted


def _check_stored_input_records() -> None:
    from esolangs.languages.suffolk.interpreter import _Machine

    for n in (2, 6, 8, 11):
        for ignored in (False, True):
            table = "".join(
                str((row >> int(ignored)).bit_count() % 2) for row in range(1 << n)
            )
            records = (0, (1 << n) - 1, (1 << n) // 3)
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Suffolk", table, **options).source
                commands = "".join(program.split())
                io = ScriptedIO("".join(f"{r:0{n}b}" for r in records))
                machine = _Machine(commands, io)
                written = WrittenState(machine.workspace_snapshot())
                count_steps(
                    machine,
                    3 * len(commands) + commands.index(",") + 1,
                    written=written,
                )
                assert io.getvalue() == "".join(table[r] for r in records)
                assert io.progress() == 3 * n
                assert io.past_end == 1
                if n >= 3:
                    # The streaming ceiling includes stale cells from earlier
                    # records, including their overlap with a later reader.
                    tape = max(19, 4 * n - 1)
                    streaming_ceiling = (
                        (len(commands) - 1).bit_length()
                        + max(6, n - 1)
                        + tape
                        + (3 * n).bit_length()
                        + 15
                        + max(0, n - 6)
                        + max(7, n + 1).bit_length()
                        + tape.bit_length()
                    )
                    assert written.bits <= streaming_ceiling
                io = ScriptedIO(f"{records[0]:0{n}b}Q")
                machine = _Machine(commands, io)
                for _ in commands:
                    machine.step()
                assert io.getvalue() == table[records[0]]
                assert io.input_char() == ord("Q")


def test_untagged_source_runs_every_record() -> None:
    lang = esolangs.Language("Suffolk")
    source = lang.generate("0001").source
    assert lang.run(source, stdin="0011").unwrap().output == "01"


@pytest.mark.medium
def test_workspace_of_projected_countdown_reader() -> None:
    from itertools import product

    from esolangs.languages.suffolk.interpreter import _Machine

    n = 11
    shape = "1011101000011100"
    active = (0, 3, 7, 10)
    table = "".join(
        shape[int("".join(bits[i] for i in active), 2)]
        for bits in product("01", repeat=n)
    )
    source = _suffolk_lookup(table)
    peak = 0
    for index, row in enumerate(product("01", repeat=len(active))):
        bits = ["0"] * n
        for position, bit in zip(active, row, strict=True):
            bits[position] = bit
        machine = _Machine(source, ScriptedIO("".join(bits)))
        written = WrittenState(machine.workspace_snapshot())
        count_steps(machine, len(source) + source.index(",") + 1, written=written)
        assert machine.io.getvalue() == shape[index]
        assert machine.halted
        peak = max(peak, written.bits)


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 11,132 chars as one lookup."""
    assert_two_halves("Suffolk", 3678)
    # Three tables of five inputs xored: 13,017 chars as two lookups.  At four
    # inputs each the state walk is shorter, 1,674 against 1,924.
    assert_three_parts("Suffolk", 3_175, 5)
