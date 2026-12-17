"""Size bound for the ranked-name SendStuff diagram."""

from esolangs.languages.sendstuff.generator import _MACROS


def _chars(n: int, _: str) -> int:
    """Bound the diagram by its widest layers and its ranked name widths.

    Depth d holds at most min(2^d, 2^(2^(n-d))) nodes (I in all, the root
    anonymous), each at most 9 characters besides its names: ``|``, ``(``,
    ``!y `` or ``Input>``, ``!z `` and ``)``.  The two leaves add
    ``Constant 4x>(Output)`` and framing, 23 each.  The N = I + 1 names
    occur once each and once per reference, at most 2I, so O = N + 2I
    times, less one a skip node: a depth holding all of its functions holds
    those skipping the next input.  The 64 most-referenced names take one
    character; the N - 64
    least-referenced carry at most their share of the occurrences, and
    those are the ones a second character can reach (a third past
    64 + 64^2).  Constant and last-input readers are at most 8n+30.
    n = 1 is 38 by exhaustion.
    """
    if n == 1:
        return 38
    nodes = sum(min(1 << d, 1 << (1 << (n - d))) for d in range(n))
    # A depth holding every function of its n - d inputs holds the
    # 2^(2^(n-d-1)) that skip the next input, ``Input>`` with one reference.
    skips = sum(1 << (1 << (n - d - 1)) for d in range(n) if (1 << (n - d)) <= d)
    names = nodes + 1
    occurrences = names + 2 * nodes - skips
    width = occurrences * names
    for cut in (64, 64 + 64**2, 64 + 64**2 + 64**3):
        width += occurrences * max(0, names - cut)
    return len(_MACROS) + 46 + 9 * nodes + -(-width // names)
