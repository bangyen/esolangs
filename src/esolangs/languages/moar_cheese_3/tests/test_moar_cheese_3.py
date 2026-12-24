"""Tests for the moar cheese :3 interpreter."""

import random

import pytest

import esolangs
from esolangs.exceptions import ProgramError
from esolangs.generation.projection import WeightedLookup
from esolangs.languages.moar_cheese_3.generator import _lookup
from esolangs.languages.moar_cheese_3.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.support.generator_support import assert_halves_in_step, assert_two_halves


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_the_xkcd_random_number() -> None:
    assert _out("(4)") == "4"


def test_hello_world() -> None:
    code = "(H) (e) (l) (l) (o) (,) ( ) (w) (o) (r) (l) (d) (!)"
    assert _out(code) == "Hello, world!"


def test_the_infinite_loop_revisits_its_state() -> None:
    assert run_until_halt_or_cycle(_Machine("l(l) l", ScriptedIO())) is False


@pytest.mark.parametrize(
    ("data", "rules"),
    [("110", ["10", "0", ""])],
)
def test_the_cyclic_tag_encoding(data: str, rules: list[str]) -> None:
    # The page's encoding: the data bits, then l(1(rule) () ... l) l.
    encoded = " ".join(f"1({' '.join(f'({b})' for b in r)}) ()" for r in rules)
    code = " ".join(f"({b})" for b in data) + f" l({encoded} l) l"
    machine = _Machine(code, ScriptedIO())
    queue, seen = data, []
    for _ in range(10_000):
        if machine.halted:
            break
        frame = machine.frames[-1] if machine.frames else None
        if frame and machine.bodies[frame[0]][frame[1]][0] == "deq":
            seen.append("".join(machine.queue))
        machine.step()
    expected = []
    for step in range(len(seen)):
        expected.append(queue)
        if queue:
            queue = queue[1:] + (rules[step % len(rules)] if queue[0] == "1" else "")
    assert seen == expected
    assert machine.halted
    assert not queue


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        # A redefinition inside a body takes effect at the next call; the
        # running body finishes its old code.
        ("a((x) a((y))) a a", "xy"),
        # Undefined instructions, and defined ones with empty bodies, do nothing.
        ("q a() a (z)", "z"),
        # A dequeued byte runs as an instruction.
        ("(a) (b) a((c) ()) () (d)", "cd"),
        ("  (a)   (b)  \n", "ab"),
        # A newline separates like a space, inside a body too.
        ("(a)\n(b)\nc(\n(c)\n( )) c", "abc "),
    ],
)
def test_rulings(code: str, expected: str) -> None:
    assert _out(code) == expected


def test_a_tail_call_loop_keeps_one_frame() -> None:
    machine = _Machine("(1) (1) (1) 1((1) ()) ()", ScriptedIO())
    depths = set()
    for _ in range(200):
        machine.step()
        depths.add(len(machine.frames))
    assert max(depths) <= 2


def test_nested_definitions_do_not_use_python_recursion() -> None:
    depth = 1200
    code = "a(" * depth + "(x)" + ")" * depth + " a" * depth
    assert _out(code) == "x"


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("(0)(1)", "no space"),
        ("(()", "bad enqueue"),
        ("(é)", "printable"),
        # A newline is a separator, never an enqueued byte.
        ("(\n)", "bad enqueue"),
    ],
)
def test_errors(code: str, message: str) -> None:
    with pytest.raises(ProgramError, match=message):
        _out(code)


@pytest.mark.medium
def test_a_balanced_program_folds_between_instructions() -> None:
    """Every row still computes once ``balance`` breaks the one line."""
    table = "0110100110010111"
    artifact = esolangs.generate("moar cheese :3", table, balance=True)
    assert "\n" in str(artifact.source)
    rows = [
        artifact.evaluate([r >> 3 & 1, r >> 2 & 1, r >> 1 & 1, r & 1]).answer
        for r in range(16)
    ]
    assert "".join(rows) == table


def test_every_constant_part_answers_every_row() -> None:
    """Halves and quarters of either digit, at sizes where no route ships them."""
    for ignored in [None, 0, 2]:
        size = 32
        parts = [(1, 0, "0")] + [
            (w, q, d) for w in (2, 4) for q in range(w) for d in "01"
        ]
        for w, q, digit in parts:
            rng = random.Random(f"{w}{q}{digit}")
            bits = rng.choices("01", k=size)
            if w > 1:
                bits[q * size // w : (q + 1) * size // w] = digit * (size // w)
            table = "".join(bits)
            kept = [i for i in range(5 + (ignored is not None)) if i != ignored]
            weights = tuple(
                1 << (4 - kept.index(i)) if i in kept else 0
                for i in range(len(kept) + 6)
            )[: kept[-1] + 1]
            rest, part = table, {}
            if w == 2:
                rest = table[(1 - q) * 16 : (2 - q) * 16]
                part = {"lead": (q, digit)}
            elif w == 4:
                s, t = divmod(q, 2)
                at = s * 16 + (1 - t) * 8
                rest = table[(1 - s) * 16 : (2 - s) * 16] + table[at : at + 8]
                part = {"quarter": (s, t, digit)}
            layout = _lookup(WeightedLookup(weights, rest), **part)
            for row in range(1 << len(weights)):
                code = layout.source
                for bit in f"{row:0{len(weights)}b}":
                    code = code.replace("$", "ny"[int(bit)], 1)
                index = sum(
                    weight * (row >> (len(weights) - 1 - i) & 1)
                    for i, weight in enumerate(weights)
                )
                assert _out(code) == table[index], (
                    ignored,
                    w,
                    q,
                    digit,
                    row,
                )


def test_a_constant_quarter_ships_from_eleven_inputs() -> None:
    """The first size where either digit's quarter is the shortest."""
    rng = random.Random(10)
    for q in range(4):
        bits = rng.choices("01", k=2048)
        bits[q * 512 : (q + 1) * 512] = str(q & 1) * 512
        table = "".join(bits)
        artifact = esolangs.generate("moar cheese :3", table)
        assert "(X))" in str(artifact.source)
        for row in [*range(0, 2048, 73), 2047]:
            inputs = [row >> k & 1 for k in reversed(range(11))]
            assert artifact.evaluate(inputs).answer == table[row]


def test_two_halves_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 2,145 chars as one lookup."""
    assert_two_halves("moar cheese :3", 631)


def test_a_few_states_are_named_calls() -> None:
    """Two adjacent ones: 1,601 chars from a queued table."""
    adjacent = "".join(str(int(row & (row >> 1) != 0)) for row in range(4096))
    # The third input is ignored between two that count, so it waits.
    waits = "00001010"
    # The walk of the last six inputs takes the first four's answer.
    fed = "0111111110011000100000000110011101111111100110000111111110011000"
    for table, size, part in (
        (adjacent, 65, "$ o"),
        (waits, 52, "n() y() ()"),
        (fed, 205, " 0(n) 1(y) "),
    ):
        artifact = esolangs.generate("moar cheese :3", table)
        assert part in artifact.source
        assert len(artifact.source) == size
        n = len(table).bit_length() - 1
        for row in range(0, len(table), max(1, len(table) // 64 - 1)):
            inputs = [row >> k & 1 for k in reversed(range(n))]
            assert artifact.evaluate(inputs).answer == table[row]


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("moar cheese :3", 123)
