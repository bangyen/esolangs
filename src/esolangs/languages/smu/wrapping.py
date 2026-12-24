"""Smu source wrapping between macro names and flat literals."""

from __future__ import annotations

from esolangs.generation.wrap import _token_fit, _tokens, balance_width, wrap_tokens


def _pattern(limit: int) -> str:
    """Match a flat literal of at most ``limit`` characters, a macro name or one.

    The preprocessor drops whitespace, so any break is legal.  A literal like
    ``(+)`` and a name like ``0u`` stay whole, but the table is one literal of
    O(T) characters and held balanced area at T**1.99 until it could break.
    """
    return rf"\([^()]{{0,{max(0, limit - 2)}}}\)|\d+[A-Za-z]|[\s\S]"


def _smu(program: str, width: int) -> str:
    """Wrap to ``width``, breaking only the literals no line of it holds."""
    return wrap_tokens(program, width, _pattern(width))


def _balance_smu(program: str) -> str:
    """Return the squarest wrap, breaking only literals wider than the square."""
    return _token_fit(program, _tokens(program, _pattern(balance_width(program))))
