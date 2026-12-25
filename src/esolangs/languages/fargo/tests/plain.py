"""The simplest Fargo generator: the algebraic normal form, every term written."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    def factor(entries: list[int]) -> str:
        half = len(entries) // 2
        if not half:
            return str(entries[0])
        # The input number's lowest bit is the last input.
        level = f"{half.bit_length() - 1:b}"
        low, high = entries[:half], entries[half:]
        both = [a ^ b for a, b in zip(low, high, strict=True)]
        return f"^ {factor(low)} & @ {level} {factor(both)}"

    return f"% 0 {factor([int(bit) for bit in table])}\n$"


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << at for at in reversed(range(n))), table)


ROUTES = {
    "constants": ("_is_zero", lambda _: False),
    "ignored inputs": ("input_weights", _every_input),
    "shared subtrees": ("_is_worth_naming", lambda *_: False),
    "counted sums": ("signed_sums", ()),
    "row lookup": ("_lookup_program", []),
}
