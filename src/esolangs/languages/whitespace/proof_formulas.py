"""Exact execution terms for Whitespace programs from n=7."""

from __future__ import annotations

from esolangs.languages.whitespace.interpreter import _parse


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """Return parsed instruction count ``K`` (folded literal + shared step + main)."""
    ops, _ = _parse(program)
    return {"K": len(ops)}
