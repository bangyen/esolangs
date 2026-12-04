"""Recognize the canonical source shapes emitted by the generator."""

import re

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.slashes.generator import (
    _DECODE,
    _DROP_INPUTS,
    _IGNORE,
    _ROW_RULES_TO,
    _UNARY,
    _shared,
    _sweep_rules,
)
from esolangs.languages.slashes.proof_formulas import _expand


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
    # Shared-subtable rules lead; check the literal they grow.
    prefix, delimiter, data = _expand(code)[0].partition(_DECODE)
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
    ignored = slots.count("X")
    head = _IGNORE if ignored else ""
    read = len(slots) - 2 * ignored  # constant tables use the native literal form
    if read <= 0 or len(table) != 2 << read:
        return False
    bits = table.replace("qA", "0").replace("qB", "1")
    rules, root = _shared(bits)
    return (
        prefix == head + _UNARY + _sweep_rules(bits)
        and code == rules + prefix + _DECODE + slots + ">" + root
    )
