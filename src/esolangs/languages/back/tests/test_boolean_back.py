"""Covers :mod:`esolangs.languages.back.generator`."""

import random
from itertools import pairwise

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.debugger import make_vm
from esolangs.languages.back.generator import _back_ordered
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.proofs.deep.execution import run_to_answer
from tests.support.evaluation import _evaluate
from tests.support.event_io import count_steps
from tests.support.generator_support import (
    constant_artifacts,
    three_input_corpus_size,
)
from tests.support.witness_tables import row_bits, witnesses


class TestParameterizedBack:
    """Input-by-substitution generators for the no-input language Back."""

    def run_back(self, prog: str) -> str:
        # Back has no output instruction: it dumps the whole tape at halt.
        # The answer is the dump's last cell, under the head.
        from esolangs.languages.back.interpreter import run

        io = ScriptedIO()
        run(prog.splitlines(), io)
        return esolangs.read_answer("Back", io.getvalue())

    def instantiate(self, tpl: str, bits: list[int]) -> str:
        """Bind native source with explicitly declared setters."""
        from esolangs.languages.back.descriptor import PAIR

        bindings = esolangs.TemplateBindings(setters=(PAIR,) * len(bits))
        template = esolangs.TemplateArtifact(
            tpl,
            "Back",
            bindings,
            spans=tuple(runs(tpl, bindings.char, bindings.setters)),
        )
        return esolangs.Language("Back").instantiate(template, bits).source

    @pytest.mark.medium
    def test_constant_embedding_keeps_its_resource_bounds(self) -> None:
        from esolangs import generate, read_answer
        from esolangs.operations.instantiation import instantiate

        for n in (1, 2, 3, 6, 9, 12):
            for bit in "01":
                for width in (None, 1):
                    template = generate("Back", bit * (1 << n), width=width)
                    sizes = set()
                    for row in range(1 << n) if n <= 3 else (0, (1 << n) - 1):
                        source = instantiate("Back", template, row_bits(row, n))
                        sizes.add(len(source.source))
                        machine = make_vm("Back", source)
                        written = WrittenState(_capture_workspace(machine))
                        steps = run_to_answer(machine, sample=written.sample)
                        assert steps is not None
                        machine.step()  # Back dumps on the post-halt step.
                        written.sample(_capture_workspace(machine))
                        assert read_answer("Back", machine.output) == bit
                        if width is None:
                            # Four more since the row turns down and back west
                            # onto the halt: a row bit and the beam's turns.
                            assert written.bits == (
                                n + 7 + (3 * n + int(bit)).bit_length() + n.bit_length()
                            )
                    assert len(sizes) == 1

        table = "0" * 63 + "1"
        template = generate("Back", table)
        assert "\\" in template.source  # a nonconstant beam layout, not a flat constant
        commands = bits = 0
        for row, expected in enumerate(table):
            source = instantiate("Back", template, row_bits(row, 6))
            machine = make_vm("Back", source)
            written = WrittenState(_capture_workspace(machine))
            steps = run_to_answer(machine, sample=written.sample)
            assert steps is not None
            machine.step()
            written.sample(_capture_workspace(machine))
            assert read_answer("Back", machine.output) == expected
            commands = max(commands, steps)
            bits = max(bits, written.bits)
        # (154, 32) until the walk cleared its marks and halted west (2026-12-30).
        assert (commands, bits) == (200, 32)
        _check_preload_witnesses()

    def test_a_falling_beam_reuses_the_next_zero_subtree(self) -> None:
        """A one-edge onto an equal zero side draws no rows, and still answers."""
        rng = random.Random(5)
        table = "".join(rng.choice("01") for _ in range(128))
        program = _back_ordered(table).source
        assert len(program.splitlines()) < 80  # 84 when every one-edge is drawn
        for row in range(128):
            bits = [(row >> (6 - i)) & 1 for i in range(7)]
            assert self.run_back(self.instantiate(program, bits)) == table[row]

    def test_equal_subtrees_draw_no_test(self, monkeypatch) -> None:
        """A tree told that every subtree is the same answers its first row."""
        from esolangs.languages.back import generator

        analyze = generator.subtree_ids
        monkeypatch.setattr(
            generator,
            "subtree_ids",
            lambda table: [[0] * len(layer) for layer in analyze(table)],
        )
        program = _back_ordered("0001").source
        for row in range(4):
            bits = [row >> 1, row & 1]
            assert self.run_back(self.instantiate(program, bits)) == "0"

    def test_template_is_input_independent(self) -> None:
        """The template has one run per input, not hardcoded bits."""
        from esolangs.languages.back import generator as generators
        from esolangs.languages.back.descriptor import PAIR

        template = generators.back("0110")
        assert "{X" not in template
        assert len(runs(template, TEMPLATE_CHAR, (PAIR,) * 2)) == 2

    def test_each_input_is_stored_once(self) -> None:
        """Constant runs clear one scratch cell before the fixed answer cell."""
        from esolangs.languages.back.interpreter import _Machine

        _check_held_input_and_dump()
        for n, bit, options, template in constant_artifacts("Back", range(1, 13)):
            assert template.source.count(TEMPLATE_CHAR) == n
            if not options:
                # The row, a turn down at its end, and the row back to the halt.
                assert len(template.source) == 6 * n + 3 + 2 * int(bit)
            rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
            for row in rows:
                bits = list(map(int, format(row, f"0{n}b")))
                program = esolangs.Language("Back").instantiate(template, bits)
                assert len(program.source) == len(template.source)
                io = ScriptedIO()
                machine = _Machine(program.source.splitlines(), io)
                written = WrittenState(machine.workspace_snapshot())
                steps = 0
                while not machine.halted and steps < 3 * n + 6:
                    machine.step()
                    written.sample(machine.workspace_snapshot())
                    steps += 1
                assert machine.halted
                assert machine.tape == (0,) * n + (int(bit),)
                assert not io.getvalue()
                machine.step()
                written.sample(machine.workspace_snapshot())
                assert io.getvalue().split()[1 + n] == f"[{bit}]"
                if not options:
                    assert steps + 1 == 3 * n + 4 + int(bit) - row.bit_count()
                    assert (
                        written.bits
                        == n + 7 + (3 * n + int(bit)).bit_length() + n.bit_length()
                    )
        # 12,681 before the tree cleared the inputs it reads (2026-12-30).
        # 13,299 until the constant row turned back west onto its halt (2026-12-30).
        assert three_input_corpus_size("Back") == 13322

    def test_tree_uses_tape_decision_nodes(self) -> None:
        """The reflected decision tree retains its skip and both mirrors."""
        from esolangs.languages.back import generator as generators

        template = generators.back("0110")
        assert "+" in template
        assert "/" in template
        assert "\\" in template
        assert "*" in template  # leaves halt

    def test_the_natural_order_folds_its_aligned_dependency(self) -> None:
        """A one-input dependency folds wherever the input sits."""
        from esolangs.languages.back import generator as generators

        scattered = len(generators.back("10101010"))
        aligned = len(generators.back("11110000"))
        parity = len(generators.back("01101001"))
        assert scattered < parity
        assert aligned < parity

    def test_reordering_keeps_the_equal_width_embedding(self) -> None:
        """Reordered loads still cost the same for either bit."""
        from esolangs.languages.back import generator as generators

        for table in ("10101010", "11001100", "01101001"):
            template = generators.back(table)
            sizes = {
                len(self.instantiate(template, [(c >> (2 - i)) & 1 for i in range(3)]))
                for c in range(8)
            }
            assert len(sizes) == 1, f"{table} sizes {sorted(sizes)}"


@pytest.mark.parametrize("width", [1, 10, 20, 80])
def test_descending_loader_preserves_inputs_and_answers(
    width: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The narrower entry reads page-order runs into matching tape cells."""
    from esolangs.languages.back import generator as generators

    # The comb's width is the floor; no walk is drawn to a width.
    monkeypatch.setattr(generators, "grid_walks", lambda *_: [])
    runner = TestParameterizedBack()
    for n in range(1, 7):
        table = "".join(str((row * 73 + row // 3) & 1) for row in range(1 << n))
        plain = esolangs.generate("Back", table)
        template = esolangs.generate("Back", table, width=width)
        floor = max(map(len, plain.source.splitlines())) - 2
        assert max(map(len, template.source.splitlines())) <= max(width, floor)
        sizes = set()
        for row, expected in enumerate(table):
            bits = list(map(int, f"{row:0{n}b}"))
            program = esolangs.Language("Back").instantiate(
                template, bits, truth_table=table
            )
            sizes.add(len(program.source))
            assert runner.run_back(program.source) == expected
        assert len(sizes) == 1


def test_descending_loader_rendered_size_stays_linear() -> None:
    from esolangs.languages.back.generator import back

    sizes = []
    for n in range(6, 11):
        table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
        template = back(table, 1)
        assert max(map(len, template.splitlines())) < max(
            map(len, back(table).splitlines())
        )
        sizes.append(len(template))
    assert all(later <= 2 * earlier for earlier, later in pairwise(sizes))


@pytest.mark.medium
def test_vertical_leaf_finish_preserves_every_small_table() -> None:

    runner = TestParameterizedBack()
    for n in range(1, 4):
        for table in witnesses(n):
            template = esolangs.generate("back", table, width=1)
            for row, expected in enumerate(table):
                bits = [(row >> shift) & 1 for shift in range(n - 1, -1, -1)]
                code = esolangs.Language("back").instantiate(
                    template, bits, truth_table=table
                )
                assert runner.run_back(code.source) == expected
    # A wrapping one-column grid cannot halt heading west, so the halt's
    # ``*`` takes a second column (generator.py _halt_west).
    assert (
        max(map(len, esolangs.generate("back", "0110", width=1).source.splitlines()))
        == 2
    )
    assert (
        max(map(len, esolangs.generate("back", "0110", width=8).source.splitlines()))
        == 6
    )


@pytest.mark.parametrize("width", [1, 7, 80])
@pytest.mark.parametrize("n", [1, 2, 3, 5])
@pytest.mark.parametrize("bias", [0, 1])
def test_parity_accumulator_keeps_public_slots_and_provenance(
    n: int, bias: int, width: int
) -> None:

    table = "".join(str((row.bit_count() & 1) ^ bias) for row in range(1 << n))
    runner = TestParameterizedBack()
    generated = esolangs.generate("Back", table, width=width)
    assert generated.bindings.setters == (("-", "+"),) * n
    for template in (
        generated,
        serialization.from_json("Back", serialization.to_json("Back", generated)),
    ):
        for row, expected in enumerate(table):
            bits = list(map(int, f"{row:0{n}b}"))
            program = esolangs.Language("Back").instantiate(
                template, bits, truth_table=table
            )
            assert runner.run_back(program.source) == expected
            assert len(program.source) == len(generated.source)
            if width == 1:
                # A wrapping one-column grid cannot halt heading west, so the halt's
                # ``*`` takes a second column (generator.py _halt_west).
                assert max(map(len, program.source.splitlines())) == 2
        with pytest.raises(esolangs.TemplateError):
            esolangs.Language("Back").instantiate(
                template, [0] * n, truth_table="0" * len(table)
            )
    # A wrapping one-column grid cannot halt heading west, so the halt's
    # ``*`` takes a second column (generator.py _halt_west).
    assert (
        max(map(len, esolangs.generate("Back", table, width=1).source.splitlines()))
        == 2
    )


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped() -> None:
    """Borrowed loads preserve all three physical positions around the held bit."""
    from esolangs.generation.projection import input_weights
    from esolangs.languages.back.descriptor import PAIR

    n = 6
    bindings = esolangs.TemplateBindings(setters=(PAIR,) * (n + 1))
    inner = "".join(str(int(row.bit_count() == 1)) for row in range(1 << n))
    for at in (0, 3, 6):
        low = n - at
        table = "".join(
            inner[row >> (low + 1) << low | row & ((1 << low) - 1)]
            for row in range(2 * len(inner))
        )
        weights, kept = input_weights(table, n + 1)
        assert kept == inner
        program = _back_ordered(inner, None, weights).source
        template = esolangs.TemplateArtifact(
            program,
            "Back",
            bindings,
            spans=tuple(runs(program, bindings.char, bindings.setters)),
        )
        assert _evaluate("Back", template, inputs=n + 1) == table


def _drawn_plan(table, levels, n, vertical):
    """The replaced search: mark candidates, redraw, keep the ones that land."""
    from esolangs.generation.helpers import constant_span_test, subtree_ids
    from esolangs.languages.back.generator import _BackContext, _extent

    constant, ids = constant_span_test(table), subtree_ids(table)

    def walk(order, level, block, k, shared):
        size = 2 ** (levels - level)
        if level == levels - 1 or constant(block * size, (block + 1) * size):
            return
        if ids[level + 1][2 * block] == ids[level + 1][2 * block + 1]:
            walk(order, level + 1, 2 * block, k, shared)
            return
        if level == k:
            order.append(block)
        walk(order, level + 1, 2 * block, k, shared)
        if (level, block) not in shared:
            walk(order, level + 1, 2 * block + 1, k, shared)

    shared = set()
    for k in range(levels - 1):
        order = []
        walk(order, 0, 0, k, shared)
        follower = dict(pairwise(order))
        tried = {
            (k, a)
            for a, b in follower.items()
            if ids[k + 1][2 * a + 1] == ids[k + 1][2 * b]
        }
        if not tried:
            continue
        grid, where = _BackContext(
            truth_table=table,
            levels=levels - 1,
            n=n,
            vertical=vertical,
            shared=shared | tried,
            ids=ids,
        ).draw()
        height, column = _extent(grid)[0], 4 * k + 2
        owner = {cell: node for node, cell in where.items()}
        for _, a in tried:
            row = where[k, a][0] + 1
            # The fall's own clear, under the mirror, is part of the fall; an
            # untested node's clear has its ``+`` beside it.
            row += grid.get((row, column)) == "-" and (row, column - 1) not in grid
            while row < height and (row, column) not in grid:
                row += 1
            if owner.get((row, column)) == (k, follower[a]):
                shared.add((k, a))
    return shared


@pytest.mark.medium
def test_the_landing_rule_matches_drawing_the_tree() -> None:
    """The geometric rule picks the sets the draw-and-verify search kept."""
    from esolangs.generation.helpers import subtree_ids
    from esolangs.languages.back.generator import _BackContext

    rng = random.Random(7)
    tables = ["0" * 64, "01" * 32, "0" * 32 + "1" * 32]
    for n in (5, 6, 7, 8):
        for block in (2, 4, 8, 16):
            pool = ["".join(rng.choice("01") for _ in range(block)) for _ in range(2)]
            tables.extend(
                "".join(rng.choice(pool) for _ in range(2**n // block))
                for _ in range(2)
            )
        tables.append("".join("1" if rng.random() < 0.06 else "0" for _ in range(2**n)))
        tables.append("0" * 2 ** (n - 1) + "".join(rng.choices("01", k=2 ** (n - 1))))
    kept = 0
    for table in tables:
        levels = len(table).bit_length() - 1
        for vertical in (False, True):
            rule = _BackContext(
                truth_table=table,
                levels=levels - 1,
                n=levels,
                vertical=vertical,
                ids=subtree_ids(table),
            ).plan()
            assert rule == _drawn_plan(table, levels, levels, vertical)
            kept += len(rule)
    # 369 before untested nodes cleared their cell in the fall column (2026-12-30).
    # 324 before vertical halts turned west, blocking 15 falls (2027-01-01).
    assert kept == 309


def _check_held_input_and_dump() -> None:
    from esolangs.languages.back.interpreter import _Machine

    for n, used in ((1, (0,)), (3, (0, 2)), (8, (0, 2, 6)), (8, (1, 3, 7))):
        table = "".join(
            str(
                ((row >> (n - 1 - used[0])) & (row >> (n - 1 - used[-1])) & 1)
                ^ sum((row >> (n - 1 - bit)) & 1 for bit in used[1:-1]) % 2
            )
            for row in range(1 << n)
        )
        for options in ({}, {"width": 1}, {"balance": True}):
            template = esolangs.generate("Back", table, **options)
            for row in (0, (1 << n) // 3, (1 << n) - 1):
                source = esolangs.Language("Back").instantiate(
                    template, row_bits(row, n)
                )
                io = ScriptedIO("Q")
                machine = _Machine(source.source.splitlines(), io)
                count_steps(machine, 4999)
                machine.step()
                # The answer is under the head: last for the tree and a walk, two
                # cells past the chunk's last place for the chunk route.
                assert esolangs.read_answer("Back", io.getvalue()) == table[row]
                assert io.position() == 0
                assert io.input_char() == ord("Q")
    # The tree clears each input it reads: only the last cell, under the head,
    # is set, and only to the answer.
    template = esolangs.generate("Back", "0001")
    source = esolangs.Language("Back").instantiate(template, [1, 0])
    assert execute("Back", source).unwrap().output == "Tape: 0 0 [0]\nDirection: left"


def _check_preload_witnesses() -> None:
    from esolangs.languages.back.tests.witnesses import execution_witness

    for n in (1, 2, 3, 6):
        table = execution_witness(n)
        template = esolangs.generate("Back", table)
        source = esolangs.Language("Back").instantiate(template, [1] * n)
        machine = make_vm("Back", source)
        steps = run_to_answer(machine)
        assert steps is not None
        machine.step()
        assert esolangs.read_answer("Back", machine.output) == table[-1]


@pytest.mark.parametrize("m", [2, 3])
def test_packed_back_answers_around_ignored_inputs(m: int) -> None:
    """An ignored input is loaded with the tree's, or read among the last ones."""
    from esolangs.generation.projection import input_weights
    from esolangs.languages.back.generator import _packed_back

    rng = random.Random(m)
    core = [rng.choice("01") for _ in range(16)]
    for kept in ((0, 1, 2, 3), (1, 3, 4, 6), (3, 4, 5, 6)):
        n = 7
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
            for row in range(1 << n)
        )
        weights, dense = input_weights(table, n)
        layout = _packed_back(dense, weights, m)
        assert layout is not None
        template = esolangs.TemplateArtifact(
            layout.source,
            "Back",
            esolangs.TemplateBindings(setters=layout.setters),
            spans=layout.spans,
        )
        assert _evaluate("Back", template, inputs=n) == table
