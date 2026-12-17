"""Write a word of two-answer codes, then select a pair with the suffix inputs."""

from esolangs.generation.helpers import _ASCII_ZERO, move_text, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at

_READ = "," + "-" * _ASCII_ZERO
_ONE = ">+<[->->"
_ZERO = "<<]>[->"
_JOIN = "<]<"


def suffix_bits(inputs: int) -> int:
    """Fit the word in the linear command and tape budgets.

    Two prefix bits stay below five inputs, keeping the n=3/4 worst sizes
    ([ablations.wider_suffix_20261217]).
    """
    return max(1, min(inputs - 2, inputs.bit_length()))


def _reader(gaps: list[int], high: int) -> str:
    # The first test starts on its guard at cell 1.
    if not high:
        return ""
    reads = ">>".join("," * gap + _READ for gap in gaps[:high])
    return reads + move_text(2 * (high - 1), 1, ">", "<")


def _decoder(gaps: list[int], high: int, k: int, *, inverted: bool) -> str:
    code = [">" * max(0, 2 * high - 1)]
    for rank in range(k - 1):
        distance = 1 << (k - 1 - rank)
        code.extend(("," * gaps[high + rank], _READ, "[", ">" * distance, "]"))
    # The selected code is at S+1. Consume its three possible units,
    # writing its high and low bits at S and S+4. Inverting the initial
    # bits and the updates keeps both cells in {0,1} on both polarities.
    toggle, undo = ("-", "+") if inverted else ("+", "-")
    code.extend(
        (
            "+>>>>+<<<" if inverted else ">",
            "[->>>",
            toggle,
            "<<<[-<",
            toggle,
            ">>>>",
            undo,
            "<<<[->>>",
            toggle,
            "<<<]]]",
            ">",
            "," * gaps[-2],
            _READ,
            "[>>>>]",
            "," * gaps[-1],
            "<<",
            "+" * _ASCII_ZERO,
            ".",
        )
    )
    return "".join(code)


def shorter_lookup(table: str, n: int, incumbent: str) -> str:
    """Price both polarities before emitting word literals."""
    kept = essential_inputs(table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    k = suffix_bits(len(kept))
    high = len(kept) - k
    reader = _reader(gaps, high)
    decoder = _decoder(gaps, high, k, inverted=False)
    fixed = len(reader) + len(decoder)
    if fixed >= len(incumbent):
        return incumbent

    table = read_at(table, kept, n)
    ids = subtree_ids(table)
    pieces: list[str | list[int]] = []
    direct, inverse = fixed, fixed + 8

    def visit(depth: int, index: int) -> None:
        nonlocal direct, inverse
        if depth == high:
            start = index << k
            pairs = [
                int(table[i : i + 2], 2) for i in range(start, start + (1 << k), 2)
            ]
            pieces.append(pairs)
            marks = sum(pairs)
            direct += marks
            inverse += 3 * len(pairs) - marks
            for i in reversed(range(len(pairs))):
                if pairs[i]:
                    direct += 2 * (2 * i + 1)
                    break
            for i in reversed(range(len(pairs))):
                if pairs[i] < 3:
                    inverse += 2 * (2 * i + 1)
                    break
            return
        zero = 2 * index
        children = ids[depth + 1]
        if children[zero] == children[zero + 1]:
            pieces.append(">>")
            visit(depth + 1, zero)
            pieces.append("<<")
            return
        # The reader reaches the root guard directly; the suffix starts there too.
        pieces.append(_ONE if depth else _ONE[1:])
        visit(depth + 1, zero + 1)
        pieces.append(_ZERO)
        visit(depth + 1, zero)
        pieces.append(_JOIN if depth else _JOIN[:-1])

    visit(0, 0)
    framing = sum(len(part) for part in pieces if isinstance(part, str))
    if framing + min(direct, inverse) >= len(incumbent):
        return incumbent
    inverted = inverse < direct
    out = [reader]
    for part in pieces:
        if isinstance(part, str):
            out.append(part)
            continue
        pos = 0
        for i, value in enumerate(part):
            marks = 3 - value if inverted else value
            if marks:
                dest = 2 * i + 1
                out.extend((">" * (dest - pos), "+" * marks))
                pos = dest
        out.append("<" * pos)
    out.append(_decoder(gaps, high, k, inverted=True) if inverted else decoder)
    return "".join(out)
