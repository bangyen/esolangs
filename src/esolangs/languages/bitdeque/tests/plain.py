"""The simplest Bitdeque generator: a full decision tree of jumps.

The inputs go on the deque in order and come off its other end, one a level.  A
leaf finds it empty, pushes the answer and jumps past the end.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    load = "INVERT ".join(["$$$$$$$$$$$ "] * n)
    commands: list[str] = []

    def draw(entries: str, held: str) -> None:
        if len(entries) == 1:
            commands.extend(["INVERT"] * (entries != held) + ["PUSH"])
            commands.extend(["INVERT"] * (entries == "0") + ["GOTO {end}"])
            return
        half = len(entries) // 2
        commands.append("EJECT")
        branch = len(commands)
        commands.append("")
        draw(entries[:half], "0")
        commands[branch] = f"GOTO {3 * n + len(commands)}"
        draw(entries[half:], "1")

    draw(table, "")
    return load + " ".join(commands).format(end=3 * n + len(commands))


ROUTES = {
    "banks": ("bank_tokens", ["~" * 10**5]),
    "counts": ("_counted", None),
    "state walk": ("machine", None),
}
