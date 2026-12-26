"""Nybbleist source wrapping between commands and inside a long push."""

from __future__ import annotations

from esolangs.generation.wrap import _token_fit, _tokens, balance_width, wrap_tokens


def _pattern(limit: int) -> str:
    """Match a command with its operands, a push in pieces of at most ``limit``.

    Whitespace is ignored, so any break is legal.  The table is a push or a few of
    O(T) characters, and held balanced area at T**1.97 until they could break.
    """
    piece = f"[0-9A-FXY]{{1,{max(1, limit - 1)}}}"
    return rf"\*?{piece}|[<>?!@:#%+\-^&\[\]|$~][0-9A-FXY]*|[\s\S]"


def _nybbleist(program: str, width: int) -> str:
    """Wrap to ``width``, breaking only the pushes no line of it holds."""
    return wrap_tokens(program, width, _pattern(width))


def _balance_nybbleist(program: str) -> str:
    """Return the squarest wrap, breaking only pushes wider than the square."""
    return _token_fit(program, _tokens(program, _pattern(balance_width(program))))
