"""Named witnesses for REFRACTRAN resource maxima."""

from esolangs.generation.decision import saturated_residual_levels


def paired_rails(n: int) -> str:
    """Use every nonconstant word and visit the pairs by their largest rank."""
    if n == 5:
        # The eight dearest unequal pairs over the four two-bit words.
        pairs = ("0110", "0111", "1001", "1011", "0100", "1000", "1101", "1110")
        return "".join(pairs)
    height = saturated_residual_levels(n)
    width = 1 << height
    half = 1 << (width // 2)
    words = sorted(
        range(1, (1 << width) - 1), key=lambda word: (max(divmod(word, half)), word)
    )
    count = 1 << (n - height - 1)
    alphabet = len(words)
    rounds, extra = divmod(count, alphabet)
    if rounds == 0:
        # Two constants were omitted, leaving one spare pair.
        ranks = [(i, i + 1) for i in range(0, alphabet, 2)]
        ranks.append((alphabet - 1, alphabet - 2))
    else:
        ranks = sorted(
            (
                (i, (i + offset) % alphabet)
                for i in range(alphabet)
                for offset in range(1, rounds + 1 + (i < extra))
            ),
            key=lambda pair: (max(pair), pair),
        )
    return "".join(f"{words[i]:0{width}b}" for pair in ranks for i in pair)


def resource_tables(n: int) -> tuple[str, ...]:
    """Include the execution, workspace and source witnesses."""
    if n >= 5:
        return (paired_rails(n),)
    return {
        1: ("01",),
        2: ("0111", "1101", "0110"),
        3: ("10110111", "01101011"),
        4: ("1101101110010111", "1110110111001011", "0110011110011011"),
    }.get(n, ())
