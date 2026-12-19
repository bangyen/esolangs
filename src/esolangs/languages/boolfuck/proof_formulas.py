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


def lookup_terms(n: int, _program: str) -> dict[str, int]:
    """Return a full lookup's branched and walked input counts."""
    branched = max(0, (n - 3) // 2)
    return {"B": branched, "M": n - branched}
