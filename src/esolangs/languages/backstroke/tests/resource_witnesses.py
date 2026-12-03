"""Single-minority and last-input tables attaining the three bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    tail = (1 << n) - 1
    return ("0" + "1" * tail, "1" + "0" * tail, "01" * (1 << (n - 1)))
