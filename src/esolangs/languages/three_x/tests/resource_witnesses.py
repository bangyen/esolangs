"""Attaining tables for worst-case source size."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Two repeated quarters with complementary seven-period backgrounds."""
    if n <= 2:
        return (("10", "1110")[n - 1],)
    length = 1 << (n - 2)
    first = ("1110100" * ((length + 6) // 7))[:length]
    other = "1" + first[1:].translate(str.maketrans("01", "10"))
    return (first + other + other + first,)
