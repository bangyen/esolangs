"""Terms of a table that names as many six-answer runs as it can."""


def name_terms(n: int, _source: str) -> dict[str, int]:
    """Return D named runs, each used three times or more, and their U uses."""
    size = 1 << n
    named = min(size // 18, 64)
    return {"D": named, "U": size // 6 if named else 0}
