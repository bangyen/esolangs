"""kxgxyo source wrapping: a ``k`` push keeps its number on its line."""

from __future__ import annotations

import re

from esolangs.generation.wrap import _join_tokens, _token_fit

_INSTRUCTION = re.compile(r"k\s+\S+|\S+")


def _instructions(program: str) -> list[str]:
    return [" ".join(match.split()) for match in _INSTRUCTION.findall(program)]


def _kxgxyo(program: str, width: int) -> str:
    """Wrap between whole instructions, never between ``k`` and its number."""
    return _join_tokens(_instructions(program), width, " ")


def _balance_kxgxyo(program: str) -> str:
    """Return the squarer of ``program`` and its balanced instruction fit."""
    return _token_fit(program, _instructions(program), " ")
