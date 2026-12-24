"""Piet interpreter conformance tests."""

from pathlib import Path

import pytest

import esolangs
from esolangs import run as execute_program
from esolangs.languages.piet.interpreter import _command, _Machine, run
from esolangs.raster import Raster
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.cursorless_io import PositionlessIO

LIGHT_RED = (255, 192, 192)
RED = (255, 0, 0)
DARK_RED = (192, 0, 0)
DARK_YELLOW = (192, 192, 0)
LIGHT_YELLOW = (255, 255, 192)
LIGHT_CYAN = (192, 255, 255)
DARK_BLUE = (0, 0, 192)
DARK_MAGENTA = (192, 0, 192)
YELLOW = (255, 255, 0)
LIGHT_MAGENTA = (255, 192, 255)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def raster(*rows: tuple[tuple[int, int, int], ...]) -> Raster:
    return Raster(rows)


def execute(program: Raster, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(program, io)
    return io.getvalue()


def test_a_surrogate_is_popped_and_not_printed() -> None:
    """The spec drops a char outside Unicode; U+D800 was written as bytes."""
    io = ScriptedIO("")
    for value in (-1, 0xD800, 0x110000, 1 << 100):
        assert _Machine.perform_io((7,), ("write_char", value), io) == (7,)
    assert io.getvalue() == ""


def test_push_and_output_number(monkeypatch) -> None:
    # Three light-red codels push 3; red -> dark magenta outputs it.
    program = raster(
        (LIGHT_RED, BLACK, BLACK, DARK_MAGENTA),
        (LIGHT_RED, LIGHT_RED, RED, DARK_MAGENTA),
        (BLACK, BLACK, BLACK, DARK_MAGENTA),
    )
    assert execute(program) == "3"
    _check_output_retries(monkeypatch)


def _check_output_retries(monkeypatch) -> None:
    api = esolangs.Language("Piet")
    limits = esolangs.ExecutionLimits(max_steps=3)
    write = ScriptedIO._write
    for colour, expected in ((DARK_MAGENTA, "3"), (LIGHT_MAGENTA, "\x03")):
        program = raster(
            (LIGHT_RED, BLACK, BLACK, colour),
            (LIGHT_RED, LIGHT_RED, RED, colour),
            (BLACK, BLACK, BLACK, colour),
        )
        assert api.run(program, limits=limits).unwrap().output == expected
        for accepted in (False, True):
            attempts = []
            fault = esolangs.ProgramError("sink refused")

            def refuse_once(
                port, value, *, attempts=attempts, accepted=accepted, fault=fault
            ):
                attempts.append(value)
                if len(attempts) == 1:
                    if accepted:
                        write(port, value)
                    raise fault
                write(port, value)

            with monkeypatch.context() as patch:
                patch.setattr(ScriptedIO, "_write", refuse_once)
                debugger = api.make_debugger(program)
                debugger.step()
                initial = debugger.snapshot()
                with pytest.raises(esolangs.ProgramError, match="sink refused") as err:
                    debugger.step()
                assert err.value is fault
                assert fault.observation == esolangs.ExecutionResult(
                    expected if accepted else "", 0, 0, 0, steps=1
                )
                assert (debugger.snapshot() == initial) is not accepted
                assert debugger.run(limits=limits) == "halted"
                assert debugger.output == expected
                assert debugger.observation.steps == 3
                assert len(attempts) == (1 if accepted else 2)


def test_white_slide_executes_no_transition() -> None:
    program = raster(
        (LIGHT_RED, BLACK, BLACK, YELLOW),
        (LIGHT_RED, LIGHT_RED, WHITE, YELLOW),
        (BLACK, BLACK, BLACK, YELLOW),
    )
    assert execute(program) == ""


def test_white_slide_crosses_more_than_one_codel() -> None:
    from esolangs.languages.piet.interpreter import _colour
    from esolangs.runtime.codels import slide

    program = raster((WHITE, WHITE, LIGHT_RED))
    assert slide(program.rows, (0, 0), 0, -1, _colour) == ((2, 0), 0, -1)


def test_nonstandard_colour_is_white() -> None:
    program = raster(
        (LIGHT_RED, BLACK, BLACK, YELLOW),
        (LIGHT_RED, LIGHT_RED, (1, 2, 3), YELLOW),
        (BLACK, BLACK, BLACK, YELLOW),
    )
    assert execute(program) == ""


def test_white_turns_at_a_restriction() -> None:
    from esolangs.languages.piet.interpreter import _colour
    from esolangs.runtime.codels import slide

    program = raster(
        (LIGHT_RED, WHITE, BLACK),
        (LIGHT_YELLOW, LIGHT_YELLOW, LIGHT_YELLOW),
    )
    assert slide(program.rows, (1, 0), 0, -1, _colour) == ((1, 1), 1, 1)


def test_enclosed_white_terminates() -> None:
    from esolangs.languages.piet.interpreter import _colour
    from esolangs.runtime.codels import slide

    program = raster(
        (BLACK, BLACK, BLACK),
        (BLACK, WHITE, BLACK),
        (BLACK, BLACK, BLACK),
    )
    assert slide(program.rows, (1, 1), 0, -1, _colour) is None


def test_black_start_terminates() -> None:
    assert execute(raster((BLACK,))) == ""
    # Beside a block that would push and print, the start still halts.
    machine = _Machine(raster((BLACK, RED, DARK_MAGENTA)), ScriptedIO(""))
    assert machine.halted


def test_white_start_with_no_exit_terminates() -> None:
    assert execute(raster((WHITE,))) == ""


def test_white_start_and_trapped_slide_terminate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from esolangs.languages.piet import _geometry

    slides = iter([((1, 0), 0, -1), None])
    monkeypatch.setattr(_geometry, "slide", lambda *_args: next(slides))
    assert execute(raster((WHITE, LIGHT_RED))) == ""


# The character and the PNG scale do not interact, so scale is varied once.
@pytest.mark.parametrize(
    ("character", "scale"), [("Z", 1), ("\n", 1), ("\0", 1), ("ā", 3)]
)
def test_input_character_and_output_character(character: str, scale: int) -> None:
    # in(char), then out(char)
    program = raster(
        (LIGHT_RED, BLACK, BLACK, DARK_BLUE),
        (LIGHT_RED, LIGHT_RED, LIGHT_MAGENTA, DARK_BLUE),
        (BLACK, BLACK, BLACK, DARK_BLUE),
    )
    loaded = Raster.from_png(program.upscaled(scale).to_png())
    assert execute(loaded, character) == character


def test_public_api_loads_a_png(tmp_path: Path) -> None:
    program = raster(
        (LIGHT_RED, BLACK, BLACK, DARK_MAGENTA),
        (LIGHT_RED, LIGHT_RED, RED, DARK_MAGENTA),
        (BLACK, BLACK, BLACK, DARK_MAGENTA),
    )
    path = tmp_path / "program.png"
    path.write_bytes(program.to_png())
    assert execute_program("Piet", path).unwrap().output == "3"


def test_codel_chooser_selects_the_documented_edge(subtests: pytest.Subtests) -> None:
    for dp, cc, expected in [
        (0, -1, (1, 0)),
        (0, 1, (1, 1)),
        (1, -1, (1, 1)),
        (1, 1, (0, 1)),
        (2, -1, (0, 1)),
        (2, 1, (0, 0)),
        (3, -1, (0, 0)),
        (3, 1, (1, 0)),
    ]:
        with subtests.test(dp=dp, cc=cc, expected=expected):
            from esolangs.runtime.codels import leave

            block = {(0, 0), (0, 1), (1, 0), (1, 1)}
            assert leave(block, dp, cc) == expected


def test_switch_transition_changes_the_run_codel_chooser() -> None:
    program = raster(
        (LIGHT_RED, BLACK, BLACK, LIGHT_CYAN),
        (LIGHT_RED, LIGHT_RED, RED, LIGHT_CYAN),
        (BLACK, BLACK, BLACK, LIGHT_CYAN),
    )
    assert execute(program) == ""


def _execute_command(change, size, stack, io):
    before = tuple(stack)
    after, dp, cc, effect = _command(change, size, before)
    assert before == tuple(stack)
    stack[:] = _Machine.perform_io(after, effect, io)
    return dp, cc


def test_commands_are_repeatable_and_only_request_io() -> None:
    stack = (3, 5)
    assert _command((1, 0), 1, stack) == ((8,), 0, 0, None)
    assert _command((1, 0), 1, stack) == ((8,), 0, 0, None)
    assert _command((5, 1), 1, stack) == ((3,), 0, 0, ("write_num", 5))
    assert _command((4, 2), 1, stack) == (stack, 0, 0, ("read_num", 0))
    assert stack == (3, 5)


def test_halted_transition_preserves_state() -> None:
    from esolangs.languages.piet.interpreter import _advance

    state = ((0, 0), 0, -1, (3, 5), True)
    assert _advance(state, (None, 0, -1, 0, None)) == (state, None)
    # A lone black codel halts either way; red -> dark red would push.
    assert _advance(state, ((1, 0), 0, -1, 1, (0, 1))) == (state, None)


def test_switch_flips_the_codel_chooser_by_parity() -> None:
    from esolangs.languages.piet._geometry import Image
    from esolangs.languages.piet.interpreter import _advance

    image = Image(((RED, LIGHT_CYAN),))  # hue +3, lightness +2: switch
    for top, cc in ((1, 1), (2, -1), (3, 1)):
        state, _effect = _advance(
            ((0, 0), 0, -1, (top,), False), image.move((0, 0), 0, -1)
        )
        assert state[2:4] == (cc, ())


def test_numeric_and_character_commands_share_the_input_cursor() -> None:
    source = ScriptedIO("A -7\nB")
    stack: list[int] = []
    _execute_command((5, 0), 1, stack, source)
    _execute_command((4, 2), 1, stack, source)
    _execute_command((5, 0), 1, stack, source)
    _execute_command((5, 0), 1, stack, source)
    assert stack == [65, -7, 10, 66]
    assert source.position() == 6
    _execute_command((5, 0), 1, stack, source)
    assert stack == [65, -7, 10, 66]


def test_a_read_loop_on_a_cursorless_port_runs_to_eof() -> None:
    """A port with no cursor reports position 0; the snapshot counts reads."""
    io = PositionlessIO("x " * 10)
    machine = _Machine(raster((LIGHT_RED, DARK_BLUE)), io)
    assert not run_until_halt_or_cycle(machine, limit=1000)
    assert ScriptedIO.position(io) == 20  # every token was read


_WIKI = Path(__file__).parent / "fixtures"


def _stepped(name: str, stdin: str, steps: int) -> _Machine:
    raster_ = Raster.from_png((_WIKI / name).read_bytes())
    machine = _Machine(raster_, ScriptedIO(stdin))
    for _ in range(steps):
        if machine.halted:
            break
        machine.step()
    return machine


def test_wiki_hello_world_as_npiet_runs_it() -> None:
    """The caption says "Hello World!"; the image, under npiet too, prints this."""
    machine = _stepped("hello_world.png", "", 2000)
    assert machine.io.getvalue() == "Hello world\x1d"
    assert not machine.halted


def test_wiki_truth_machine_zero_halts() -> None:
    machine = _stepped("truth_machine.png", "0", 200)
    assert (machine.io.getvalue(), machine.halted) == ("0", True)


def test_wiki_truth_machine_one_repeats() -> None:
    machine = _stepped("truth_machine.png", "1", 500)
    assert not machine.halted
    assert set(machine.io.getvalue()) == {"1"}
    assert len(machine.io.getvalue()) > 20


def test_wiki_looping_counter_draws_its_triangle() -> None:
    """A 10x10-codel image at 50px per codel: rows of 1s, one longer each."""
    machine = _stepped("looping_counter.png", "", 3000)
    lines = machine.io.getvalue().split("\n")[:8]
    assert lines == ["1" * k for k in range(1, 9)]


def test_indexed_exits_match_each_direction_and_chooser():
    from itertools import product

    from esolangs.languages.piet._geometry import Image, colour
    from esolangs.runtime.codels import exit_step, find_block, leave

    for mask in range(1, 512):
        rows = tuple(
            tuple(RED if mask & (1 << (3 * y + x)) else YELLOW for x in range(3))
            for y in range(3)
        )
        image = Image(rows)
        for y, x in product(range(3), repeat=2):
            point = x, y
            if point in image.blocks:
                continue
            block = find_block(rows, point, colour)
            for dp, cc in product(range(4), (-1, 1)):
                actual = image.move(point, dp, cc)
                expected = exit_step(rows, block, dp, cc, colour)
                assert actual[:3] == (
                    (None, dp, cc) if expected is None else expected[:3]
                )
                assert image.blocks[point].exit(point, dp, cc) == leave(block, dp, cc)
            assert all(image.blocks[p] is image.blocks[point] for p in block)
            assert image.blocks[point].size == len(block)


def test_cached_white_trap_preserves_the_departing_block():
    from esolangs.languages.piet._geometry import Image

    image = Image(
        (
            (BLACK, BLACK, RED, BLACK, BLACK),
            (BLACK, WHITE, WHITE, WHITE, BLACK),
            (YELLOW, WHITE, WHITE, WHITE, BLACK),
            (BLACK, WHITE, WHITE, WHITE, BLACK),
            (BLACK, BLACK, BLACK, BLACK, BLACK),
        )
    )
    for cc in (-1, 1):
        for point, dp in [((0, 2), 0), ((2, 0), 1)]:
            machine = _Machine(image, ScriptedIO(""))
            machine.state = point, dp, cc, (17,), False
            machine.step()
            assert machine.state == (point, dp, cc, (17,), True)
    # A blocked first direction turns clockwise and flips the chooser.
    assert image.move((2, 0), 0, 1) == (None, 1, -1, 0, None)
    assert image.slides == {((1, 2), 0): None, ((2, 1), 1): None}
    corner = Image(((RED, WHITE, BLACK), (BLACK, YELLOW, BLACK)))
    for cc in (-1, 1):
        assert corner.move((0, 0), 0, cc)[:3] == ((1, 1), 1, -cc)
    assert len(corner.slides) == 1


def test_roll_reaches_below_the_stack_window() -> None:
    machine = _Machine(raster((LIGHT_RED, (0, 0, 255))), ScriptedIO())
    operands = tuple(range(50))
    machine.state = ((0, 0), 0, -1, (*operands, 50, 1), False)
    saved = machine.snapshot()
    machine.step()
    assert machine.stack == (49, *range(49))
    assert saved[3] == (*operands, 50, 1)
