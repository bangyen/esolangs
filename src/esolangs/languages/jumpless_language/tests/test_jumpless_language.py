"""Tests for the Jumpless Language interpreter, against the page's rules."""

import random

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.jumpless_language.interpreter import _Machine, run
from esolangs.languages.jumpless_language.tests import jumpless_language_model as model
from esolangs.runtime.io import ScriptedIO


def _out(program: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(program, io)
    return io.getvalue()


def test_set_overwrites_on_absolute_and_adds_on_relative() -> None:
    # "If x is absolute, then set ... Otherwise, add"; a sum keeps the
    # relativeness of its first term, here the absolute cell.
    assert _out("Set *5 *72\nOutput *5\nSet *5 33\nOutput *5\nHalt") == "Hi"
    # "In either case, it does not change the relativeness" (revision 208246).
    with pytest.raises(HaltError):
        _out("Toggle *1\nSet *1 *65\nOutput *1\nHalt")
    assert _out("Toggle *1\nSet *1 *65\nToggle *1\nOutput *1\nHalt") == "A"


def test_input_echoes_and_output_needs_an_absolute_value() -> None:
    assert _out("Input 0\nOutput 0\nHalt", "A") == "A"
    with pytest.raises(HaltError):
        _out("Toggle *1\nOutput *1\nHalt")


def test_bars_read_through_cells_and_relative_cells_follow_the_pointer() -> None:
    # ||*5 is "the value in the cell with address (value in cell 5)".
    assert _out("Set *1 *2\nSet *2 *66\nOutput |*1\nHalt") == "B"
    assert _out("Set *7 *67\nMove *4\nOutput 3\nHalt") == "C"


def test_copy_rewrites_instructions_at_once() -> None:
    # Instruction 1 copies instruction 4 onto 3; instruction 2 halts first.
    assert _out("Copy +2 +3 1\nHalt\nNone\nSet *0 *67\nOutput *0\nHalt") == ""
    # Copying a later line over the Halt lets the run continue.
    assert _out("Copy +1 +2 1\nHalt\nSet *0 *68\nOutput *0\nHalt") == "D"
    with pytest.raises(HaltError):
        _out("Copy +1 +2 *1\nHalt")


def test_argument_sets_adds_or_writes_a_notation() -> None:
    assert _out("Argument +1 *2 *70\nSet *0 *0\nOutput *0\nHalt") == "F"
    assert _out("Argument +1 *2 5\nSet *0 *60\nOutput *0\nHalt") == "A"
    program = "Argument +1 *2 r|*9\nSet *0 *0\nSet *9 *68\nOutput *0\nHalt"
    assert _out(program) == "\x00"
    with pytest.raises(HaltError):
        _out("Argument +1 *2 5\nSet *0 |*9\nHalt")
    with pytest.raises(HaltError):
        _out("Argument +1 2 5\nSet *0 *1\nHalt")


def test_only_an_executed_instruction_is_checked() -> None:
    assert _out("Halt\nSet 1\nOutput r5") == ""
    with pytest.raises(HaltError):
        _out("Set 1")
    with pytest.raises(ValueError, match="not a Jumpless Language instruction"):
        _out("Bogus")


def test_running_past_the_last_instruction_repeats_its_state() -> None:
    machine = _Machine("Set *0 *1", ScriptedIO(""))
    machine.step()
    before = machine.snapshot()
    machine.step()
    assert machine.snapshot() == before


#: The page's Turing machine step (revision 208246), after its set-up.
_PAGE_STEP = """\
Set *2 *0
Set *2 ||*0
Move |*1
Move |*2
Set |*0 |0
Set *0 |+1
Set *1 |+2
Argument +1 *3 |+3
Copy +1 -8 +10
Halt"""
#: (state, symbol) -> (written symbol, head move, next state, or None to halt).
type _Rules = dict[tuple[int, int], tuple[int, int, int | None]]


def _page_machine(rules: _Rules, symbols: int, tape: list[int]) -> str:
    """Lay the machine out as the page says, state s's row at -4 * symbols * (s + 1)."""

    def row(state: int) -> int:
        return -4 * symbols * (state + 1)

    lines = ["Set *0 *10", f"Set *1 *{row(0)}", "Toggle *2"]
    lines += [f"Set *{10 + k} *{4 * symbol}" for k, symbol in enumerate(tape)]
    for (state, symbol), (write, move, then) in rules.items():
        at = row(state) + 4 * symbol
        for cell, value in (
            (at, 4 * (write - symbol)),
            (at + 1, move),
            (at + 3, -10 if then is None else 0),
        ):
            lines += [f"Toggle *{cell}", f"Set *{cell} {value:+d}"]
        lines.append(f"Set *{at + 2} *{row(then or 0)}")
    return "\n".join([*lines, _PAGE_STEP])


def _simulate(rules: _Rules, tape: list[int], cap: int) -> dict[int, int] | None:
    """Return the tape's nonzero cells at the halt; None if it runs on or off."""
    cells, head, state = dict(enumerate(tape)), 0, 0
    for _ in range(cap):
        write, move, then = rules[state, cells.get(head, 0)]
        cells[head] = write
        head += move
        if then is None:
            return {k: v for k, v in cells.items() if v}
        if head < 0:
            return None
        state = then
    return None


def test_the_pages_turing_machine_runs() -> None:
    rng = random.Random(0)
    # Binary increment, low bit first, then random two-state machines.
    increment: _Rules = {(0, 0): (0, 1, None), (0, 1): (2, 1, None), (0, 2): (1, 1, 0)}
    cases = [(increment, [2, 2, 1])]
    for _ in range(300):
        rules: _Rules = {
            (s, k): (rng.randrange(3), rng.choice((-1, 1, 1)), rng.choice((0, 1, None)))
            for s in range(2)
            for k in range(3)
        }
        cases.append((rules, [rng.randrange(3) for _ in range(4)]))
    halted = 0
    for rules, tape in cases:
        expected = _simulate(rules, tape, 60)
        if expected is None:
            continue
        halted += 1
        machine = _Machine(_page_machine(rules, 3, tape), ScriptedIO(""))
        for _ in range(5000):
            if machine.halted:
                break
            machine.step()
        assert machine.halted
        found = {
            k - 10: v // 4 for k, (v, _) in machine.memory.items() if k >= 10 and v
        }
        assert found == expected, (rules, tape)
    assert halted > 100


def _value(rng: random.Random) -> str:
    bars = rng.choices(["", "|", "||"], [6, 3, 1])[0]
    number = rng.randint(-3, 6)
    sign = rng.choice(["", "+"]) if number >= 0 else ""
    raw = "r" if rng.random() < 0.05 else ""
    return f"{raw}{bars}{rng.choice(['', '*'])}{sign}{number}"


_WEIGHTED = (
    ("Set", 2, 6),
    ("Output", 1, 2),
    ("Input", 1, 1.5),
    ("Toggle", 1, 2),
    ("Move", 1, 1.5),
    ("Copy", 3, 1.5),
    ("Argument", 3, 1.5),
    ("None", 0, 0.7),
    ("Halt", 0, 1),
)


def _program(rng: random.Random) -> str:
    lines = []
    for _ in range(rng.randint(0, 9)):
        name, count, _ = rng.choices(_WEIGHTED, [w for *_, w in _WEIGHTED])[0]
        args = [_value(rng) for _ in range(count)]
        if name == "Set" and rng.random() < 0.5:
            args[1] = f"*{rng.randint(32, 90)}"
        if name == "Copy" and rng.random() < 0.7:
            args[2] = str(rng.randint(0, 3))
        if name == "Argument" and rng.random() < 0.7:
            args[1] = f"*{rng.randint(1, 3)}"
        if rng.random() < 0.03:
            args = args[:-1] or ["1"]
        lines.append(" ".join([name, *args]) if rng.random() > 0.08 else "")
    return "\n".join(lines)


def _ours(source: str, stdin: str, cap: int) -> tuple[str, str]:
    io = ScriptedIO(stdin)
    try:
        machine = _Machine(source, io)
        for _ in range(cap):
            if machine.halted:
                break
            machine.step()
    except EOFError:
        return "eof", io.getvalue()
    except (HaltError, ValueError):
        return "err", io.getvalue()
    return ("ok" if machine.halted else "cap"), io.getvalue()


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-22) agrees on 600 random and generated programs.

    A cap past the last instruction is a hang to both; the model stops there.
    """
    rng = random.Random(7)
    for _ in range(600):
        if rng.random() < 0.8:
            source = _program(rng)
        else:
            n = rng.randint(1, 3)
            table = "".join(rng.choice("01") for _ in range(1 << n))
            source = esolangs.generate("Jumpless Language", table).source
        stdin = "".join(rng.choice("01A\n") for _ in range(rng.randint(0, 4)))
        assert _ours(source, stdin, 300) == model.run(source, stdin, 300), source


def test_passes_at_once_end_in_the_single_steps_states() -> None:
    rng = random.Random(20261225)
    lengths = []
    for _ in range(200):
        # A pass moves down a hop.  ``||0`` is the block by cell 0 from an empty
        # cell, and line 400, by cell 90, from the one ``far`` hops down.
        hop, far = rng.randrange(1, 4), rng.randrange(1, 30)
        body = [f"Move -{hop}"]
        for _ in range(rng.randrange(4)):
            to = rng.choice(("*91", "*92", str(hop * far + rng.randrange(4))))
            body.append(f"Set {to} {rng.choice(('1', '-2', '*3', '|*91', '||0'))}")
        tail = [rng.choice(("None", "Halt", "Set 1")) for _ in range(rng.randrange(3))]
        length = len(body) + 1 + len(tail)
        code = "\n".join(
            [
                "Set *0 *6",
                "Set *90 *400",
                f"Set *{-hop * far} *90",
                rng.choice(("None", "Toggle *91")),
                f"Copy *400 *{6 + length} 1",  # Below every pass.
                *body,
                f"Copy 1 ||0 {length}",
                *tail,
                rng.choice(("Halt", "Set *0 bad")),
            ]
        )
        single, whole = _Machine(code, ScriptedIO()), _Machine(code, ScriptedIO())
        while whole.program.get(whole.current, ("None",))[0] != "Halt":
            before = whole.current
            if whole.run_passes():
                lengths.append((whole.current - before) // (len(body) + 1))
                for _ in range(whole.current - before):
                    single.step()
            else:
                try:
                    whole.step()
                except HaltError:
                    with pytest.raises(HaltError):
                        single.step()
                    break
                single.step()
            assert single.snapshot() == whole.snapshot(), code
    assert max(lengths) > 20
    assert len(lengths) > 150
