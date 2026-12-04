"""Bleh lookup blocks containing four answer bits per printable ASCII byte."""

from esolangs.generation.projection import read_at

_HEADER = '^:std::io=a;r:=v a::next();v:"0"=0:"1"=1;main:='


def block_bits(n: int) -> int:
    """Keep each live literal O(n) bits while amortizing its block name."""
    return min((n + 2) // 2, (32 * n - 1).bit_length())


# A paired selector forces an ignored bit with a one-bit split pattern.
_SINGLE = ("0", "1")
_BEFORE = ("[_],0", "[_],1")
_AFTER = ("0,[_]", "1,[_]")


def _reads(patterns: tuple[str, str]) -> str:
    return "r()" if patterns == _SINGLE else "r(),r()"


def _decoder(groups: list[tuple[str, str]]) -> str:
    k = len(groups)
    stages = []
    for j in range(k - 2):
        # Each nibble occupies eight native bits. Drop half the remaining block.
        skip = "_," * (1 << (k - j))
        call = f"b{j + 1}({_reads(groups[j + 1])},t)"
        zero, one = groups[j]
        stages.append(f"b{j}:{zero},t={call}:{one},[{skip}t..]={call};")
    zero, one = groups[-2]
    reads = _reads(groups[-1])
    stages.append(f"b{k - 2}:{zero},t=l({reads},t):{one},t=h({reads},t);")
    for half, name in enumerate(("l", "h")):
        branches = []
        for bit, selector in enumerate(groups[-1]):
            pattern = ["_"] * 8
            pattern[4 + 2 * half + bit] = "x"
            branches.append(f":{selector},[{','.join(pattern)},..]=a::debug x")
        stages.append(name + "".join(branches) + ";")
    return "".join(stages)


def packed_size(n: int) -> int:
    """Price all names, branch and leaf wrappers, literal bytes and decoder."""
    k = block_bits(n)
    leaves = 1 << (n - k)
    last = 2 * leaves - 1
    digits = last
    cut = 10
    while cut <= last:
        digits += last - cut + 1
        cut *= 10
    # Every g-name occurs in one definition and one call, including main's.
    return (
        len(_HEADER)
        + 1
        + 2 * (last + digits)
        + 11 * (leaves - 1)
        + (2 + len(':=b0(r(),"");')) * leaves
        + (1 << (n - 2))
        + len(_decoder([_SINGLE] * k))
    )


def packed(table: str, n: int) -> str:
    """Read the prefix on named branches, then select one low nibble bit."""
    return _lookup(table, [_SINGLE] * n, block_bits(n))


def folded_lookup(table: str, used: list[bool]) -> str | None:
    """Pair ignored inputs with a neighbor, forcing both in physical order."""
    n = len(used)
    if n < 6 or all(used):
        return None
    keep = []
    groups = []
    d = 0
    while d < n:
        if d + 1 < n and not (used[d] and used[d + 1]):
            keep.append(d if used[d] else d + 1)
            groups.append(_AFTER if used[d] else _BEFORE)
            d += 2
        else:
            keep.append(d)
            groups.append(_SINGLE)
            d += 1
    # Two lazy reads may capture the same payload. Halve the allowed block.
    k = min(block_bits(len(groups)), block_bits(n) - 1)
    return _lookup(read_at(table, keep, n), groups, k)


def _lookup(table: str, groups: list[tuple[str, str]], k: int) -> str:
    width = 1 << k
    leaves = len(table) // width
    prefix = len(groups) - k

    def call(node: int) -> str:
        if node >= leaves:
            return f"g{node}()"
        reads = _reads(groups[node.bit_length() - 1])
        return f"g{node} r()" if reads == "r()" else f"g{node}({reads})"

    parts = [_HEADER, call(1), ";"]
    for node in range(1, leaves):
        zero, one = groups[node.bit_length() - 1]
        parts.append(f"g{node}:{zero}={call(2 * node)}:{one}={call(2 * node + 1)};")
    reads = _reads(groups[prefix])
    for leaf in range(leaves):
        start = leaf * width
        text = "".join(
            chr(64 + int(table[i : i + 4], 2)) for i in range(start, start + width, 4)
        )
        parts.append(f'g{leaves + leaf}:=b0({reads},"{text}");')
    parts.append(_decoder(groups[prefix:]))
    return "".join(parts)
