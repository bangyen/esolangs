"""Nibble lookup with two reusable scope keys and a bounded leaf index."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Lookup:
    """One input layout. Each live read consumes the preceding ignored bytes."""

    reads: tuple[str, ...]
    trailing: str

    @classmethod
    def from_weights(cls, weights: tuple[int, ...]) -> Lookup:
        reads = []
        pending = ""
        for weight in weights:
            if weight:
                reads.append(pending + ",2%")
                pending = ""
            else:
                pending += ",0*+"
        return cls(tuple(reads), pending)

    @property
    def depth(self) -> int:
        return max(0, len(self.reads) - 11)

    @property
    def tail(self) -> str:
        low = self.reads[self.depth :]
        index = "0" + "".join("2*" + read + "+" for read in low[:-2])
        return (
            index
            + "[v0*+1-]+"
            + low[-2]
            + "(0*+4/0)+"
            + low[-1]
            + self.trailing
            + "(0*+2/0)+2%68*+."
        )

    def size(self) -> int:
        n = len(self.reads)
        size = (1 << (min(11, n) - 2)) + len(self.tail)
        for read in reversed(self.reads[: self.depth]):
            size = 2 * size + 7 + len(read)
        return size

    def emit(self, table: str) -> str:
        parts: list[str] = []
        tail = self.tail

        def block(start: int, stop: int, depth: int) -> None:
            if depth == self.depth:
                parts.extend(
                    "0123456789ABCDEF"[int(table[i : i + 4][::-1], 2)]
                    for i in range(stop - 4, start - 1, -4)
                )
                parts.append(tail)
                return
            middle = (start + stop) // 2
            parts.append("0{")
            block(start, middle, depth + 1)
            parts.append("}1{")
            block(middle, stop, depth + 1)
            parts.extend(("}", self.reads[depth], ";"))

        block(0, len(table), 0)
        return "".join(parts)
