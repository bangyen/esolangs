"""Dimensions and wrap markers for the painted grid."""


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Extract dimensions, body length and fold frame for the large grid."""
    if n <= 3:
        return {"G": 0, "W": 0, "H": 0, "B": 0, "F": 0, "E": 0}
    dimensions, body = program.split(":", 1)
    w, h = map(int, dimensions.split(","))
    flat = body.replace("\n", "")
    frame = _fold_frame(body)
    wide = 0
    if "vv+^^" in flat:
        paint = flat[: min(i for end in ("_^", "%^<") if (i := flat.find(end)) > 0)]
        wide = paint.count("++") + paint.count("-")
        # The decoder opens four guards on one cell; a grid's walk opens one.
        frame += 3 * sum(max(1, x.bit_length()) for x in (len(body), w - 1, h - 1))
    return {"G": 1, "W": w, "H": h, "B": len(body), "F": frame, "E": wide}


def _fold_frame(body: str) -> int:
    """Bits of the loop frame a constant-half fold holds open.

    The live arm runs inside the bracket that the final ``)`` closes; its
    frame is (pc, 1, col), col 2 after ``>`` and 1 after ``<``.
    """
    flat = body.replace("\n", "")
    opened: list[int] = []
    partners: dict[int, int] = {}
    for pc, command in enumerate(body):
        if command == "(":
            opened.append(pc)
        elif command == ")":
            partners[pc] = opened.pop()
    closes = sorted(partners)
    if "v>+<^(-v>->+<<^)" not in flat:
        return 0
    partner = partners[closes[-1]]
    before = body[:partner].replace("\n", "")[-1]
    return partner.bit_length() + 1 + (2 if before == ">" else 1)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Detect wrapping, whose no-ops require a wider ceiling."""
    return {"R": int("\n" in program)}
