"""Alias-priced diagram sizes and worst-path workspace."""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.bleh.packed import block_bits, packed_size


def _width(i: int) -> int:
    """Letters in id ``i``'s name: bijective base 52, id 2 is ``b``."""
    size = 1
    while i > 52 * (52**size - 1) // 51:
        size += 1
    return size


def largest_node_ids(n: int) -> Iterator[tuple[int, int]]:
    """Largest nonconstant ID at each depth, from the last input to the root."""
    top = 1
    for depth in reversed(range(n)):
        height = n - depth
        count = 1 << depth
        if height < depth.bit_length():
            count = min(count, (1 << (1 << height)) - 2)
        top += count
        yield depth, top


def diagram_terms(n: int) -> dict[str, int]:
    """Peak control and continuation along the maximal fully matched path."""
    control, continuation = 128, 105  # literal print and its argument frame
    for depth, node in largest_node_ids(n):
        name = 8 * _width(node)
        address = max(1, (2 * depth).bit_length())
        control = max(control, name + 8, name + address + 1)
        continuation = max(continuation, name + 4 * address + 10)
    return {"V": control, "K": continuation}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the packed candidate from five inputs."""
    return {"P": packed_size(n) if n >= 5 else 0}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Peak heap values, control and continuation, excluding address widths."""
    if n <= 5:
        return {"W": 128 * n + 128 + 105}
    k = block_bits(n)
    payload = 16 << k
    # Eval of the widest decoder call with its full t binding and argument.
    control = 8 * len(f"b{k - 2}") + 24
    continuation = 0
    for j in range(k):
        addr = 2 * (n - k + j)
        name = 8 * (len(f"b{j}") if j < k - 1 else 1)
        # A Try may retain the suffix while its read and validator are forced.
        control = max(control, name + addr.bit_length() + 1)
        continuation = max(
            continuation,
            name + 2 * addr.bit_length() + 2 * (addr + 1).bit_length() + 10,
        )
    return {"W": 72 * n + 8 + 3 * payload + control + continuation}


def workspace_witness(n: int) -> str:
    """The all-one row visits the last new nonconstant at every depth."""
    if n < 3:
        return "1" * ((1 << n) - 2) + "01"
    width = 1 << saturated_residual_levels(n)
    words = 1 << width
    pairs = (1 << n) // (2 * width)
    # Discover the nonconstant words in order, two per parent. Fill spare
    # parents with distinct cyclic offsets, reserving the final decreasing pair.
    chunks = list(range(1, words - 1))
    for i in range(pairs - words // 2):
        offset, left = divmod(i, words)
        chunks.extend((left, (left + 2 + offset) % words))
    chunks.extend((words - 1, words - 2))
    return "".join(f"{word:0{width}b}" for word in chunks)
