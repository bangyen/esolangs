"""Dimensions and wrap markers for the painted grid."""


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Extract dimensions, body length and fold frame for the large grid."""
    if n <= 3:
        return {"G": 0, "W": 0, "H": 0, "B": 0, "F": 0}
    dimensions, body = program.split(":", 1)
    w, h = map(int, dimensions.split(","))
    return {"G": 1, "W": w, "H": h, "B": len(body), "F": _fold_frame(body)}


def _fold_frame(body: str) -> int:
    """Bits of the loop frames a constant-half or -quarter fold holds open.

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
    if (at := flat.find("vv=^))^(-<")) >= 0:
        # A quarter fold walks its live quarter inside two open frames,
        # (pc, 1, 1) and (pc, 1, 2), closed by the two ``)`` of the marker.
        inner, outer = (partners[closes[flat.count(")", 0, at + k)]] for k in (4, 5))
        return outer.bit_length() + 2 + inner.bit_length() + 3
    if "v>+<^(-v>->+<<^)" not in flat:
        return 0
    partner = partners[closes[-1]]
    before = body[:partner].replace("\n", "")[-1]
    return partner.bit_length() + 1 + (2 if before == ">" else 1)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Detect wrapping, whose no-ops require a wider ceiling."""
    return {"R": int("\n" in program)}
