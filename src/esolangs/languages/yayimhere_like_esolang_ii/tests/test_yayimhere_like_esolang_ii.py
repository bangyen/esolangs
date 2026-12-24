"""Literal I/O and independent Boolean expectations."""

from itertools import product

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    yayimhere_like_esolang_ii,
)
from esolangs.languages.yayimhere_like_esolang_ii.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.support.fixtures import text
from tests.support.generator_support import (
    assert_a_heavy_class,
    assert_halves_in_step,
)


def test_identity_echoes_bytes_and_halts() -> None:
    stdin = "\x00\n\xff"
    io = ScriptedIO(stdin)
    assert run("i", io) == 0
    assert io.getvalue() == stdin


def test_output_list_gets_one_consumer() -> None:
    # E I I I acts as the identity on one argument; E I I waits for a second.
    io = ScriptedIO("A")
    assert run("^^^eiii", io) == 0
    assert io.getvalue() == "A"
    with pytest.raises(HaltError, match="incomplete"):
        run("^^eii", ScriptedIO("A"))


def test_the_wikis_combinator_table() -> None:
    """Each row: the arguments, the stated result, and the expression."""
    from esolangs.languages.yayimhere_like_esolang_ii.interpreter import (
        _ARITY,
        _advance,
    )

    def normal(term):
        head, args = term, []
        while isinstance(head, tuple):
            head, arg = head
            args.insert(0, arg)
        arity = _ARITY.get(head, len(args) + 1)
        if len(args) >= arity:
            term = _advance(head, tuple(args[:arity]), head)
            for arg in args[arity:]:
                term = term, arg
            return normal(term)
        for arg in args:
            head = head, normal(arg)
        return head

    def stated(chars):
        term = None
        for c in chars:
            if c == ")":
                break
            item = stated(chars) if c == "(" else c.upper()
            term = item if term is None else (term, item)
        return term

    rows = text("yayimhere_like_esolang_ii", "wiki_combinators.txt").splitlines()
    for row in rows:
        names, result, code = row.split()
        stack: list = []
        for c in reversed(code):
            stack.append((stack.pop(), stack.pop()) if c == "^" else c)
        (term,) = stack
        for name in names.upper():
            term = term, name
        assert normal(term) == stated(iter(result)), row


@pytest.mark.parametrize("source", ["", "^i", "ii", "k"])
def test_malformed_prefix_term(source: str) -> None:
    with pytest.raises(ValueError, match=r"expression|operand|token"):
        _Machine(source, ScriptedIO(""))


@pytest.mark.medium
def test_all_two_input_truth_tables() -> None:
    for digits in product("01", repeat=4):
        table = "".join(digits)
        source = yayimhere_like_esolang_ii(table)
        for row, expected in enumerate(table):
            io = ScriptedIO(f"{row:02b}")
            assert run(source, io) == 0
            assert io.getvalue() == expected


def test_crossed_subtrees() -> None:
    table = "01101001"
    source = yayimhere_like_esolang_ii(table)
    for value in range(8):
        io = ScriptedIO(f"{value:03b}")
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
        (g._BEFORE + "m" + g._BETWEEN + "a" + g._AFTER, 1, "ma", (706, 719)),
        (g._SKIP_BEFORE + "a" + g._SKIP_AFTER, 1, "aa", (50, 50)),
        (g._CROSSED + "am", 2, "amma", (1986, 1999, 1989, 2002)),
        (g._LEAVES[0], 0, "", (15234,)),
        (g._LEAVES[1], 0, "", (15133,)),
    )
    allocations = ((426, 434), (29, 29), (1144, 1152, 1147, 1155), (7701,), (7665,))
    for (code, n, children, costs), nodes in zip(cases, allocations, strict=True):
        for row, cost in enumerate(costs):
            bits = [int(x) for x in f"{row:0{n}b}"] if n else []
            io = ScriptedIO("".join(map(str, bits)))
            machine = _Machine(code, io)
            junk = machine._add(_Node("y"))
            machine._args.append(junk)
            initial = len(machine._nodes)
            for _ in range(cost):
                assert len(machine._args) <= 14
                assert not any(machine._force)
                assert machine._head != junk
                assert machine._nodes[machine._head].op not in ("a", "m")
                assert not machine.halted
                machine.step()
            assert len(machine._nodes) - initial == nodes[row]
            assert machine._bytes == [48 + bit for bit in bits]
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


@pytest.mark.medium
def test_eight_input_list_replaces_the_oversized_shared_levels() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import (
        yayimhere_like_esolang_ii,
    )
    from scripts.benchmark import WrittenState

    profile = "100111010"
    table = "".join(profile[row.bit_count()] for row in range(256))
    source = yayimhere_like_esolang_ii(table)
    io = ScriptedIO("0" + "1" * 7)
    machine = _Machine(source, io)
    meter = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
        meter.sample(machine.workspace_snapshot())
    assert len(source) == 32 * 8 + 843
    assert io.getvalue() == "1"
    assert io.progress() == 8
    assert steps == 15251 + 948 * 8 + 117 * 7 - 99


def test_list_fragments_compose_with_opaque_arguments() -> None:
    from collections import Counter

    from esolangs.languages.yayimhere_like_esolang_ii import generator as g

    def run(machine, steps, stop, apps, others):
        start = len(machine._nodes)
        for _ in range(steps):
            assert len(machine._args) <= 13
            assert not any(machine._force)
            assert machine._nodes[machine._head].op not in ("m", "y")
            machine.step()
        assert machine._nodes[machine._head].op == stop
        counts = Counter(node.op for node in machine._nodes[start:])
        assert counts.pop("^", 0) == apps
        assert sum(counts.values()) == others

    for reader, steps, apps in ((g._ITERATE, 55, 29), (g._T, 15, 6)):
        code = "".join(g._tokens(g._app(reader, "y", "m")))
        machine = _Machine(code, ScriptedIO(""))
        run(machine, steps, "m", apps, 0)
        machine._head = machine._args.pop()
        run(machine, 3 if reader == g._ITERATE else 0, "y", 0, 0)
        if reader == g._ITERATE:
            assert machine._nodes[machine._args[-1]].op == "m"

    for bit in (0, 1):
        data = g._app("r", "a", g._app("r", "y"))
        code = "".join(g._tokens(g._app(g._LIST_STEP, "m", data, "i")))
        machine = _Machine(code, ScriptedIO(str(bit)))
        cursor = machine._nodes[machine._nodes[machine._head].first].second
        tail = machine._nodes[machine._nodes[cursor].second].second
        run(machine, 894 + 117 * bit, "m", 468 + 59 * bit, 51 + bit)
        pair, stream, _junk, selected = machine._args
        assert selected == (tail if bit else cursor)
        assert pair == machine._pair
        assert machine._nodes[stream].op == "input"
        assert machine._nodes[stream].payload == 1

    for bit, literal in enumerate(("i", "r")):
        data = g._app("r", literal, g._app("r", "y"))
        code = "".join(g._tokens(g._app(g._LIST_DONE, data, "y")))
        io = ScriptedIO("")
        machine = _Machine(code, io)
        run(machine, 15293 - 99 * bit, "count", 7423 - 35 * bit, 306 + bit)
        assert io.getvalue() == str(bit)
        assert machine.halted


@pytest.mark.parametrize(
    ("bit", "extra_steps", "extra_apps"), [(0, 76, 36), (1, 90, 45)]
)
def test_shared_emitter_costs(bit, extra_steps, extra_apps) -> None:
    from collections import Counter

    from esolangs.languages.yayimhere_like_esolang_ii import generator as g

    def measure(source):
        io = ScriptedIO("")
        machine = _Machine(source, io)
        steps = 0
        while not machine.halted:
            assert len(machine._args) <= 20
            assert not any(machine._force)
            machine.step()
            steps += 1
        assert io.getvalue() == str(bit)
        assert io.position() == 0
        return steps, Counter(
            node.op for node in machine._nodes[machine._source_nodes :]
        )

    plain = "^" + g._LEAVES[bit] + "i"
    shared = g._SHARED_PREFIX + "^" + g._SHARED_LEAVES[bit] + "i" + g._SHARED_OUTPUT
    before, plain_nodes = measure(plain)
    after, shared_nodes = measure(shared)
    assert after - before == extra_steps
    assert shared_nodes == plain_nodes + Counter({"^": extra_apps})


@pytest.mark.medium
# Four-row codes take 59 s on Python 3.12, past the medium band's hard stop on CI.
@pytest.mark.parametrize("held", [1, pytest.param(2, marks=pytest.mark.slow)])
def test_every_code_answers_its_rows(held: int) -> None:
    """One tree of every code answers each row."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _CODES, _pairs
    from tests.support.generator_support import measure_run

    codes = _CODES[held][1]
    table = "".join(f"{code:0{1 << held}b}" for code in range(len(codes)))
    n = len(table).bit_length() - 1
    source = _pairs(table, n, tuple(range(n)), held)
    for row, answer in enumerate(table):
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(source, io)
        measure_run(machine)
        assert io.getvalue() == answer
        assert io.progress() == n


@pytest.mark.medium
@pytest.mark.parametrize("held", [1, 2])
def test_the_decoder_skips_ignored_inputs_among_its_own(held: int) -> None:
    """Ignored inputs before, between and after the decoded ones."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _pairs

    kept, n = (1, 3, 5), 7
    small = "01101100"
    table = "".join(
        small[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)] for row in range(1 << n)
    )
    source = _pairs(table, n, kept, held)
    for row in range(0, 1 << n, 3):
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(source, io)
        while not machine.halted:
            machine.step()
        assert (io.getvalue(), io.progress()) == (table[row], n)


def test_a_weight_can_be_a_large_part_of_the_table() -> None:
    """The step once abstracted every level again."""
    assert_a_heavy_class("Yayimhere-like esolang II")
    _check_states()
    _check_walks()


def _check_states() -> None:
    """State j applied to its arguments and a digit is a_j, the digit, the junk."""
    from esolangs.languages.yayimhere_like_esolang_ii.interpreter import (
        _ARITY,
        _advance,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.walk import _state

    def leaves(term) -> list[str]:
        if isinstance(term, str):
            return [term] if term.isdigit() else []
        return leaves(term[0]) + leaves(term[1])

    for width in range(2, 20):
        for j in range(width):
            stack: list = []
            for c in reversed(_state(width, j)):
                stack.append((stack.pop(), stack.pop()) if c == "^" else c)
            (head,) = stack
            args = [*map(str, range(width)), "digit"]
            while isinstance(head, tuple) or not head.isdigit():
                if isinstance(head, tuple):
                    head, arg = head
                    args.insert(0, arg)
                    continue
                arity = _ARITY[head]
                assert len(args) >= arity
                head, args = _advance(head, tuple(args[:arity]), head), args[arity:]
            assert head == str(j)
            assert args[0] == "digit"
            assert len(args) == 2
            unused = sorted(leaves(args[1]), key=int)
            assert unused == [str(i) for i in range(width) if i != j]


def _check_walks() -> None:
    """One step is repeated, around ignored inputs and past them."""
    from esolangs.languages.yayimhere_like_esolang_ii.walk import walked

    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (1019, 1069)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (1559, 1609)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(yayimhere_like_esolang_ii(table)) == size
        small = "".join(str(int(rule(row))) for row in range(16))
        for kept in ([0, 1, 2, 3], [1, 2, 4, 5]):
            n = 4 if kept[-1] == 3 else 7
            code = walked(small, kept, n)
            assert code is not None
            for row in range(0, 1 << n, 1 if n == 4 else 9):
                bits = f"{row:0{n}b}"
                io = ScriptedIO(bits)
                assert run(code, io) == 0
                assert io.getvalue() == small[int("".join(bits[i] for i in kept), 2)]
                assert io.progress() == n


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Yayimhere-like esolang II", 1583)
