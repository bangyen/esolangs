"""Literal I/O and independent Boolean expectations."""

from itertools import product

import pytest

import esolangs
from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    yayimhere_like_esolang_ii,
)
from esolangs.languages.yayimhere_like_esolang_ii.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO


def test_identity_echoes_bytes_and_halts() -> None:
    stdin = "\x00\n\xff"
    io = ScriptedIO(stdin)
    assert run("i", io) == 0
    assert io.getvalue() == stdin


@pytest.mark.parametrize("source", ["", "^i", "ii", "k"])
def test_malformed_prefix_term(source: str) -> None:
    with pytest.raises(ValueError, match=r"expression|operand|token"):
        _Machine(source, ScriptedIO(""))


def test_all_two_input_truth_tables() -> None:
    for digits in product("01", repeat=4):
        table = "".join(digits)
        source = yayimhere_like_esolang_ii(table)
        for row, expected in enumerate(table):
            io = ScriptedIO(chr(row >> 1) + chr(row & 1))
            assert run(source, io) == 0
            assert io.getvalue() == expected


def test_crossed_subtrees() -> None:
    table = "01101001"
    source = yayimhere_like_esolang_ii(table)
    for value in range(8):
        io = ScriptedIO("".join(chr(int(bit)) for bit in f"{value:03b}"))
        assert run(source, io) == 0
        assert io.getvalue() == str(value.bit_count() & 1)


def test_catalog_links_to_the_full_wiki_title() -> None:
    assert esolangs.describe("Yayimhere-like esolang II").wiki_url == (
        "https://esolangs.org/wiki/Yayimhere-like_esolang_II:_the_creature_named_"
        "%22you_are_all_destined_for_eternal_damnation%22_(aka_greg)_strikes_back!"
    )


def test_selector_fragment_costs_compose_with_opaque_children() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii import generator as g
    from esolangs.languages.yayimhere_like_esolang_ii.interpreter import _Node

    # a/m mark children; y is junk. Reaching a child with this stack is
    # precisely the entry condition for another fragment at the next input.
    cases = (
        (g._BEFORE + "a" + g._BETWEEN + "m" + g._AFTER, 1, "am", (124, 139)),
        (g._SKIP_BEFORE + "a" + g._SKIP_AFTER, 1, "aa", (54, 54)),
        (g._CROSSED + "am", 2, "amma", (758, 773, 759, 774)),
        (g._LEAVES[0], 0, "", (11338,)),
        (g._LEAVES[1], 0, "", (11373,)),
    )
    allocations = ((62, 70), (31, 31), (384, 392, 385, 393), (5532,), (5549,))
    # Exclude input indices, whose widths depend on preceding fragments.
    limits = ((136, 795), (58, 363), (778, 3867), (10452, 61934), (10484, 62126))
    for (code, n, children, costs), nodes, (refs, fixed) in zip(
        cases, allocations, limits, strict=True
    ):
        for row, cost in enumerate(costs):
            bits = [int(x) for x in f"{row:0{n}b}"] if n else []
            io = ScriptedIO("".join(map(chr, bits)))
            machine = _Machine(code, io)
            junk = machine._add(_Node("y"))
            machine._args.append(junk)
            initial = len(machine._nodes)
            for _ in range(cost):
                assert len(machine._args) <= 13
                assert not any(machine._force)
                assert machine._head != junk
                assert machine._nodes[machine._head].op not in ("a", "m")
                assert not machine.halted
                machine.step()
            assert len(machine._nodes) - initial == nodes[row]
            added = machine._nodes[initial:]
            addresses = 2 * sum(node.op in ("^", "repeat") for node in added)
            fields = sum(
                8 * len(node.op)
                + 2
                + (max(1, node.payload.bit_length()) if node.op != "input" else 0)
                for node in added
            )
            assert addresses <= refs
            assert fields - addresses <= fixed
            assert machine._bytes == bits
            if children:
                assert machine._nodes[machine._head].op == children[row]
                pair, stream, _unused = machine._args
                assert pair == machine._pair
                assert machine._nodes[stream] == _Node("input", payload=n)
                assert machine._tail is None
                assert not machine._force
            else:
                assert machine.halted
                assert io.getvalue() == str(g._LEAVES.index(code))


def test_source_length_limits_path_crossings() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import (
        yayimhere_like_esolang_ii,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        workspace_terms,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.resource_witnesses import (
        resource_tables,
    )

    _, largest, crossed = resource_tables(5)
    for table, expected in ((largest, 0), (crossed, 2)):
        assert workspace_terms(5, yayimhere_like_esolang_ii(table))["K"] == expected
