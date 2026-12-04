"""Named witnesses for REFRACTRAN resource maxima."""

from itertools import chain, islice, permutations

from esolangs.generation.decision import saturated_residual_levels


def paired_words(n: int) -> str:
    """Cover the nonconstant words with distinct pairs at the crossover."""
    height = saturated_residual_levels(n)
    width = 1 << height
    count = 1 << (n - height - 1)
    alphabet = (1 << width) - 2
    rounds, extra = divmod(count, alphabet)
    if n == 5:
        # Two pairs have two nonliteral children. Fill six with one each.
        mixed = (
            (a, b) for a in range(4) for b in range(4) if (a in (1, 2)) != (b in (1, 2))
        )
        pairs = chain(permutations((1, 2)), islice(mixed, 6))
    elif rounds == 0:
        pairs = chain(
            ((i, i + 1) for i in range(1, alphabet, 2)), [(alphabet, alphabet - 1)]
        )
    else:
        pairs = chain.from_iterable(
            (
                (i + 1, 1 + (i + offset) % alphabet)
                for offset in range(1, rounds + 1 + (i < extra))
            )
            for i in range(alphabet)
        )
    return "".join(f"{word:0{width}b}" for pair in pairs for word in pair)


def resource_tables(n: int) -> tuple[str, ...]:
    """Include a source maximizer for every input count."""
    if n >= 5:
        return (paired_words(n),)
    return {1: ("10",), 2: ("1110",), 3: ("11101001",), 4: ("1110110110010110",)}.get(
        n, ()
    )
