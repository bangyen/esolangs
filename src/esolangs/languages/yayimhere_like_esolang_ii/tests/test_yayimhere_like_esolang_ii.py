"""Literal I/O and independent Boolean expectations."""

from itertools import product
from pathlib import Path

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    yayimhere_like_esolang_ii,
)
from esolangs.languages.yayimhere_like_esolang_ii.interpreter import _Machine, run
from esolangs.languages.yayimhere_like_esolang_ii.tests import (
    yayimhere_like_esolang_ii_model as model,
)
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import (
    broken_copy,
    generated,
    match_model,
    outcome,
)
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
            io = ScriptedIO(f"{row:02b}")
            assert run(source, io) == 0
            assert io.getvalue() == expected


def test_three_input_parity() -> None:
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


def test_fragment_costs_compose_with_opaque_arguments() -> None:
    from collections import Counter

    from esolangs.languages.yayimhere_like_esolang_ii import generator as g

    def run(machine, steps, stop, apps, others):
        start = len(machine._nodes)
        for _ in range(steps):
            assert len(machine._args) <= 14
            assert not any(machine._force)
            assert machine._nodes[machine._head].op not in ("m", "y")
            machine.step()
        assert machine._nodes[machine._head].op == stop
        counts = Counter(node.op for node in machine._nodes[start:])
        assert counts.pop("^", 0) == apps
        assert sum(counts.values()) == others

    # m marks the next reader, a and h the halves and y the junk.
    for bit, (steps, apps, others) in enumerate(((1136, 591, 51), (1149, 598, 52))):
        code = f"^^^{g._PICK}m^^ra^rhy"
        machine = _Machine(code, ScriptedIO(str(bit)))
        run(machine, steps, "m", apps, others)
        pair, stream, _junk, kept = machine._args
        assert machine._nodes[kept].op == "ah"[bit]
        assert pair == machine._pair
        assert machine._nodes[stream].op == "input"
        assert machine._nodes[stream].payload == 1

    machine = _Machine(f"^^^{g._PICK_SKIP}may", ScriptedIO("0"))
    run(machine, *(168, "m", 85, 2))
    assert machine._nodes[machine._args[-1]].op == "a"

    for bit, (steps, apps, others) in enumerate(
        ((15259, 7406, 306), (15160, 7371, 307))
    ):
        io = ScriptedIO("")
        machine = _Machine(f"^^{g._PICK_DONE}{'ir'[bit]}y", io)
        run(machine, steps, "count", apps, others)
        assert io.getvalue() == str(bit)
        assert machine.halted


@pytest.mark.medium
def test_every_code_answers_its_rows() -> None:
    """One tree of every code answers each row."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _CODES, _pairs
    from tests.support.generator_support import measure_run

    held = 1
    codes = _CODES[held]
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
def test_the_decoder_skips_ignored_inputs_round_its_own() -> None:
    """Ignored inputs before and after the decoded one."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _pairs

    kept, n = (1, 3, 5), 7
    small = "01101100"
    table = "".join(
        small[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)] for row in range(1 << n)
    )
    source = _pairs(table, n, kept, 1)
    for row in range(0, 1 << n, 3):
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(source, io)
        while not machine.halted:
            machine.step()
        assert (io.getvalue(), io.progress()) == (table[row], n)


def test_every_state_keeps_its_argument() -> None:
    """State j applied to its arguments and a digit is a_j, the digit, the junk."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _state
    from esolangs.languages.yayimhere_like_esolang_ii.interpreter import (
        _ARITY,
        _advance,
    )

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


def test_a_walk_repeats_one_step() -> None:
    """One step is repeated, around ignored inputs and past them."""
    from esolangs.languages.yayimhere_like_esolang_ii.generator import _walked

    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (1019, 1069)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (1587, 1637)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(yayimhere_like_esolang_ii(table)) == size
        small = "".join(str(int(rule(row))) for row in range(16))
        for kept in ([0, 1, 2, 3], [1, 2, 4, 5]):
            n = 4 if kept[-1] == 3 else 7
            code = _walked(small, kept, n)
            assert code is not None
            for row in range(0, 1 << n, 1 if n == 4 else 9):
                bits = f"{row:0{n}b}"
                io = ScriptedIO(bits)
                assert run(code, io) == 0
                assert io.getvalue() == small[int("".join(bits[i] for i in kept), 2)]
                assert io.progress() == n


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    name = "Yayimhere-like esolang II"
    table = (Path(__file__).parent / "wiki_combinators.txt").read_text().splitlines()
    examples = ["^mm", "i", *(row.split()[-1] for row in table if row.strip())]
    corpus = [*model.programs(204161, 1200, examples), *generated(name, 1, 60)]
    # Open, and not one of our Decisions: when an output numeral gives a
    # successor's result an argument, the model fails at once and ours first
    # counts the successor's argument, so ours runs on where that diverges.
    corpus = [
        (source, stdin)
        for source, stdin in corpus
        if not (
            model.successor_applied(source, stdin, 3000)
            and outcome(name, source, stdin, 3000)[0] == "cap"
        )
    ]
    # Control: a copy whose R gives z y x for y z x.
    broken = broken_copy(
        model, "res = [APP, [APP, y, z], x]", "res = [APP, [APP, z, y], x]"
    )
    kinds = match_model(name, model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100
