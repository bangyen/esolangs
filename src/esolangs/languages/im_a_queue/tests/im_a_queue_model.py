"""An interpreter written from the page alone, without sight of this package."""

from collections import deque


def _parse(source: str) -> list[tuple[str, str]] | None:
    """Return each command and its bit, or None where the source has no meaning."""
    text = "".join(source.split())
    program, at = [], 0
    while at < len(text):
        if text[at] == ";":
            program.append((";", ""))
            at += 1
        elif text[at] in "01" and text[at + 1 : at + 2] in ("0", "1"):
            program.append((text[at], text[at + 1]))
            at += 2
        else:
            return None
    return program


def simulate(source: str, cap: int) -> tuple[str, str]:
    """Return ``ok``, ``err`` or ``cap``, and the last bit removed."""
    program = _parse(source)
    if program is None:
        return "err", ""
    queue: deque[str] = deque()
    removed, steps = "", 0
    while program:
        for command, bit in program:
            if steps == cap:
                return "cap", removed
            steps += 1
            if command == ";":
                if not queue:
                    return "ok", removed
                removed = queue.popleft()
            elif command == "1" or (queue and queue[0] == "1"):
                queue.append(bit)
    return "ok", ""
