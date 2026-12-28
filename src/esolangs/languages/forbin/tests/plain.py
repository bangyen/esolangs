"""The simplest Forbin generator: a full tree of loops that run once or never."""

from esolangs.languages.forbin.generator import mask_inputs


def plain(table: str) -> str:
    names = "cdefghijklmnopqr"[: len(table).bit_length() - 1]
    answer = chr(ord("c") + len(names))

    def tree(entries: str, left: str) -> str:
        if not left:
            return f"{answer}={entries}"
        half, x = len(entries) // 2, left[0]
        zero, one = tree(entries[:half], left[1:]), tree(entries[half:], left[1:])
        return f"for _:{x}..0{{{zero}}}for _:1..{x}{{{one}}}"

    # A byte's low bit is its digit.  ``a`` is left to the called reads.
    reads = ",".join(f"b,b,b,b,b,b,b,{x}" for x in names)
    body = tree(table, names)
    return f"main{{{reads}=(in 0);{answer}=0;{body}out 0,0,1,1,0,0,0,{answer};}}"


def _inline(registers, junk, _reader):
    targets = ",".join(name for each in registers for name in [junk] * 7 + [each])
    return f"main{{{targets}=(in 0);"


ROUTES = {
    "called reads": ("_reads", _inline),
    "constants": ("constant_span_test", lambda _: lambda row, end: end - row == 1),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "shared subtrees": (
        "subtree_ids",
        lambda table: [
            [(level, at) for at in range(1 << level)]
            for level in range(len(table).bit_length())
        ],
    ),
    "suffix masks": ("_mask_program", ...),
    "suffix width race": ("_suffix_widths", lambda n: [mask_inputs(n)]),
    "state walk": ("machine", None),
    "inline walk": ("_inline_walk", None),
}
