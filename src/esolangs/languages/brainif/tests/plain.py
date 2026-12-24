"""The simplest BrainIf generator: a decision tree reading into one cell.

The cell holds the last digit read, which the place in the program tells, so
each read is guarded by it.  A leaf goes to one of four endings: what the cell
holds against what to print.  Printing 0 from a 1 counts up a fresh cell.
"""


def plain(table: str) -> str:
    lines: list[str] = []

    def draw(entries: str, held: int) -> None:
        if len(entries) == 1:
            lines.append(f"if {held} goto {{{'ab'[held - 48]}{entries}}}")
            return
        half = len(entries) // 2
        lines.append(f"if {held} input")
        branch = len(lines)
        lines.append("")
        draw(entries[:half], 48)
        lines[branch] = f"if 49 goto {len(lines) + 1}"
        draw(entries[half:], 49)

    draw(table, 0)
    a1 = len(lines) + 1
    lines += ["if 48 increment", "if 49 output", "if 49 goto {end}"]
    lines += ["if 48 output", "if 48 goto {end}", "if 49 move right"]
    lines += [f"if {value} increment" for value in range(48)] + ["if 48 output"]
    ends = {"a1": a1, "b1": a1 + 1, "a0": a1 + 3, "b0": a1 + 5, "end": len(lines) + 1}
    return "\n".join(lines).format(**ends)


ROUTES = {
    "shared tree": ("_brainif_dag", None),
    "counts": ("_counted", None),
    "signed weights": ("signed_sums", ()),
    "banks": ("bank_program", None),
    "state walk": ("walk", None),
}
