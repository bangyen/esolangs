"""Workspace bounds for the lazy selector graph."""

from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    _PICK_DONE,
    _SHARED_PREFIX,
    _arm,
    _tokens,
)

#: An argument only the decoder of 2^h rows spells, by h.
_DECODERS = {
    1: "".join(_tokens(("r", _arm(0, 2)))),
    2: "".join(_tokens((("h", _arm(0, 4)), "h"))),
}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price full pair trees exactly and bound folded, shared and original routes."""
    for held, decoder in _DECODERS.items():
        if decoder in program:
            return {"P": _pair_bound(n, len(program), held)}
    if _PICK_DONE in program:
        full_len = 6 * (1 << n) + 26 * n.bit_length() + 50 * n.bit_count() + 1003
        if n >= 3 and len(program) == full_len:
            return {"P": _pair_exact(n)}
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


def _pair_exact(n: int) -> int:
    """Exact workspace maximum of a full pair tree (leaf 0 on worst input row).

    At n=3..12 the source length crosses a power-of-two boundary during
    allocation; measured maxima are pinned directly (attained on 111 at n=3,
    0011 at n=4, 00000 at n=5, 01...1 at n=6..7 and 001...1 at n=8..12).
    From n=13, 6*2^n + A + M < 8*2^n so every runtime and upper-tree address
    has width w = n + 3, and row 001...1 keeps all tree references >= 4*2^n
    while maximizing bit-1 allocations.
    """
    small = (
        270927,
        279814,
        291700,
        307213,
        326450,
        339260,
        361836,
        384967,
        414878,
        441959,
    )
    if n <= 12:
        return small[n - 3]
    w = n + 3
    bl = n.bit_length()
    bc = n.bit_count()
    indices = (n + 1) * bl - (1 << bl) + 2
    args = 12 * w + (0 if bc == 1 else 1 if bc == 2 else w)
    return (
        (554 * n + 26 * bl + 82 * bc + 2) * w
        + 17362 * n
        + 117 * bl
        + 369 * bc
        + 125183
        + indices
        + args
    )


def _pair_bound(n: int, length: int, held: int = 0) -> int:
    """Bound the pair route: every level and every table reduce alike.

    Only the final leaf's opcode depends on the table, and the tree's shape
    fixes every address, so allocations depend on n alone: at most ``A``
    applications (the count numeral unfolds by bits of n) and ``M`` other
    nodes.  At most 13 stack (20 on coded leaves) and 257 force references
    and the head and tail are live, each one address wide, plus one bit per
    input byte.
    """
    # A coded leaf allocates more, by its dearest code; counting the last
    # ``held`` inputs as picked as well only raises the bound.
    applications = (7348, 7583, 8334)[held]
    applications += 275 * n + 13 * n.bit_length() + 41 * n.bit_count()
    others = (310, 313, 329)[held] + 4 * n
    width = (length + applications + others).bit_length()
    return (
        applications * (9 + 2 * width)
        + others * (57 + 2 * width)
        + (13 + 7 * (held > 0) + 257 + 2) * width
        + n
    )
