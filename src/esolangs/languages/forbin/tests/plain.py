"""The simplest Forbin generator: a full tree of ranges that run once or never."""


def plain(table: str) -> str:
    names = "bcdefghijklmnopq"[: len(table).bit_length() - 1]

    def tree(entries: str, left: str) -> str:
        if not left:
            return f"r={entries}"
        half, x = len(entries) // 2, left[0]
        zero, one = tree(entries[:half], left[1:]), tree(entries[half:], left[1:])
        return f"for _:{x}..0{{{zero}}}for _:1..{x}{{{one}}}"

    # A byte's low bit is its digit.
    reads = ",".join(f"a,a,a,a,a,a,a,{x}" for x in names)
    return f"main{{{reads}=(in 0);r=0;{tree(table, names)}out 0,0,1,1,0,0,0,r;}}"


ROUTES = {
    "suffix masks": ("_mask_program", None),
    "counts": ("_counted", None),
    "split": ("split_tables", ()),
    "state walk": ("machine", None),
}
