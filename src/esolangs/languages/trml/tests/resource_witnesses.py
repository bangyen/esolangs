"""Named witnesses for the Trml source and workspace bounds."""


def counter_height(n: int) -> int:
    """First height with room to name every group using pair orientations."""
    height = 2
    while 1 << (height - 1) < n - height:
        height += 1
    return height


def resource_tables(n: int) -> tuple[str, ...]:
    """Use a padded binary counter to vary split-pair orientations."""
    if n < 6:
        return ()
    height = counter_height(n)
    width = 1 << (height - 1)
    orientations = "".join(f"{group:0{width}b}" for group in range(1 << (n - height)))
    return ("".join("01" if bit == "0" else "10" for bit in orientations),)
