"""Language-specific execution tests."""


def deque_of(dump: str) -> str:
    """The deque's bits as the dump's ``Deque:`` line lists them; '' for none."""
    return dump.partition("\n")[0].removeprefix("Deque:").strip()
