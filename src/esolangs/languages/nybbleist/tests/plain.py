"""The simplest Nybbleist generator: every answer pushed, half dropped a zero."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = f"*{table[::-1]}"
    for k in range(n):
        code += f"?X?X~X{k + 1:X}{'<X' * (len(table) >> k + 1)}:{k + 1:X}"
    return code + "<Y!3Y@"


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "packed nybbles": ("_PACKED", (False,)),
    "jump into the pushes": ("_JUMPS", (0,)),
    "drops in a loop": ("_TALLIED", (0,)),
    "state walk": ("walked", None),
}
