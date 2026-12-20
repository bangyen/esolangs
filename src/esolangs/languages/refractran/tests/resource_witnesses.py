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


#: The widest diagrams whose labels meet the bound, in hexadecimal.
_WIDEST = {
    5: "9EB826D7",
    7: "CA5AA535A1EC12E692343DBD8B282EE7",
    8: "E7D7153859B486A49158D2ADC1523ACABEEBC792676AE59849519D121ACDC269",
    10: (
        "D22328A8A45E95EA3BDE7E85BA659AD89E754E69D4ADEC5214C3185B72618792"
        "E89882CB863E91811D21D7A1B4DC5C58274D1AA3BD1E787D62E5D17A7968C2E7"
        "6DC9D56E41DB341C8354AC3267479637BC536A76D936B2E324972AB7E29CC63C"
        "5A6B45B193C89D744815CE46E459E68ECAD6C78A4B3DA2B9DA35C456E96429ED"
    ),
}


def resource_tables(n: int) -> tuple[str, ...]:
    """Include a source maximizer for every input count."""
    if n >= 5:
        widest = (f"{int(_WIDEST[n], 16):0{1 << n}b}",) if n in _WIDEST else ()
        return (paired_words(n), *widest)
    return {1: ("10",), 2: ("1110",), 3: ("11101001",), 4: ("1110110110010110",)}.get(
        n, ()
    )
