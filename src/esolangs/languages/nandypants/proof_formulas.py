"""Prices of the complete Nandypants selector and suffix decoder."""

from esolangs.languages.nandypants._banks import bank_shape
from esolangs.languages.nandypants.generator import _PRINT


def label_digits(first: int, count: int) -> int:
    """Total digits of count consecutive same-parity labels starting at first."""
    total = count
    cut = 10
    while cut <= first + 2 * (count - 1):
        shorter = min(count, max(0, (cut - first + 1) // 2))
        total += count - shorter
        cut *= 10
    return total


def bank_price(n: int) -> tuple[int, int]:
    """Count emitted characters and parsed tokens when every word occurs equally."""
    selector, prefix, suffix = bank_shape(n)
    choices, groups = 1 << selector, 1 << prefix
    forks = choices + groups - 2
    # Each fork moves B once. Each selector leaf sets a flag and joins at 3.
    printers = "5v" + _PRINT["0"][1:] + "1" + "7v" + _PRINT["1"][1:] + "1"
    fixed = 10 * n + 6 + choices * (choices + 4) + 2 + len(printers)
    fixed += forks + groups * (choices + 2)
    definitions = 0
    weights = []
    for level in range(1, suffix + 1):
        halves = 1 << (1 << (level - 1))
        words = halves**2
        # The last level jumps to one-digit odd printers. Higher diagonals use }v{.
        fixed += 2 * words + (2 * halves if level > 1 else 2 * words - halves)
        definitions += words
        uses = choices * groups // words + 1 if level == suffix else 2 * words
        weights.append((uses, words))
    digits = 2 * label_digits(9, forks)
    tokens = fixed + 2 * forks
    first = 0
    for uses, words in sorted(weights, reverse=True):
        digits += uses * label_digits(first, words)
        tokens += uses * words
        first += 2 * words
    spaces = forks + definitions + 3
    return fixed + spaces + digits, tokens


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the full uniform alphabet from five inputs."""
    return {"F": bank_price(n)[0] if n >= 5 else 0}


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Count the last selector, zero prefix and longest suffix path."""
    if n < 5:
        return {"E": 0}
    selector, prefix, suffix = bank_shape(n)
    return {
        "E": 10 * n + 2 * selector + 4 * (1 << selector) + 3 * prefix + 6 * suffix + 27
    }


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the full control, tape and input-cursor peaks."""
    if n < 5:
        return {"V": 0}
    tokens = bank_price(n)[1]
    choices = 1 << bank_shape(n).selector
    tape = 1 + sum(i.bit_length() for i in range(1, n + 2))
    return {
        "V": (tokens - 2).bit_length()
        + 2 * (choices + 1).bit_length()
        + (n + 1).bit_length()
        + 12
        + tape
        + n.bit_length()
    }
