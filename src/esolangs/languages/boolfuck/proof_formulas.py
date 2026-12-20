"""Snapshot-bit bounds."""

import re

#: The lookup's return and print: back over the block, then the answer byte.
_PRINT = ";[+];;;+;;+;;"


#: A leaf's writes, after either branch's entry or, unbranched, at the start.
_LEAVES = re.compile(r"(?:\[\+<\+|<\[\+)([+>]*)")


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Distinguish the symmetric counter and the drain-only prefix.

    W is a lookup's exact control and set cells, else 0.
    """
    source = "".join(program.split())
    symmetric = source.startswith("+>" * n + "<" * n + "[,,,,,,,,>]")
    lookup = source.endswith(_PRINT)
    return {
        "C": int(not symmetric and not lookup and source.startswith("," * (8 * n))),
        "S": int(symmetric),
        "Q": int(lookup),
        "W": _lookup_bits(source) if lookup else 0,
    }


def _bits(value: int) -> int:
    return max(value.bit_length(), 1) + (value < 0)


def _lookup_bits(source: str) -> int:
    """Return a lookup's peak control and set-cell bits, over its rows.

    ``b`` branches put a leaf's first 1 on cell ``-b``; the walk starts past
    its block and each input's byte sets the cell it ends on.  Control peaks
    after the last byte's first read, 24 and 7 (5 and 3 bits) of its byte held
    beside two empty output registers, or at the last print, on the entry
    with 48 and 7 buffered beside two empty input registers.
    """
    back = source.removesuffix(_PRINT).rstrip("+")
    block = len(back) - len(back.rstrip("<")) - 1
    leaves = _LEAVES.findall(source) or [source[: source.index(",")]]
    branches = (source.count("[+<+") + 1).bit_length() - 1
    walked = _bits(len(back.rstrip("<")) - 7) + 10
    printed = _bits(len(source) - 1) + 11
    peak = 0
    for leaf in leaves:
        cell, stored = -branches, set[int]()
        for char in leaf:
            if char == "+":
                stored.add(cell)
            else:
                cell += 1
        ones = sum(map(_bits, stored))
        for end in range(cell, cell + block):
            entry = end - block - 1
            far, at = max(_bits(cell), _bits(end)), _bits(entry)
            # Printing sets the entry, if it was 0, for the ASCII high bits.
            extra = max(far, at * (entry not in stored))
            peak = max(peak, ones + extra + max(walked + far, printed + at))
    return peak


#: A lookup's branch on one input, up to its 1-side, and an ignored byte.
_OPEN, _SKIP = ",<,,,,,,,+>[+<+", "," * 8


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: the steps of a program's longest run; a bound for trees and gates.

    A taken loop costs its body and three, a skipped one one.  All walked
    inputs set is a lookup's worst row: each saves at least the 4 its last
    cell's answer can cost.  A count's is all ones (popcount_stream).
    """
    source = "".join(program.split())
    if source.startswith("+>" * n + "<" * n + "[,,,,,,,,>]"):
        return {"E": 14 * n + 11 + 2 * source.endswith("+;+;;;+;;+;;")}
    if source.endswith(_PRINT):
        end = source.index("]>,", source.rindex("+<+")) if _OPEN in source else -2
        branches, tail = source[: end + 2], source[end + 2 :]
        if not branches:
            at = source.index(",")
            branches, tail = source[:at], source[at:]
        # The tail's last loop, ``[+]``, runs only for an entry of 1.
        rest = len(tail) + tail.count("[+>") - 2
        flip = tail.endswith("+" + _PRINT)
        return {"E": rest + _leaf_steps(branches, flip=flip)}
    if source.startswith(",>,,,,,,,<[+>>[>]"):
        flips = [len(run) for run in re.findall(r"\[\+(<+)\+>+\]", source)]
        first = int(source.startswith(">+", 25 * n))
        steps = 3 * n**2 + 24 * n + 14 + sum(2 * j + 5 for j in flips)
        return {"E": steps + first}
    return {"E": len(source) + source.count("[")}


def _leaf_steps(text: str, *, flip: bool) -> int:
    """The longest run of a branch tree, with 3 for a last entry of 1."""
    start = text.find(_OPEN)
    if start < 0:
        return len(text) + 3 * (text.endswith("+>>") != flip)
    at = start + len(_OPEN)
    depth, stop = 1, at
    while depth:
        depth += {"[": 1, "]": -1}.get(text[stop], 0)
        stop += 1
    one = _leaf_steps(text[at : stop - 1], flip=flip)
    zero = _leaf_steps(text[stop + len("<[+") : -len("<]>")], flip=flip)
    # The 1-side runs ``+<+`` and skips the other; the 0-side runs ``+<``.
    return start + len(_OPEN) - 4 + max(one + 6 + 3, zero + 1 + 1 + 5 + 1)


def lookup_terms(n: int, _program: str) -> dict[str, int]:
    """Return a full lookup's branched and walked input counts."""
    branched = max(0, (n - 3) // 2)
    return {"B": branched, "M": n - branched}
