"""Named witnesses for the generated resource bounds."""

FIVE_INPUT_SIZE_WITNESS = "11101011101111101001011001101001"


_LARGER_SIZE_WITNESSES = (
    "2689b6298b6928be",
    "db6892d8b269d289b6d9268bd69b2e8e",
    "d66992288bbeedd962982b8ebde6d2689b2e8db6e9d86b9e2d86b9e26d29b8e1",
    "d66992288bbeedd962982b8ebde6d2689b2e8db6e9d86b9e2d86b9e2db6e9d26"
    "89b2e8de6d962982b8ebd6928bed6928bed9988ee6622bbdd29b8de9682eb614",
    "d66992288bbeedd962982b8dbde6d2689b268db6e9d86b9e2d86b9e2db6e9d26"
    "89b2e8de6d962982b8ebd6928bed6928bed9988ee6622bbdd29b8de9682eb6d8"
    "9e86e26b2db9db9d89e86e26b2de9682eb6d29b8d628ed92be698bd92be698bd"
    "628ed22ee99bb6688dd82de29eb96b86db26e89db26e89de29eb96b86d82928b",
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the finite size maximizers."""
    if n == 5:
        return (FIVE_INPUT_SIZE_WITNESS,)
    if 6 <= n <= 10:
        return (f"{int(_LARGER_SIZE_WITNESSES[n - 6], 16):0{1 << n}b}",)
    return ()
