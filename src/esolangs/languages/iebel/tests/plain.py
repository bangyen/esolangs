"""The simplest IEBEL generator: a full decision tree of jumps.

Registers 1 and 3 hold the digits 1 and 0.  A node reads into register 2 and
jumps past the 1 side unless it equals register 1; a leaf prints a digit.
"""


def plain(table: str) -> str:
    lines = ["1 49 0", "3 48 0"]

    def draw(entries: str) -> None:
        if len(entries) == 1:
            lines.extend(["1 3 -2" if entries == "1" else "3 1 -2", "0 0 -1"])
            return
        half = len(entries) // 2
        lines.append("2 2 -3")
        branch = len(lines)
        lines.append("")
        draw(entries[half:])
        lines[branch] = f"2 1 {len(lines)}"
        draw(entries[:half])

    draw(table)
    return "\n".join(lines)


ROUTES = {
    "word registers": ("register_lookup", None),
    "register banks": ("bank_lookup", None),
    "signed weights": ("signed_sums", ()),
    "split": ("_split", ()),
    "state walk": ("_walked", None),
    "held inputs": ("named_orders", ()),
}
