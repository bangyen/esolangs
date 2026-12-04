"""Single-minority and last-input tables attaining the three bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    tail = (1 << n) - 1
    # OR and NOR count from n=2; a lone minority at row 1 is not symmetric,
    # so it keeps the routed table and attains the size and workspace.
    second = tuple(
        "".join(bit if row == 1 else "10"[bit == "1"] for row in range(1 << n))
        for bit in "01"
    )
    return ("0" + "1" * tail, "1" + "0" * tail, "01" * (1 << (n - 1)), *second)
