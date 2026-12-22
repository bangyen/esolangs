"""Recognize the canonical source shapes emitted by the generator."""

import re

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.slashes.generator import (
    _DECODE,
    _DROP_INPUTS,
    _IDEOGRAPHS,
    _IGNORE,
    _ROW_RULES_TO,
    _RUNS,
    _SWEEP_DEF,
    _SYMBOLS,
    _UNARY,
    _run,
    _shared,
    _sweep_rules,
    _sweeps,
)


def _expand(program: str) -> tuple[str, int, int]:
    """Return the literal program, the rules' total length and their steps.

    Each rule is one parse step, one per rewrite and one failed search.
    A rule's symbol is one character never formed across a boundary, so
    ``str.replace`` rewrites what the leftmost-first loop would.
    """
    rules = steps = 0
    while (
        len(program) > 2
        and program[0] == "/"
        and (program[1] in _SYMBOLS + _RUNS or ord(program[1]) in _IDEOGRAPHS)
        and program[2] == "/"
    ):
        end = program.index("/", 3)
        symbol, spelled = program[1], program[3:end]
        program = program[end + 1 :]
        rules += end + 1
        steps += program.count(symbol) + 2
        program = program.replace(symbol, spelled)
    return program, rules, steps


def _is_unfilled_template(code: str) -> bool:
    """Recognize canonical templates without reserving literal dollars in ///."""
    if TEMPLATE_CHAR in code and re.fullmatch(r"/[$ab]+//[01]", code):
        return True
    rules, delimiter, data = code.partition(_DROP_INPUTS)
    if delimiter and (row := re.fullmatch(r"([$ab]+)([01])", data)):
        n, default = len(row[1]), row[2]
        minority = "10"[default == "1"]
        pattern = rf"(?:/[ab]{{{n}}}{default}/{minority}/)+"
        return (
            TEMPLATE_CHAR in row[1]
            and n <= _ROW_RULES_TO
            and re.fullmatch(pattern, rules) is not None
        )
    # Run and shared-subtable rules lead; check the literal they grow.
    _rules, delimiter, data = _expand(code)[0].partition(_DECODE)
    slots, cursor, table = data.partition(">")
    if (
        not delimiter
        or not cursor
        or TEMPLATE_CHAR not in slots
        or not re.fullmatch(r"(?:X?[$ab])+", slots)
    ):
        return False
    if not re.fullmatch(r"(?:q[AB])*", table):
        return False
    # Constant tables use the native literal form.
    read = len(slots) - 2 * slots.count("X")
    if read <= 0 or len(table) != 2 << read:
        return False
    bits = table.replace("qA", "0").replace("qB", "1")
    # Every bit is the slots' table's, so the whole source is its own rebuild.
    return code == _rows_source(bits, slots)


def _rows_source(bits: str, slots: str) -> str:
    """Rebuild the program for ``bits`` around ``slots``."""
    rules, root = _shared(bits)
    head = _IGNORE if "X" in slots else ""
    sweeps = _sweep_rules(bits)
    if sweeps.startswith(_SWEEP_DEF):
        lead, run = _run(_sweeps(bits))
        rules, sweeps = lead + rules, _SWEEP_DEF + run
    return rules + head + _UNARY + sweeps + _DECODE + slots + ">" + root
