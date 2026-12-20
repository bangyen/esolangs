"""Executed-word and snapshot-bit bounds for the shared store loop."""

from esolangs.generation.decision import residual_count_bound
from esolangs.generation.reachable import all_row_bounds
from esolangs.languages.quassaunt.generator import _BIND_BYTES


def node_cap(n: int) -> int:
    """The most distinct residuals, including constants at each input depth."""
    return residual_count_bound(n) + (1 << min(1, n))


_DISCARD = "%%Inputchar %%Empty %%Store"


def _named(words: list[str]) -> bool:
    """Whether ``words`` are the named-chunk route: its root body opens a name."""
    return "@@@@[" in words or _binds_bytes(words)


def _binds_bytes(words: list[str]) -> bool:
    """Whether the root body binds the 256 byte symbols before it opens one."""
    return "@@" + _BIND_BYTES in words


def _tail_steps(k: int) -> int:
    """Words run dropping ``2^k`` characters.

    Inline through k = 3, then a seven-word call to a helper running two
    calls one level down.
    """
    return (1 << k) if k <= 3 else 15 * (1 << k) // 8 - 7


def named_steps(n: int, program: str) -> int:
    """Steps of the named-chunk route on the all-ones row, every row's ceiling.

    Each stored triple costs 26 words through the store loop, each high bit
    two, and each conditional tail read eight plus its tails when the bit
    is one.  Every ignored input is a three-word discard.  Byte symbols drop
    the sixteen digits and add a 256-round loop.
    """
    ignored = program.count(_DISCARD)
    u = n - ignored
    high = min(4, (u - 1) // 3 + 1)
    b = u - high
    octets = _binds_bytes(program.split())
    digit = 3 if octets else 2
    triples = (1 << high) + (2 if octets else 18) + max(0, b - digit - 4)
    reads = sum(8 + _tail_steps(k) for k in (*range(b - digit), *range(digit)))
    fixed = 59 + 13056 * octets
    return fixed + 26 * triples + 2 * high + reads + 3 * ignored


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count cuts and input-independent transitions for the record route.

    G is the named-chunk route's step count, or 0 for any other layout.  A
    direct store (C) runs 26 words a stored triple (S), eight a level and
    seven more for each test, at most one a level of the X in its bodies.
    """
    words = program.split()
    cuts = words.count("%%Concatenate")
    if _named(words):
        return {
            "C": 0,
            "S": 0,
            "X": 0,
            "Q": 0,
            "D": 0,
            "J": 0,
            "N": 1,
            "G": named_steps(n, program),
        }
    records = int("@@[_step]" in words)
    # Five helper words, the dummy triple, three fixed triples, bootstrap,
    # n seven-word calls and the final print leave three words per state.
    states = (len(words) - 2 * cuts - 25 - 7 * n) // 3 if records else 0
    return {
        "C": int("%%Store" in words and not records),
        "S": words.count("@@!"),
        "X": program.count("%%Inputchar?%%Empty?"),
        "Q": cuts,
        "D": states,
        "J": records,
        "N": 0,
        "G": 0,
    }


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the stack, frames, globals, locals and cursor, over every row."""
    return {"W": all_row_bounds("Quassaunt", program, n)[1]}
