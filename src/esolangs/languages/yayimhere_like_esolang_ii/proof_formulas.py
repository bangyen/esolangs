"""Workspace bounds for the lazy selector graph."""

from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    _PICK_DONE,
    _SHARED_PREFIX,
)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price shared output by source width and the original routes by arity."""
    if _PICK_DONE in program:
        return {"P": _pair_bound(n, len(program))}
    if program.startswith(_SHARED_PREFIX):
        pairs = (n - 1) // 2
        width = (len(program) + 7768 + 70 * n + 253 * pairs - 1).bit_length()
        refs = 14938 + 136 * n + 506 * pairs
        indices = (n + 1) * n.bit_length() - (1 << n.bit_length()) + 2
        fixed = 82335 + 796 * n + 2277 * pairs + indices
        return {"P": refs * width + fixed}
    if n <= 6:
        return {"P": (240169, 259568, 272669, 289391, 312548, 330321)[n - 1]}
    maximum = _two_zero_maximum(n, (n - 3) // 2)
    if n % 2 == 0:
        maximum = max(maximum, _even_maximum(n))
    return {"P": maximum}


def _even_maximum(n: int) -> int:
    """Workspace of the maximum-crossing even witness."""
    width = n.bit_length()
    indices = (n + 1) * width - (1 << width) + 2
    return (14287 + 389 * n) * (n + 8) + 79299 + 3869 * (n // 2) + indices


def _two_zero_maximum(n: int, pairs: int) -> int:
    """Workspace after two ordinary zero routes and full-width remaining routes."""
    indices = (n + 1) * n.bit_length() - (1 << n.bit_length()) + 2
    refs = 14813 + 136 * n + 506 * pairs
    fixed = 81686 + 796 * n + 2277 * pairs + indices
    return (refs - 36) * (n + 9) + fixed - 248


def _pair_bound(n: int, length: int) -> int:
    """Bound the pair route: every level and every table reduce alike.

    Only the final leaf's opcode depends on the table, and the tree's shape
    fixes every address, so allocations depend on n alone: at most ``A``
    applications (the count numeral unfolds by bits of n) and ``M`` other
    nodes.  At most 13 stack and 257 force references and the head and
    tail are live, each one address wide, plus one bit per input byte.
    """
    applications = 7348 + 275 * n + 13 * n.bit_length() + 41 * n.bit_count()
    others = 310 + 4 * n
    width = (length + applications + others).bit_length()
    return (
        applications * (9 + 2 * width)
        + others * (57 + 2 * width)
        + (13 + 257 + 2) * width
        + n
    )
