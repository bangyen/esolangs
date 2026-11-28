"""Snapshot-bit bounds."""


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Mark sources with one empty frame: constants and row equations."""
    return {"C": int(program.replace("\n", "").endswith("->s[]"))}
