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
        (g._LEAVES[0], 0, "", (15242,)),
        (g._LEAVES[1], 0, "", (15141,)),
    )
    allocations = ((62, 70), (31, 31), (384, 392, 385, 393), (7705,), (7669,))
    # Exclude input indices, whose widths depend on preceding fragments.
    limits = ((136, 795), (58, 363), (778, 3867), (14798, 81491), (14724, 81206))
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
            if not children:
                # At eight inputs a maximum-crossing path enters the leaf
                # with at most 60924 nodes. Only these copies need bit 17.
                wide = sum(
                    60924 + address - initial >= 65536
                    for node in added
                    if node.op in ("^", "repeat")
                    for address in (node.first, node.second)
                )
                assert wide == (2365 if code == g._LEAVES[0] else 2328)
            if n == 2:
                assert (
                    sum(
                        address < machine._source_nodes
                        for node in added
                        if node.op in ("^", "repeat")
                        for address in (node.first, node.second)
                    )
                    >= 409
                )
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
                assert (
                    sum(
                        address < machine._source_nodes
                        for node in added
                        if node.op in ("^", "repeat")
                        for address in (node.first, node.second)
                    )
                    >= 7035
                )


def test_source_length_limits_path_crossings() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _tree
    from esolangs.languages.yayimhere_like_esolang_ii.tests.resource_witnesses import (
        resource_tables,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.workspace_oracle import (
        _source_limits,
    )

    _, largest, crossed = resource_tables(5)[:3]
    for table, expected in ((largest, 0), (crossed, 2)):
        length = len(_tree(table))
        assert (
            max(c for c, size in enumerate(_source_limits(5)) if length <= size + 2)
            == expected
        )


@pytest.mark.medium
def test_twelve_input_workspace_witness() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _tree
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        workspace_terms,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.resource_witnesses import (
        resource_tables,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.workspace_oracle import (
        _workspace_bound,
    )
    from scripts.benchmark import WrittenState

    _, largest, longest = resource_tables(11)[:3]
    # Flipped so the path ends at the heavier 0 leaf.
    table = (longest + largest).translate(str.maketrans("01", "10"))
    code = _tree(table)
    io = ScriptedIO(chr(0) + chr(1) * 11)
    machine = _Machine(code, io)
    meter = WrittenState(machine.workspace_snapshot())
    while not machine.halted:
        machine.step()
        meter.sample(machine.workspace_snapshot())
    assert io.getvalue() == table[2047]
    # 434 bits under the bound after pricing the four wrapper references.
    assert meter.bits == 481651
    assert _workspace_bound(12, len(code)) == 482085
    assert workspace_terms(12, code)["P"] == 487229
    # The proof is monotone in the supplied length up to the generator maximum.
    assert _workspace_bound(12, 2708 * 512 - 67) >= 482085


@pytest.mark.parametrize(("crossed", "children"), [(False, "am"), (True, "amma")])
def test_root_copies_wrapper_address(*, crossed: bool, children: str) -> None:
    from esolangs.languages.yayimhere_like_esolang_ii import generator as g

    root = (
        g._CROSSED + "am" if crossed else g._BEFORE + "a" + g._BETWEEN + "m" + g._AFTER
    )
    for row, child in enumerate(children):
        bits = chr(row // 2) + chr(row % 2) if crossed else chr(row)
        machine = _Machine("^" + root + "i", ScriptedIO(bits))
        while machine._nodes[machine._head].op not in ("a", "m"):
            machine.step()
        assert machine._nodes[machine._head].op == child
        assert (
            sum(
                address == 0
                for node in machine._nodes[machine._source_nodes :]
                if node.op in ("^", "repeat")
                for address in (node.first, node.second)
            )
            == 4
        )


def test_even_workspace_witness_with_opaque_siblings() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii import generator as g
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        _even_maximum,
    )

    n = 100
    pairs = n // 2 - 1
    plain = g._BEFORE + g._LEAVES[1] + g._BETWEEN + g._LEAVES[0] + g._AFTER
    path = g._CROSSED * pairs + plain + "a" * pairs
    code = "^" + g._BEFORE + path + g._BETWEEN + "a" + g._AFTER + "i"
    io = ScriptedIO(chr(0) + chr(1) * (n - 1))
    machine = _Machine(code, io)

    # The full right sibling sets the width of every nonzero address on
    # the selected path. Opaque markers leave the reductions unchanged.
    def width(address: int) -> int:
        return n + 8 if address else 1

    head = arguments = tail = 0
    while not machine.halted:
        assert not any(machine._force)
        head = max(head, width(machine._head))
        arguments = max(arguments, sum(map(width, machine._args)))
        if machine._tail is not None:
            tail = max(tail, width(machine._tail))
        machine.step()
    graph = sum(
        8 * len(op)
        + max(1, payload.bit_length())
        + (width(left) + width(right) if op in ("^", "repeat") else 2)
        for op, left, right, payload in machine._nodes[machine._source_nodes :]
    )
    assert io.getvalue() == "0"
    assert graph + head + arguments + tail + len(machine._bytes) == _even_maximum(n)


@pytest.mark.medium
@pytest.mark.parametrize(("prefix", "expected"), [("00", 359438), ("001", 379291)])
def test_two_zero_workspace_witness(prefix: str, expected: int) -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _tree
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        _two_zero_maximum,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.resource_witnesses import (
        resource_tables,
    )
    from scripts.benchmark import WrittenState

    table = "10"
    for route in "XX" + prefix[::-1]:
        height = len(table).bit_length() - 1
        sibling = "01" if height == 1 else resource_tables(height)[1]
        if route == "X":
            table = table + sibling + sibling + table
        elif route == "0":
            table += sibling
        else:
            table = sibling + table
    bits = prefix + "11111"
    io = ScriptedIO("".join(chr(int(bit)) for bit in bits))
    machine = _Machine(_tree(table), io)
    meter = WrittenState(machine.workspace_snapshot())
    while not machine.halted:
        machine.step()
        meter.sample(machine.workspace_snapshot())
    assert io.getvalue() == table[int(bits, 2)] == "0"
    assert meter.bits == _two_zero_maximum(len(bits), 2) == expected


@pytest.mark.medium
@pytest.mark.parametrize(("n", "bits"), [(4, "0111"), (5, "00111"), (6, "011111")])
def test_small_workspace_maxima(n: int, bits: str) -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _tree
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        workspace_terms,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.tests.resource_witnesses import (
        resource_tables,
    )
    from scripts.benchmark import WrittenState

    table = resource_tables(n)[-1]
    source = _tree(table)
    io = ScriptedIO("".join(chr(int(bit)) for bit in bits))
    machine = _Machine(source, io)
    meter = WrittenState(machine.workspace_snapshot())
    while not machine.halted:
        machine.step()
        meter.sample(machine.workspace_snapshot())
    assert io.getvalue() == table[int(bits, 2)] == "0"
    assert meter.bits == workspace_terms(n, source)["P"]


@pytest.mark.medium
def test_eight_input_list_replaces_the_oversized_shared_levels() -> None:
    from esolangs.languages.yayimhere_like_esolang_ii.generator import (
        yayimhere_like_esolang_ii,
    )
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import (
        workspace_terms,
    )
    from scripts.benchmark import WrittenState

    profile = "100111010"
    table = "".join(profile[row.bit_count()] for row in range(256))
    source = yayimhere_like_esolang_ii(table)
    io = ScriptedIO(chr(0) + chr(1) * 7)
    machine = _Machine(source, io)
    meter = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
        meter.sample(machine.workspace_snapshot())
    assert len(source) == 32 * 8 + 881
    assert io.getvalue() == "1"
    assert io.progress() == 8
    assert steps == 15275 + 326 * 8 + 141 * 7 - 99
    assert meter.bits < workspace_terms(8, source)["P"]


def test_list_fragments_compose_with_opaque_arguments() -> None:
    from collections import Counter

    from esolangs.languages.yayimhere_like_esolang_ii import generator as g

    def run(machine, steps, stop, apps, others):
        start = len(machine._nodes)
        for _ in range(steps):
            assert len(machine._args) <= 12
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
        machine = _Machine(code, ScriptedIO(chr(bit)))
        cursor = machine._nodes[machine._nodes[machine._head].first].second
        tail = machine._nodes[machine._nodes[cursor].second].second
        run(machine, 272 + 141 * bit, "m", 132 + 70 * bit, 3 + bit)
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
        run(machine, 15317 - 99 * bit, "count", 7435 - 35 * bit, 306 + bit)
        assert io.getvalue() == str(bit)
        assert machine.halted


@pytest.mark.parametrize(
    ("bit", "extra_steps", "extra_apps"), [(0, 104, 50), (1, 118, 59)]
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
def test_every_code_answers_its_rows_at_its_proved_cost(held: int) -> None:
    """One tree of every code: each row's answer, and the worst of each resource."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _CODES, _pairs
    from esolangs.languages.yayimhere_like_esolang_ii.proof_formulas import _pair_bound
    from tests.support.generator_support import measure_run

    codes = _CODES[held][1]
    table = "".join(f"{code:0{1 << held}b}" for code in range(len(codes)))
    n = len(table).bit_length() - 1
    picked = n - held
    source = _pairs(table, n, tuple(range(n)), held)
    worst = 0
    for row, answer in enumerate(table):
        io = ScriptedIO("".join(chr(int(bit)) for bit in f"{row:0{n}b}"))
        machine = _Machine(source, io)
        steps, written = measure_run(machine)
        assert io.getvalue() == answer
        assert io.progress() == n
        assert written.bits <= _pair_bound(n, len(source), held)
        # A picked 0 takes one step fewer than a 1.
        zeros = picked - (row >> held).bit_count()
        worst = max(worst, steps + zeros)
    fixed = 553 * picked + 24 * picked.bit_length() + 80 * picked.bit_count()
    assert worst == (0, 15633, 17180)[held] + fixed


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
        io = ScriptedIO("".join(chr(int(bit)) for bit in f"{row:0{n}b}"))
        machine = _Machine(source, io)
        while not machine.halted:
            machine.step()
        assert (io.getvalue(), io.progress()) == (table[row], n)
