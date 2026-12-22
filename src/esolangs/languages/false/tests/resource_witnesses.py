"""Named witnesses for the generated resource bounds."""


def packed_size_witness(n: int) -> str:
    """Use unique 32-bit chunks whose complement always needs ten digits."""
    return "".join(
        f"{(1 << 31) + (512348901 + row * 10472923) % (1 << 30):032b}"
        for row in range(1 << (n - 5))
    )
