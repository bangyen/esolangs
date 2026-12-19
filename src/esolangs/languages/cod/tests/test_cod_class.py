"""The bound of docs/proofs/cod-halting-decidable.md, checked against real runs."""

from __future__ import annotations

from collections import Counter

import pytest

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.cod.interpreter import _advance, _Cod, _Image, _parse
from esolangs.languages.cod.tests.cod_model import ponds

LOOP = "~~~~~\n~>  ~\n~ ~ ~\n~   ~\n~~~~~"
BOUNCE = "~~~~~~~\n~>)(--~\n~~~~~~~"


def all_die(image: _Image, bound: int) -> bool:
    """Whether every cod dies, from the finite graph of ``|value| <= bound``.

    Walks each cod alone, depth first; False too if one meets an error.
    """
    done: set[_Cod] = set()
    for start in image.start:
        path, open_cods = [(start, iter([start]))], set()
        while path:
            cod, children = path[-1]
            child = next(children, None)
            if child is None:
                path.pop()
                open_cods.discard(cod)
                done.add(cod)
            elif child in open_cods or abs(child[3]) > bound:
                return False  # a repeat, or a climb that repeats a state
            elif child not in done:
                try:
                    after, _ = _advance((child,), image, ())
                except (ProgramError, HaltError):
                    return False
                open_cods.add(child)
                path.append((child, iter(after)))
    return True


def _run(image: _Image) -> str:
    state = image.start
    for _ in range(1000):
        if not state:
            return "dead"
        try:
            state, _ = _advance(state, image, ())
        except (ProgramError, HaltError) as error:
            return "met" if "meet" in str(error) else "error"
    return "alive"


@pytest.mark.medium
def test_the_bounded_graph_decides_whether_every_cod_dies() -> None:
    seen: Counter[tuple[bool, str]] = Counter()
    wrong = 0
    for source, _ in ponds(1, 3000, [LOOP, BOUNCE]):
        if "." in source:
            continue
        try:
            image = _parse(source)
        except ProgramError:
            continue
        states = 4 * sum(ch != "~" for row in image.grid for ch in row)
        dies, end = all_die(image, states), _run(image)
        assert end != ("alive" if dies else "dead"), source
        assert not (dies and end == "error"), source
        seen[dies, end] += 1
        # Control: a bound of 0 calls every cod that counts immortal.
        wrong += end == "dead" and not all_die(image, 0)
    assert seen[True, "dead"] > 600
    assert seen[False, "alive"] > 150
    assert wrong > 200
