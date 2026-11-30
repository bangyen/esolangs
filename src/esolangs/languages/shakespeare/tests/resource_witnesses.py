"""Witnesses for the packed table bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the signed-digit length and retain both wide registers."""
    if n == 1:
        return ("10",)
    longest = "1110" if n == 2 else "1111" + "01" * ((1 << (n - 1)) - 3) + "00"
    return (longest, "0" * ((1 << n) - 1) + "1")
