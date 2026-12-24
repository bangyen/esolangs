"""The simplest Fargo generator: a full decision tree of two-item arrays."""


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        half = len(entries) // 2
        if not half:
            return entries
        # The input number's lowest bit is the last input.
        level = f"{half.bit_length() - 1:b}"
        zero, one = tree(entries[:half]), tree(entries[half:])
        return f"[?] +[] [] {zero} [] {one} @ {level}"

    return f"% 0 {tree(table)}\n$"


ROUTES = {
    "mask lookup": ("lookup", None),
    "signed weights": ("signed_sums", ()),
    "state walk": ("_walk", ()),
}
