"""Execute the planner's routes, with a landing on the way or two."""

from esolangs.languages.malbolge.generator.emitter import _Planner
from esolangs.languages.malbolge.generator.isa import _g, _program, _render
from esolangs.languages.malbolge.interpreter import _advance, _initial_memory


def check_navigation() -> None:
    """Follow each route from its start and require it to end at its target."""
    ceiling = 282
    walked: list[int | None] = [_g(a) for a in range(ceiling)]
    # Only cell 250 jumps, to 201, and cell 210 from there to 35.
    sparse: list[int | None] = [None] * ceiling
    sparse[250], sparse[210] = 200, 34
    routes = (
        (190, 35, walked),
        (40, 120, walked),
        (225, 160, walked),
        (150, 210, walked),
        (240, 40, sparse),
    )
    for start, target, known in routes:
        planner = _Planner(700, start, known.copy(), 2000)
        planner.goto(target)
        mem = list(_initial_memory(_render(_program(planner.code), planner.c)))
        for address, value in enumerate(known):
            if value is not None:
                mem[address] = value
        state = 0, 700, start, False
        for _ in range(planner.c - 700):
            state, writes, _ = _advance(state, mem)
            for address, value in writes:
                mem[address] = value
        assert state == (0, planner.c, target, False)
