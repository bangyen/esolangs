"""REFRACTRAN's multiply/divide directions and fraction cursor."""

import re
import sys
from math import prod

import pytest

import esolangs
from esolangs.languages.refractran import interpreter as native
from esolangs.languages.refractran.interpreter import _Machine, run
from esolangs.languages.refractran.tests.oracle_checks import dump_integer
from esolangs.languages.refractran.tests.test_integration_refractran import (
    check_serialized_narrow_template_and_vm,
)
from esolangs.runtime.io import ScriptedIO
from tests.support.fixtures import text
from tests.support.prepared_support import check_image_reuse
from tests.support.vm_support import assert_rejected_output_retry


@pytest.mark.medium
def test_fraction_search(monkeypatch: pytest.MonkeyPatch) -> None:
    """Directions, malformed sources and serialized templates."""
    from esolangs.languages.refractran.tests.oracle_checks import check_raw_refractran

    check_raw_refractran()
    check_serialized_narrow_template_and_vm()
    cases = [
        ("2 3/2", "2^0 3^1", "reverse"),
        ("8 2/3", "2^3 3^0", "forward"),
        ("2 3/5 3/2", "2^0 3^0 5^1", "forward"),
        ("2 6/4", "2^0 3^1", "reverse"),
        ("2^3*3 # initial\n 5/7", "2^3 3^1 5^0 7^0", "forward"),
        ("1", "1", "forward"),
    ]
    for source, registers, search in cases:
        io = ScriptedIO()
        run(source, io)
        assert io.getvalue() == f"Registers: {registers}\nSearch: {search}\n"
    for source in ["", "0", "-1", "2^-1", "2 0/3", "2 3/0", "2 abc"]:
        with pytest.raises(ValueError, match=r"initial|fraction"):
            run(source, ScriptedIO())
    _check_large_operands()

    assert_rejected_output_retry(
        "REFRACTRAN",
        "6",
        "Registers: 2^1 3^1\nSearch: forward\n",
        "Registers: 2^1 3^1\nSearch: forward\n",
        prefix=0,
        monkeypatch=monkeypatch,
        unchanged_if_unwritten=True,
        following_writes=(),
    )

    machine = _Machine("2 3/5 3/2", ScriptedIO())
    machine.step()
    assert tuple(machine.state) == (1, 2, 1)
    machine.step()
    assert tuple(machine.state) == (0, 3, -1)
    machine.step()
    assert tuple(machine.state) == (1, 5, 1)
    machine.step()
    assert tuple(machine.state) == (2, 5, 1)
    check_image_reuse(
        "REFRACTRAN",
        "2 3/5 3/2",
        native,
        "_parse",
        monkeypatch,
        cases=(("", "Registers: 2^0 3^0 5^1\nSearch: forward\n"),) * 3,
    )


_TWO = "Registers: 2^1\nSearch: reverse\n"


def _check_large_operands() -> None:
    huge = "9" * 641
    api = esolangs.Language("REFRACTRAN")
    limits = esolangs.ExecutionLimits(max_steps=4)
    original = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        code = f"1^{huge} 2/1"
        assert api.run(code).unwrap().output == _TWO
        assert api.run(code, limits=limits).unwrap().output == _TWO
        assert api.run(code, isolated=True, limits=limits).unwrap().output == _TWO
        code = f"{huge} {huge}/{huge}"
        output = api.run(code, limits=limits).unwrap().output
        assert dump_integer(output) == 10**641 - 1
    finally:
        sys.set_int_max_str_digits(original)


def _retrograde(code: str, depth: int = 0) -> list[str]:
    """Compile ``* > { }`` with the page's fraction lists."""
    toggle, shift, enter, leave = (
        part.splitlines()
        for part in text("refractran", "wiki_retrograde.txt").strip().split("\n\n")
    )
    out: list[str] = []
    while code:
        if code[0] != "{":
            out += toggle if code[0] == "*" else shift
            code = code[1:]
            continue
        level = end = 0
        while not end or level:
            level += {"{": 1, "}": -1}.get(code[end], 0)
            end += 1
        # The page makes a block conditional by multiplying each fraction.
        body = [
            f"@inner_reverse_N * {fraction.replace('/', '/ @inner_forward_N *')}"
            for fraction in _retrograde(code[1 : end - 1], depth + 1)
        ]
        out += [x.replace("_N", f"_{depth}") for x in enter + body + leave]
        code = code[end:]
    return out


@pytest.mark.parametrize(
    "code",
    [
        "*>*>",
        "{*}",
        "*{>*}",
        "{*{*>*}*}",
        "**{{**>*}{*}}",
        "*>*{*{*>*}*}",
        "*{>{*}>*}>*",
    ],
)
def test_the_wikis_retrograde_simulation(code: str) -> None:
    from esolangs.languages.retrograde.interpreter import _Machine as Retrograde

    fractions = _retrograde(code)
    names = ["@left_tape", "@right_tape", "@current_is_1", "@current_is_0"]
    names += sorted(set(re.findall(r"@\w+", " ".join(fractions))) - set(names))
    primes = [p for p in range(2, 100) if all(p % q for q in range(2, p))]
    prime = dict(zip(names, primes, strict=False))

    def value(side: str) -> int:
        return prod(prime[name] for name in re.findall(r"@\w+", side))

    source = " ".join(
        "/".join(str(value(side)) for side in fraction.split("/"))
        for fraction in fractions
    )
    io = ScriptedIO()
    run(f"{prime['@current_is_0']} {source}", io)

    direct = Retrograde(code, ScriptedIO())
    while not direct.halted:
        direct.step()
    _, at, _, left, right = direct.state
    cells = [
        int(bool((right >> q if q >= 0 else left >> ~q) & 1)) for q in range(-9, 10)
    ]
    here = at + 9
    expected = (
        2 ** sum(bit << k for k, bit in enumerate(reversed(cells[:here])))
        * 3 ** sum(bit << k for k, bit in enumerate(cells[here + 1 :]))
        * prime["@current_is_1" if cells[here] else "@current_is_0"]
    )
    assert dump_integer(io.getvalue()) == expected
