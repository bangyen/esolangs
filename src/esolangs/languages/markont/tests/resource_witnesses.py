"""Ordered nonzero pairs filling each sweep along an all-zero path."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table attaining the worst command count."""
    finite = (
        "01",
        "0110",
        "01100011",
        "0110100000111101",
        "01101000001111010100101100011110",
    )
    if n <= len(finite):
        return (finite[n - 1],)
    k = 1
    while 1 << (k + 1) <= n - k - 1:
        k += 1
    width = 1 << k
    count = (1 << width) - 1
    pairs = 1 << (n - k - 1)
    first = count ^ (1 << (width - 2))

    def mask(index: int) -> str:
        return f"{1 + (first - 1 + index) % count:0{width}b}"

    shift = (count + 1) // 2 if pairs < count else 1
    return ("".join(mask(i) + mask(i + shift + i // count) for i in range(pairs)),)
