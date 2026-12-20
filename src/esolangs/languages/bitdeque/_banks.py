"""Dispatch a unary selector into a frequency-ranked dictionary of suffix words."""

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property

from esolangs.generation.template import InputSlot, TemplateToken
from esolangs.runtime.memory import format_integer


def bank_bits(n: int) -> tuple[int, int]:
    """Return selector and suffix widths for a table with at least six inputs.

    A wider selector halves the prefix forks and spells its flags in unary,
    4^k characters, so k follows a third of the inputs above the suffix.  The
    cap at 64 flags keeps the steps polynomial in n.
    """
    suffix = n.bit_length() - 1
    while (1 << suffix) + 2 * suffix > n + 1:
        suffix -= 1
    # At six and seven inputs two flags keep the setup smaller than the tree.
    return min(6, max(1, n - 6), (n - suffix + 2) // 3), suffix


def _leaf_commands(rank: int) -> int:
    return 2 + (rank % 2 == 0) + (rank + 2 if rank else 0)


@dataclass(frozen=True)
class Banks:
    """One-based instruction addresses after the input slots have been filled."""

    n: int
    kept: int
    selector: int
    suffix: int
    blocks: int

    @property
    def choices(self) -> int:
        return 1 << self.selector

    @property
    def height(self) -> int:
        return self.kept - self.selector - self.suffix

    @property
    def load(self) -> int:
        return 11 + 4 * self.blocks

    @property
    def selector_start(self) -> int:
        return self.load + 1 + 2 * self.kept + 5 * (self.n - self.kept)

    @cached_property
    def prefix_start(self) -> int:
        q = self.choices
        return (
            self.selector_start + 2 * (q - 1) + sum(_leaf_commands(i) for i in range(q))
        )

    @property
    def end(self) -> int:
        groups = 1 << self.height
        return self.prefix_start + 2 * (groups - 1) + 2 * self.choices * groups + 3

    def prefix_address(self, depth: int, rank: int) -> int:
        """Locate a preorder node after its preceding banks and forks."""
        leaves = rank << (self.height - depth)
        forks = leaves + depth - rank.bit_count()
        return self.prefix_start + 2 * (self.choices * leaves + forks)


def _goto(address: int) -> str:
    return "GOTO " + format_integer(address)


def entry_ops(layout: Banks) -> list[str]:
    """Keep all four last-bit handlers reachable by single-digit operands."""
    end = _goto(layout.end)
    return [
        "INVERT",
        _goto(layout.load),
        end,
        _goto(layout.end - 3),
        "INVERT",
        "PUSH",
        "EJECT",
        end,
        "INVERT",
        end,
    ]


def selector_ops(layout: Banks) -> list[str]:
    """Leave a one under rank zero flags, then enter the positional prefix tree."""
    ops: list[str] = []

    def emit(depth: int, rank: int) -> None:
        if depth:
            ops.extend(("EJECT", ""))
            jump = len(ops) - 1
            emit(depth - 1, 2 * rank)
            ops[jump] = _goto(layout.selector_start + len(ops))
            emit(depth - 1, 2 * rank + 1)
        else:
            if rank % 2 == 0:
                ops.append("INVERT")
            ops.append("PUSH")
            if rank:
                ops.extend(("INVERT", *["PUSH"] * rank, "INVERT"))
            ops.append(_goto(layout.prefix_start))

    emit(layout.selector, 0)
    return ops


def _dictionary(words: list[int], suffix: int) -> list[list[int]]:
    counts = Counter(words)
    layers = [sorted(counts, key=lambda word: (-counts[word], word))]
    for level in range(suffix, 2, -1):
        halves = 1 << (1 << (level - 1))
        layers.append(
            sorted({half for word in layers[-1] for half in divmod(word, halves)})
        )
    return layers[::-1] if suffix >= 2 else []


def bank_tokens(
    table: str, inputs: Sequence[int], n: int, setter: InputSlot
) -> list[TemplateToken]:
    """Compile alternating load bits into banks addressed by one unary flag."""
    selector, suffix = bank_bits(len(inputs))
    width = 1 << suffix
    mask = sum(1 << j for j in range(len(inputs) - 2, -1, -2))
    seen = "".join(table[i ^ mask] for i in range(len(table)))
    words = [int(seen[i : i + width], 2) for i in range(0, len(seen), width)]
    layers = _dictionary(words, suffix)
    layout = Banks(n, len(inputs), selector, suffix, sum(map(len, layers)))
    out: list[TemplateToken] = list(entry_ops(layout))
    targets = {0: 5, 1: 3, 2: 4, 3: 6}
    for level, layer in enumerate(layers, 2):
        next_targets = {}
        for word in layer:
            next_targets[word] = 1 + len(out)
            left, right = divmod(word, 1 << (1 << (level - 1)))
            if left == right:
                # Save the entry register (one) around the discarded input.
                out.extend(("PUSH", "EJECT", "POP"))
            else:
                out.extend(("EJECT", _goto(targets[right]), "INVERT"))
            out.append(_goto(targets[left]))
        targets = next_targets
    out.append("INVERT")
    active = set(inputs)
    for i in range(n):
        if i in active:
            out.append(setter)
        else:
            out.extend(("PUSH", setter, "POP", "POP"))
    out.extend(selector_ops(layout))
    q, height = layout.choices, layout.height
    groups = 1 << height

    def prefix(depth: int, rank: int) -> Iterator[str]:
        if depth == height:
            for i in range(q):
                yield "POP"
                yield _goto(targets[words[i * groups + rank]])
            return
        right = 2 * rank + 1
        yield "EJECT"
        yield _goto(layout.prefix_address(depth + 1, right))
        yield from prefix(depth + 1, right - 1)
        yield from prefix(depth + 1, right)

    out.extend(prefix(0, 0))
    out.extend(("POP", "INVERT", "PUSH", "INVERT"))
    return out
