"""Executed-word and snapshot-bit bounds for the shared store loop."""

from esolangs.generation.decision import residual_count_bound


def node_cap(n: int) -> int:
    """The most distinct residuals, including constants at each input depth."""
    return residual_count_bound(n) + (1 << min(1, n))


_DISCARD = "%%Inputchar %%Empty %%Store"


def _named(words: list[str]) -> bool:
    """Whether ``words`` are the named-chunk route: its root body opens a name."""
    return "@@@@[" in words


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
    is one.  Every ignored input is a three-word discard.
    """
    ignored = program.count(_DISCARD)
    u = n - ignored
    high = min(4, (u - 1) // 3 + 1)
    b = u - high
    triples = (1 << high) + 18 + max(0, b - 6)
    reads = sum(8 + _tail_steps(k) for k in (*range(b - 3, -1, -1), 1, 0))
    return 59 + 26 * triples + 2 * high + reads + 3 * ignored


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


def _joined_words(raw: list[str]) -> list[str]:
    """Reconstruct the original words after balanced source cuts."""
    words: list[str] = []
    for word in raw:
        if word == "%%Concatenate":
            right, left = words.pop(), words.pop()
            words.append(left + right[2:])
        else:
            words.append(word)
    return words


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Measure raw frame words and reconstruct store keys and bodies."""
    raw = program.split()
    chars = sum(map(len, raw))
    if "%%Store" not in raw:
        return {"C": 0, "R": chars, "W": len(raw), "B": 0, "A": 0, "H": 0, "K": 0}
    words = _joined_words(raw)
    # Five helper-store words, 2n fillers, three dummy words, then triples
    # and the seven-word initial call. Cuts reconstruct this same layout.
    helper = len(words[1]) - 2
    triples = words[8 + 2 * n : -7]
    names = [len(triples[i]) - 2 for i in range(0, len(triples), 3)]
    bodies = [len(triples[i]) - 2 for i in range(1, len(triples), 3)]
    return {
        "C": 1,
        "R": chars,
        "W": len(raw),
        "B": sum(bodies),
        "A": sum(names),
        "H": helper,
        "K": max(names),
    }


def workspace_bound(n: int, program: str) -> int:
    """Price the retained source, globals, stack and active frames."""
    raw = program.split()
    if n <= 3 and "@@[_s" in program and "%%Concatenate" not in raw:
        return (10032, 14173, 15973)[n - 1]  # every table run, unwrapped
    if _named(raw):
        return _named_workspace(n, raw)
    if "@@[_step]" not in raw:
        terms = workspace_terms(n, program)
        if not terms["C"]:
            return 8 * (terms["R"] + n + 1) + (n + 1).bit_length() + 1 + n.bit_length()
        r, w, b, a, h, k = (terms[key] for key in ("R", "W", "B", "A", "H", "K"))
        return (
            8 * (r + 26 + 2 * b + 3 * a + 2 * h + k)
            + 10
            + (w - 1).bit_length()
            + n.bit_length()
        )

    words = _joined_words(raw)
    triples = words[8 : -8 - 7 * n]
    names = [len(word) - 2 for word in triples[::3]]
    bodies = [len(word) - 2 for word in triples[1::3]]
    helper = len(words[1]) - 2
    # Globals hold one key/body of each triple. The queue holds two keys
    # and a body per triple. The active helper/dispatcher and child frame
    # can retain a few further copies plus bounded cursor and local data.
    chars = (
        sum(map(len, raw))
        + 3 * sum(names)
        + 2 * sum(bodies)
        + 3 * helper
        + 4 * max(bodies)
        + 5 * max(names)
        + 64
    )
    return 8 * chars + 4 * len(raw).bit_length() + n.bit_length() + 32


def _named_workspace(n: int, raw: list[str]) -> int:
    """Price the named-chunk route as the records route.

    That is retained source, globals, the queue's name/body/marker per
    triple, and active frames.  Its triples follow four fillers, the store
    helper and the dummy; the raw words have no cuts.
    """
    start = raw.index("@@[_x]") + 3
    end = start
    while raw[end + 2] == "@@!":
        end += 3
    names = [len(word) - 2 for word in raw[start:end:3]]
    bodies = [len(word) - 2 for word in raw[start + 1 : end : 3]]
    helper = len(raw[5]) - 2
    chars = (
        sum(map(len, raw))
        + 3 * sum(names)
        + 2 * sum(bodies)
        + 3 * helper
        + 4 * max(bodies)
        + 5 * max(names)
        + 64
    )
    return 8 * chars + 4 * len(raw).bit_length() + n.bit_length() + 32
